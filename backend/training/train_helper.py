# -*- coding: utf-8 -*-
"""训练通用辅助模块。

提供：
1. CUDA GPU 检查。
2. 自动降 batch 训练逻辑。
3. 准确度/精确率/召回率/F1/混淆矩阵的计算与保存。
"""

import json
import os
import shutil
import sys
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix, classification_report
from ultralytics import YOLO

def check_gpu():
    """验证 GPU 可用性。如果不可用则退出程序。"""
    print("正在进行 GPU 启动前检查...")
    if not torch.cuda.is_available():
        print("错误：未检测到 CUDA，禁止使用 CPU 进行正式训练！")
        sys.exit(1)
    
    device_name = torch.cuda.get_device_name(0)
    cuda_version = torch.version.cuda
    print(f"GPU 检测通过:")
    print(f"  - CUDA Available: True")
    print(f"  - GPU Name: {device_name}")
    print(f"  - CUDA Version: {cuda_version}")
    return 0

def get_validation_data(val_dir: Path, model):
    """读取验证集上的所有图片路径和其真实标签 ID。"""
    img_paths = []
    y_true = []
    
    class_to_idx = model.names
    # 建立类别名到索引的反向映射
    idx_to_class = {int(k): v for k, v in class_to_idx.items()}
    class_to_idx_inv = {v: k for k, v in idx_to_class.items()}
    
    # 扫描子目录
    for sub in val_dir.iterdir():
        if sub.is_dir():
            cls_name = sub.name
            if cls_name in class_to_idx_inv:
                cls_idx = class_to_idx_inv[cls_name]
                for f in sub.glob("*"):
                    if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
                        img_paths.append(str(f))
                        y_true.append(cls_idx)
            else:
                print(f"警告：子文件夹 '{cls_name}' 不在模型类别中: {list(class_to_idx_inv.keys())}")
                
    return img_paths, y_true, idx_to_class

def evaluate_and_plot(model, val_dir: Path, output_metrics_path: Path, output_cm_path: Path):
    """手动预测验证集，计算并生成指标和混淆矩阵图片。"""
    print(f"正在评估模型，验证集目录: {val_dir}")
    img_paths, y_true, idx_to_class = get_validation_data(val_dir, model)
    if not img_paths:
        print("未找到任何验证集图片，跳过评估。")
        return {}
        
    y_pred = []
    y_pred_probs = []
    
    # 批量预测以提高速度
    batch_size = 32
    for i in range(0, len(img_paths), batch_size):
        batch_paths = img_paths[i:i+batch_size]
        results = model(batch_paths, verbose=False)
        for r in results:
            probs = r.probs
            if probs is not None:
                top1_idx = int(probs.top1)
                y_pred.append(top1_idx)
                y_pred_probs.append(probs.data.cpu().numpy().tolist())
            else:
                # 兜底
                y_pred.append(0)
                y_pred_probs.append([])

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    labels = sorted(idx_to_class.keys())
    target_names = [idx_to_class[i] for i in labels]

    # 计算指标
    acc = accuracy_score(y_true, y_pred)
    precision, recall, f1, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average='macro', zero_division=0)
    
    # 计算 top-5 准确率
    top5_acc = None
    n_classes = len(idx_to_class)
    if n_classes >= 5:
        correct_top5 = 0
        for idx, probs_list in enumerate(y_pred_probs):
            if probs_list:
                top5_indices = np.argsort(probs_list)[-5:]
                if y_true[idx] in top5_indices:
                    correct_top5 += 1
        top5_acc = correct_top5 / len(y_true)
        
    # 计算每类准确率
    class_acc = {}
    report = classification_report(y_true, y_pred, labels=labels, target_names=target_names, output_dict=True, zero_division=0)
    for c_name in idx_to_class.values():
        if c_name in report:
            class_acc[c_name] = report[c_name]['recall'] # recall for a class is its accuracy
            
    # 混淆矩阵绘图
    labels = [idx_to_class[i] for i in sorted(idx_to_class.keys())]
    cm = confusion_matrix(y_true, y_pred, labels=sorted(idx_to_class.keys()))
    
    plt.figure(figsize=(10, 8))
    plt.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
    plt.title('Confusion Matrix')
    plt.colorbar()
    tick_marks = np.arange(len(labels))
    plt.xticks(tick_marks, labels, rotation=45, ha='right')
    plt.yticks(tick_marks, labels)
    
    # 填充数字
    thresh = cm.max() / 2.
    for i, j in np.ndindex(cm.shape):
        plt.text(j, i, format(cm[i, j], 'd'),
                 horizontalalignment="center",
                 color="white" if cm[i, j] > thresh else "black")
                 
    plt.tight_layout()
    plt.ylabel('True label')
    plt.xlabel('Predicted label')
    
    output_cm_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(str(output_cm_path), dpi=150, bbox_inches='tight')
    plt.close()
    
    metrics_summary = {
        "accuracy": float(acc),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "top1_accuracy": float(acc),
        "top5_accuracy": float(top5_acc) if top5_acc is not None else None,
        "class_accuracy": class_acc
    }
    
    # 保存指标 JSON
    output_metrics_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_summary, f, ensure_ascii=False, indent=2)
        
    print(f"指标计算完成，已保存至: {output_metrics_path}")
    print(f"混淆矩阵图片已保存至: {output_cm_path}")
    return metrics_summary

def train_model(data_dir: Path, model_name: str, task_name: str, epochs: int, imgsz: int, init_batch: int, device: int, target_best_pt: Path, output_metrics_path: Path, output_cm_path: Path):
    """带 OOM 降级策略的训练。"""
    # 1. 检查 GPU
    check_gpu()
    
    # 确保 processed 数据目录存在
    train_dir = data_dir / 'train'
    val_dir = data_dir / 'val'
    if not train_dir.exists() or not val_dir.exists():
        raise SystemExit(f"错误：未找到训练或验证目录: {data_dir}，请运行 prepare_orange_date_dataset.py")
        
    classes = sorted([p.name for p in train_dir.iterdir() if p.is_dir()])
    print(f"开始训练 {task_name}，类别: {classes}")

    backend_dir = Path(__file__).resolve().parents[1]
    
    batch = init_batch
    results = None
    trained_model = None
    
    # 降级尝试循环
    while batch >= 4:
        try:
            print(f"\n>>> 尝试使用 batch_size = {batch} 进行训练...")
            model = YOLO(model_name)
            # YOLOv8n-cls
            results = model.train(
                data=str(data_dir),
                epochs=epochs,
                imgsz=imgsz,
                batch=batch,
                device=device,
                project=str(backend_dir / 'runs' / 'orange_date'),
                name=task_name,
                exist_ok=True,
                workers=0, # Windows下设为0防死锁
                fraction=1.0, # 强制 1.0 fraction
                cache=True # 开启内存缓存
            )
            # 训练成功，加载训练好的 best 模型
            save_dir = Path(getattr(results, 'save_dir', backend_dir / 'runs' / 'orange_date' / task_name))
            best_pt = save_dir / 'weights' / 'best.pt'
            
            target_best_pt.parent.mkdir(parents=True, exist_ok=True)
            if best_pt.exists():
                shutil.copy2(best_pt, target_best_pt)
                print(f"成功将 best.pt 拷贝到: {target_best_pt}")
            else:
                print(f"警告：未找到 best.pt，路径为: {best_pt}")
                
            trained_model = YOLO(str(target_best_pt))
            break
            
        except RuntimeError as e:
            err_msg = str(e)
            if "out of memory" in err_msg.lower():
                print(f"警告：CUDA 显存不足 (OOM)，当前 batch_size: {batch}")
                torch.cuda.empty_cache()
                batch = batch // 2
                if batch < 4:
                    print("错误：batch_size 已降至 4 以下，仍发生 OOM，停止训练！")
                    raise e
            else:
                raise e

    if trained_model is None:
        raise RuntimeError("模型训练失败！")
        
    # 评估
    metrics = evaluate_and_plot(trained_model, val_dir, output_metrics_path, output_cm_path)
    return metrics
