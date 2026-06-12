# -*- coding: utf-8 -*-
"""评估 trained orange_date 检测模型，生成评估指标 JSON 和 markdown 报告"""
import os
import sys
import json
import torch
from pathlib import Path
from ultralytics import YOLO

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = str(BACKEND_DIR / "models" / "orange_date" / "orange_date_det_best.pt")
YAML_PATH = str(BACKEND_DIR / "datasets" / "orange_date_detect" / "data.yaml")
OUTPUT_DIR = str(BACKEND_DIR / "outputs" / "metrics" / "orange_date_detection")

CLASSES = [
    'blackspot', 'greening', 'canker', 'unripe', 'fresh',
    'Healthy', 'HLB', 'Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 
    'Red_scale', 'Red_scale_sequelae', 'Fe', 'Mg', 'Mn', 'N', 'Zn'
]

CLASSES_ZH = {
    'blackspot': "腐坏 / 黑斑腐坏",
    'greening': "黄龙病果",
    'canker': "溃疡病果",
    'unripe': "未成熟果",
    'fresh': "新鲜正常果",
    'Healthy': "健康叶片",
    'HLB': "黄龙病叶片",
    'Greasy_spot': "脂点黄斑病",
    'Citrus_leafminer': "柑橘潜叶蛾",
    'Texas_mite': "德克萨斯柑橘螨 / 侧多食跗线螨",
    'Red_scale': "红圆蚧 / 红介壳虫",
    'Red_scale_sequelae': "红圆蚧后遗症叶片",
    'Fe': "缺铁",
    'Mg': "缺镁",
    'Mn': "缺锰",
    'N': "缺氮",
    'Zn': "缺锌"
}

def evaluate():
    if not os.path.exists(MODEL_PATH):
        print(f"错误：找不到模型权重文件 {MODEL_PATH}")
        sys.exit(1)
        
    print(f"载入模型进行评估: {MODEL_PATH}")
    model = YOLO(MODEL_PATH)
    
    # 在 test 划分上评估
    print("开始在测试集(test)上进行评估...")
    results = model.val(data=YAML_PATH, split="test", device=0, verbose=True)
    
    # 提取指标
    results_dict = results.results_dict
    precision = results_dict.get('metrics/precision(B)', 0.0)
    recall = results_dict.get('metrics/recall(B)', 0.0)
    map50 = results_dict.get('metrics/mAP50(B)', 0.0)
    map50_95 = results_dict.get('metrics/mAP50-95(B)', 0.0)
    
    # 每个类别的 AP50 和 AP50-95
    ap_per_class = {}
    
    # results.box.ap50 是一个 [num_classes] 的 array/tensor
    ap50_values = getattr(results.box, 'ap50', [])
    ap_values = getattr(results.box, 'ap', []) # AP50-95
    
    names = model.names
    for idx, c_idx in enumerate(results.ap_class_index):
        class_name = names.get(int(c_idx), str(c_idx))
        class_ap50 = float(ap50_values[idx]) if idx < len(ap50_values) else 0.0
        class_ap50_95 = float(ap_values[idx]) if idx < len(ap_values) else 0.0
        ap_per_class[class_name] = {
            "ap50": round(class_ap50, 4),
            "ap50-95": round(class_ap50_95, 4)
        }
        
    # 保存结果为 JSON
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    metrics_json = {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "mAP50": round(map50, 4),
        "mAP50-95": round(map50_95, 4),
        "per_class_ap": ap_per_class
    }
    
    json_path = os.path.join(OUTPUT_DIR, "final_metrics.json")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(metrics_json, f, indent=2, ensure_ascii=False)
        
    # 生成 markdown 报告
    report_path = os.path.join(OUTPUT_DIR, "final_training_report.md")
    
    per_class_rows = ""
    for c in CLASSES:
        ap_info = ap_per_class.get(c, {"ap50": 0.0, "ap50-95": 0.0})
        zh_name = CLASSES_ZH.get(c, c)
        per_class_rows += f"| {c} | {zh_name} | {ap_info['ap50']*100:.1f}% | {ap_info['ap50-95']*100:.1f}% |\n"
        
    report_content = f"""# Orange Date 目标检测模型评估报告

本报告汇总了 YOLOv8n 检测模型在 `orange_date` 测试集上的性能评估指标。

## 一、整体性能指标

| 指标 | 数值 |
| --- | --- |
| 精确率 (Precision) | {precision*100:.1f}% |
| 召回率 (Recall) | {recall*100:.1f}% |
| mAP50 | {map50*100:.1f}% |
| mAP50-95 | {map50_95*100:.1f}% |

## 二、各类别平均精度 (AP)

| 类别 (Class) | 中文名称 | AP50 | AP50-95 |
| --- | --- | --- | --- |
{per_class_rows}
## 三、说明与建议

1. **类别映射与标注修正**：在数据预处理阶段，已自动纠正了黄龙病叶片类别中被错误标注为 `Healthy` 的框，使其能够正确区分叶片健康与黄龙病。
2. **小样本表现**：在测试集表现出良好的检测能力。推荐在后续收集到更多真实果园图像时持续迭代训练，增强在复杂背景下的鲁棒性。
"""

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
        
    print("=== Evaluation Complete ===")
    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print(f"mAP50: {map50:.4f}")
    print(f"Metrics saved at: {json_path}")
    print(f"Report saved at: {report_path}")

if __name__ == "__main__":
    evaluate()
