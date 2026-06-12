# -*- coding: utf-8 -*-
"""训练 orange_date 统一分类模型。"""

import argparse
from pathlib import Path
import sys

# 确保 backend 目录在 sys.path 中
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from training.train_helper import train_model

def main():
    parser = argparse.ArgumentParser(description="Train orange_date unified classification model.")
    parser.add_argument("--data", default="datasets/orange_date_processed/unified_cls")
    parser.add_argument("--model", default="yolov8n-cls.pt")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=224)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--device", default="0")
    args = parser.parse_args()

    data_dir = BACKEND_DIR / args.data
    target_best_pt = BACKEND_DIR / "models" / "orange_date" / "orange_date_unified_cls_best.pt"
    output_metrics_path = BACKEND_DIR / "outputs" / "metrics" / "orange_date" / "unified_cls_metrics.json"
    output_cm_path = BACKEND_DIR / "outputs" / "metrics" / "orange_date" / "unified_cls_confusion_matrix.png"

    # 转换 device 为 int 或 str
    try:
        device_id = int(args.device)
    except ValueError:
        device_id = args.device

    print(">>> 启动统一分类模型 (unified_cls) 训练流程...")
    metrics = train_model(
        data_dir=data_dir,
        model_name=args.model,
        task_name="orange_date_unified_cls",
        epochs=args.epochs,
        imgsz=args.imgsz,
        init_batch=args.batch,
        device=device_id,
        target_best_pt=target_best_pt,
        output_metrics_path=output_metrics_path,
        output_cm_path=output_cm_path
    )
    print(">>> 统一分类模型 (unified_cls) 训练及验证完成！")
    print(f"指标结果: {metrics}")

if __name__ == "__main__":
    main()
