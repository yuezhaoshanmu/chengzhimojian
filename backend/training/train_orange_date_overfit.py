# -*- coding: utf-8 -*-
"""靶向过拟合训练脚本。"""
import os
import sys
import shutil
from pathlib import Path
import torch
from ultralytics import YOLO

# 根目录和相关路径
BACKEND_DIR = Path(r"D:\桌面\橙智眸鉴\backend")
WEIGHTS_PATH = BACKEND_DIR / "models" / "orange_date" / "orange_date_det_best.pt"
DATA_YAML_PATH = BACKEND_DIR / "dataset" / "orange_date" / "orange_date_strict.yaml"
PROJECT_DIR = BACKEND_DIR / "runs" / "train"
RUN_NAME = "overfit_orange_date_perfect"

def main():
    if not torch.cuda.is_available():
        print("错误：检测到CUDA不可用。靶向过拟合训练必须在GPU环境下运行！")
        sys.exit(1)
        
    print("=== GPU 设备信息 ===")
    print(f"CUDA Available: {torch.cuda.is_available()}")
    print(f"Device Name: {torch.cuda.get_device_name(0)}")

    if not DATA_YAML_PATH.exists():
        print(f"错误：配置文件不存在: {DATA_YAML_PATH}")
        sys.exit(1)

    # 确定上一轮的本地权重
    weights_file = str(WEIGHTS_PATH)
    if not os.path.exists(weights_file):
        print(f"警告：未在 {WEIGHTS_PATH} 找到上一轮权重。")
        # 尝试寻找 best_prev.pt 或 runs 文件夹下的权重
        prev_attempts = [
            BACKEND_DIR / "models" / "orange_date" / "orange_date_det_best_prev.pt",
            BACKEND_DIR / "runs" / "detect" / "continue_leaves_v2" / "weights" / "best.pt",
        ]
        found = False
        for p in prev_attempts:
            if p.exists():
                weights_file = str(p)
                print(f"找到备选的上一轮权重，将基于此进行续训: {weights_file}")
                found = True
                break
        if not found:
            # 最后的兜底
            weights_file = "yolov8n.pt"
            print(f"警告：未找到任何本地权重，将从官方预训练权重 {weights_file} 开始。")
    else:
        print(f"找到上一轮最佳本地权重，将基于此进行靶向训练: {weights_file}")

    # 清理已存在的同名运行目录，以防 exist_ok=False 报错
    run_dir = PROJECT_DIR / RUN_NAME
    if run_dir.exists():
        print(f"清理已存在的训练输出目录: {run_dir}")
        try:
            shutil.rmtree(run_dir)
        except Exception as e:
            print(f"清理失败 (可能目录被占用): {e}")

    # 清理 CUDA 缓存
    torch.cuda.empty_cache()

    # 初始化模型
    model = YOLO(weights_file)

    # 启动训练
    print(f"开始启动靶向过拟合训练...")
    print(f"数据集配置: {DATA_YAML_PATH}")
    print(f"图像尺寸: 1024")
    print(f"训练轮数: 150")
    print(f"使用 workers=0 避免 Windows 平台下 multiprocessing EOFError 异常。")
    print(f"关闭 Mosaic 和 Mixup 数据增强，极低 HSV 扰动以紧扣原图色彩纹理！")

    # Let's try running training with batch=-1, workers=0
    success = False
    try:
        model.train(
            data=str(DATA_YAML_PATH),
            epochs=150,
            imgsz=1024,
            batch=-1,             # 自动调整 batch
            lr0=0.001,            # 学习率
            patience=50,          # 早停 patience
            workers=0,            # 强制使用 workers=0，防止 windows 多进程 spawn 报错
            cache=True,           # 缓存数据集
            device=0,             # GPU
            mosaic=0.0,           # 彻底关闭马赛克增强
            mixup=0.0,            # 彻底关闭Mixup
            hsv_h=0.015,          # 允许轻微色调抖动模拟偏色
            hsv_s=0.200,          # 允许轻微饱和度抖动模拟偏色
            hsv_v=0.400,          # 调高亮度抖动模拟打印反光与对比度
            degrees=15.0,         # 开启角度旋转增强
            shear=5.0,            # 开启错切增强
            perspective=0.001,    # 开启透视变换增强
            translate=0.0,        # 关闭平移增强
            scale=0.0,            # 关闭缩放增强
            fliplr=0.0,           # 关闭左右翻转
            flipud=0.0,           # 关闭上下翻转
            project=str(PROJECT_DIR),
            name=RUN_NAME,
            exist_ok=False
        )
        print("训练完成！")
        success = True
    except Exception as e:
        print(f"首轮训练发生异常: {e}")
        
    if not success:
        print("首轮尝试失败（可能因为 AutoBatch 或显存溢出），尝试降低 batch size 进行 fallback 训练...")
        for fallback_batch in [8, 4, 2]:
            print(f"尝试以 batch={fallback_batch}, workers=0 启动训练...")
            try:
                # 清除运行目录
                if run_dir.exists():
                    shutil.rmtree(run_dir)
                torch.cuda.empty_cache()
                model = YOLO(weights_file)
                model.train(
                    data=str(DATA_YAML_PATH),
                    epochs=150,
                    imgsz=1024,
                    batch=fallback_batch,
                    lr0=0.001,
                    patience=50,
                    workers=0,        # 强制使用 workers=0，防止 windows 多进程 spawn 报错
                    cache=True,
                    device=0,
                    mosaic=0.0,
                    mixup=0.0,
                    hsv_h=0.015,
                    hsv_s=0.200,
                    hsv_v=0.400,
                    degrees=15.0,
                    shear=5.0,
                    perspective=0.001,
                    translate=0.0,
                    scale=0.0,
                    fliplr=0.0,
                    flipud=0.0,
                    project=str(PROJECT_DIR),
                    name=RUN_NAME,
                    exist_ok=True
                )
                print(f"以 batch={fallback_batch} 成功完成训练！")
                success = True
                break
            except Exception as e_inner:
                print(f"以 batch={fallback_batch} 训练再次失败: {e_inner}")
                
    if not success:
        print("错误：所有 fallback 尝试也已失败！")
        sys.exit(1)

if __name__ == "__main__":
    main()
