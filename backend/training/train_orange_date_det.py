# -*- coding: utf-8 -*-
"""训练 orange_date YOLOv8 检测模型，支持 GPU 自动较优及 OOM 降 batch 机制"""
import os
import sys
import shutil
import glob
import argparse
from pathlib import Path
import torch
from ultralytics import YOLO

BACKEND_DIR = Path(__file__).resolve().parents[1]

def train():
    # 命令行参数解析
    parser = argparse.ArgumentParser()
    parser.add_argument('--epochs', type=int, default=100, help='训练轮数')
    parser.add_argument('--imgsz', type=int, default=640, help='图像尺寸')
    parser.add_argument('--batch', type=int, default=8, help='批大小')
    parser.add_argument('--device', type=str, default='0', help='GPU设备号')
    args = parser.parse_args()

    # 1. 严格检查 GPU
    if not torch.cuda.is_available():
        print("错误：CUDA不可用，检测训练必须使用GPU进行！")
        sys.exit(1)
        
    print(f"=== GPU 设备检查 ===")
    print(f"torch.cuda.is_available() = {torch.cuda.is_available()}")
    print(f"torch.version.cuda = {torch.version.cuda}")
    print(f"GPU Name = {torch.cuda.get_device_name(0)}")
    
    yaml_path = str(BACKEND_DIR / "datasets" / "orange_date_detect" / "data.yaml")
    dest_path = str(BACKEND_DIR / "models" / "orange_date" / "orange_date_det_best.pt")
    
    if not os.path.exists(yaml_path):
        print(f"错误：数据集配置文件不存在: {yaml_path}")
        sys.exit(1)
        
    # 2. 自动定位上一轮训练最好的权重文件，续训下一轮
    prev_paths = [
        dest_path,
        str(BACKEND_DIR / "runs" / "detect" / "train-5" / "weights" / "best.pt"),
        str(BACKEND_DIR / "runs" / "detect" / "train-4" / "weights" / "best.pt"),
    ]
    previous_weight = "yolov8n.pt"
    for path in prev_paths:
        if os.path.exists(path):
            previous_weight = path
            print(f"找到上一轮最佳权重，将基于此进行续训: {path}")
            break
    if previous_weight == "yolov8n.pt":
        print("警告：未找到上一轮权重，将从官方预训练权重 yolov8n.pt 开始训练。")

    # 3. 自动调节 batch size (以参数 batch 为起始，依次折半降级)
    start_batch = args.batch
    batches = [start_batch]
    if start_batch > 4:
        batches.append(4)
    if start_batch > 2:
        batches.append(2)
        
    success = False
    
    for batch in batches:
        print(f"\n[尝试启动] Epochs={args.epochs}, Imgsz={args.imgsz}, Batch={batch}, Device={args.device}...")
        try:
            # 清理 CUDA 缓存
            torch.cuda.empty_cache()
            
            # 加载上一轮的最佳模型权重
            model = YOLO(previous_weight)
            
            # 开始训练，开启针对叶片识别优化的自定义增强
            model.train(
                data=yaml_path,
                epochs=args.epochs,
                imgsz=args.imgsz,
                batch=batch,
                device=args.device,
                workers=0,
                fraction=1.0,  # 强制全数据集训练
                val=True,
                verbose=True,
                lr0=0.001,      # 降低初始学习率用于微调
                patience=25,     # 早停时间
                project=str(BACKEND_DIR / "runs" / "detect"),
                name="continue_leaves_v2",
                exist_ok=True,   # 允许覆盖或继续在这个文件夹下写入
                # 数据增强优化，特别关注叶片细粒度病斑
                hsv_h=0.015,
                hsv_s=0.7,
                hsv_v=0.4,
                degrees=15.0,
                translate=0.1,
                scale=0.5,
                fliplr=0.5,
                flipud=0.5,
                mosaic=0.5,
                mixup=0.0,
                close_mosaic=10  # 训练结束前最后10个 epoch 关闭 mosaic
            )
            success = True
            break
        except Exception as e:
            err_msg = str(e).lower()
            if "out of memory" in err_msg or "oom" in err_msg or "cuda error" in err_msg or "device-side assert" in err_msg:
                print(f"【显存不足警告】以 batch={batch} 训练发生显存溢出错误，即将降级重试。")
            else:
                print(f"【训练错误】发生非显存相关的未知错误: {e}")
                print("即将尝试较小 batch size...")
                
    if not success:
        print("【严重错误】所有 batch 尝试均已失败，无法完成模型训练。")
        sys.exit(1)
        
    # 4. 寻找生成的 best.pt (在 continue_leaves_v2 目录下)
    new_best_pt = str(BACKEND_DIR / "runs" / "detect" / "continue_leaves_v2" / "weights" / "best.pt")
    
    if not os.path.exists(new_best_pt):
        # 兜底查找
        best_paths = (
            glob.glob(str(BACKEND_DIR / "runs" / "detect" / "continue_leaves_v2*" / "weights" / "best.pt")) +
            glob.glob(str(BACKEND_DIR / "runs" / "detect" / "**" / "continue_leaves_v2*" / "weights" / "best.pt"), recursive=True)
        )
        if best_paths:
            new_best_pt = max(best_paths, key=os.path.getmtime)
        else:
            print("错误：未能找到训练生成的 best.pt 权重文件！")
            sys.exit(1)
            
    print(f"找到本轮训练最佳权重: {new_best_pt}")
    
    # 5. 备份上一轮模型，实现回退能力
    if os.path.exists(dest_path):
        backup_path = dest_path.replace("_best.pt", "_best_prev.pt")
        try:
            shutil.copy2(dest_path, backup_path)
            print(f"已备份上一轮最佳权重至: {backup_path}")
        except Exception as backup_err:
            print(f"备份上一轮权重失败 (非致命错误): {backup_err}")
            
    # 6. 拷贝到后端加载位置
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    shutil.copy2(new_best_pt, dest_path)
    print(f"【完成】本轮最佳检测模型已成功保存并替换至: {dest_path}")

if __name__ == "__main__":
    train()
