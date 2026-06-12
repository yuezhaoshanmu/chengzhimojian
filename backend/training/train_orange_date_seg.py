# -*- coding: utf-8 -*-
"""训练 orange_date YOLOv8 分割模型，支持 GPU 自动较优及 OOM 降 batch 机制"""
import os
import sys
import shutil
import glob
import argparse
import json
from pathlib import Path
import torch
from ultralytics import YOLO

BACKEND_DIR = Path(__file__).resolve().parents[1]

def train():
    # 命令行参数解析
    parser = argparse.ArgumentParser()
    parser.add_argument('--epochs', type=int, default=100, help='训练轮数')
    parser.add_argument('--imgsz', type=int, default=640, help='图像尺寸')
    parser.add_argument('--batch', type=int, default=4, help='批大小')
    parser.add_argument('--device', type=str, default='0', help='GPU设备号')
    args = parser.parse_args()

    yaml_path = str(BACKEND_DIR / "datasets" / "orange_date_seg" / "data.yaml")
    dest_path = str(BACKEND_DIR / "models" / "orange_date" / "orange_date_seg_best.pt")
    
    # 检查是否存在分割数据集
    if not os.path.exists(yaml_path):
        print("未检测到有效的分割(polygon)标注或分割数据集配置文件不存在，跳过分割模型训练。")
        sys.exit(0)

    # 1. 严格检查 GPU
    if not torch.cuda.is_available():
        print("错误：CUDA不可用，检测训练必须使用GPU进行！")
        sys.exit(1)
        
    print(f"=== GPU 设备检查 ===")
    print(f"torch.cuda.is_available() = {torch.cuda.is_available()}")
    print(f"torch.version.cuda = {torch.version.cuda}")
    print(f"GPU Name = {torch.cuda.get_device_name(0)}")
    
    # 2. 自动调节 batch size (以参数 batch 为起始，依次折半降级)
    start_batch = args.batch
    batches = [start_batch]
    if start_batch > 2:
        batches.append(2)
        
    success = False
    
    for batch in batches:
        print(f"\n[尝试启动分割训练] Epochs={args.epochs}, Imgsz={args.imgsz}, Batch={batch}, Device={args.device}...")
        try:
            # 清理 CUDA 缓存
            torch.cuda.empty_cache()
            
            # 加载预训练分割模型
            model = YOLO("yolov8n-seg.pt")
            
            # 开始训练
            model.train(
                data=yaml_path,
                epochs=args.epochs,
                imgsz=args.imgsz,
                batch=batch,
                device=args.device,
                workers=0,
                fraction=1.0,
                val=True,
                verbose=True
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
        
    # 3. 寻找生成的 best.pt
    best_paths = glob.glob(str(BACKEND_DIR / "runs" / "segment" / "train*" / "weights" / "best.pt"))
    if not best_paths:
        print("错误：未能找到训练生成的 best.pt 权重文件！")
        sys.exit(1)
        
    latest_best_pt = max(best_paths, key=os.path.getmtime)
    print(f"找到最佳训练权重: {latest_best_pt}")
    
    # 4. 拷贝到指定位置
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    shutil.copy2(latest_best_pt, dest_path)
    print(f"【完成】最佳分割模型已保存至: {dest_path}")

if __name__ == "__main__":
    train()
