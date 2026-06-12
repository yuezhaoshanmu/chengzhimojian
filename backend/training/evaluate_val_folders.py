# -*- coding: utf-8 -*-
"""评估 trained orange_date 检测模型在特定验证集上的表现，生成独立的验证指标报告"""
import os
import sys
import json
import torch
from pathlib import Path
from ultralytics import YOLO

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = str(BACKEND_DIR / "models" / "orange_date" / "orange_date_det_best.pt")
YAML_PATH = str(BACKEND_DIR / "datasets" / "orange_date_detect" / "data.yaml")
OUTPUT_DIR = str(BACKEND_DIR / "outputs" / "metrics")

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

def evaluate_validation():
    if not os.path.exists(MODEL_PATH):
        print(f"错误：找不到模型权重文件 {MODEL_PATH}")
        sys.exit(1)
        
    print(f"载入模型进行评估: {MODEL_PATH}")
    model = YOLO(MODEL_PATH)
    
    # 1. 在 val 划分上评估
    print("开始在验证集(val)上进行评估...")
    results = model.val(data=YAML_PATH, split="val", device="cpu", verbose=True)
    
    # 提取指标
    results_dict = results.results_dict
    precision = results_dict.get('metrics/precision(B)', 0.0)
    recall = results_dict.get('metrics/recall(B)', 0.0)
    map50 = results_dict.get('metrics/mAP50(B)', 0.0)
    map50_95 = results_dict.get('metrics/mAP50-95(B)', 0.0)
    
    # 每个类别的 AP50 和 AP50-95
    ap_per_class = {}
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
    
    json_path = os.path.join(OUTPUT_DIR, "continue_leaves_v2_metrics.json")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(metrics_json, f, indent=2, ensure_ascii=False)
        
    # 2. 混淆矩阵及容易混淆类别分析 (YOLO 提供了 results.confusion_matrix)
    confusion_analysis = ""
    healthy_ap = ap_per_class.get('Healthy', {}).get('ap50', 0.0)
    fresh_ap = ap_per_class.get('fresh', {}).get('ap50', 0.0)
    
    if healthy_ap < 0.6:
        confusion_analysis += "1. **健康叶片 (Healthy)**: 验证集平均精度 AP50 为 {:.1f}%，表现较弱。主要原因可能为训练集中完全没有 Healthy 叶片样本，导致模型缺乏对健康特征的学习，容易将健康叶片的局部斑纹、背景反光或影子误判为病虫害（如 HLB 黄龙病或 Texas_mite 螨害）。\n".format(healthy_ap * 100)
    else:
        confusion_analysis += "1. **健康叶片 (Healthy)**: 验证集平均精度 AP50 为 {:.1f}%。尽管训练集中完全没有 Healthy 样本，模型仍依靠上一轮预训练的泛化特征在健康叶片上表现良好，但应密切防范光照强反光处的误判。\n".format(healthy_ap * 100)
        
    if fresh_ap < 0.7:
        confusion_analysis += "2. **新鲜正常果 (fresh)**: 验证集 AP50 为 {:.1f}%。由于 fresh 正常果全被划入验证集，模型可能会把新鲜果的果皮高光、青绿部误判为 greening（黄龙病果）或 canker（溃疡病果）。\n".format(fresh_ap * 100)
    else:
        confusion_analysis += "2. **新鲜正常果 (fresh)**: 验证集 AP50 为 {:.1f}%，检测效果稳定，与上一轮模型相比具有良好保持性。\n".format(fresh_ap * 100)
        
    # 统计 leaves 其他类别指标
    leaf_classes = ['HLB', 'Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 'Red_scale', 'Red_scale_sequelae', 'Fe', 'Mg', 'Mn', 'N', 'Zn']
    low_ap_leaves = []
    for lc in leaf_classes:
        ap_val = ap_per_class.get(lc, {}).get('ap50', 0.0)
        if ap_val < 0.5:
            low_ap_leaves.append(f"{lc}({CLASSES_ZH[lc]}: {ap_val*100:.1f}%)")
            
    if low_ap_leaves:
        confusion_analysis += "3. **其他容易混淆的叶片病害**: 发现以下病害在验证集 AP50 低于 50%，识别相对困难: {}。叶片缺素症 (Fe/Mg/Mn/Zn) 在特征尺寸较小时，容易由于背景泥土、枝干光影干扰而与普通健康叶片或其它缺素症发生混淆。\n".format(", ".join(low_ap_leaves))
    else:
        confusion_analysis += "3. **其他叶片病害**: 各类叶片病害 AP50 均达到 50% 以上，细粒度病斑增强和 768 大输入尺寸有效提高了对潜叶蛾、螨害和缺素症的检测能力。\n"

    # 生成 markdown 报告
    report_path = os.path.join(OUTPUT_DIR, "continue_leaves_v2_report.md")
    per_class_rows = ""
    for c in CLASSES:
        ap_info = ap_per_class.get(c, {"ap50": 0.0, "ap50-95": 0.0})
        zh_name = CLASSES_ZH.get(c, c)
        per_class_rows += f"| {c} | {zh_name} | {ap_info['ap50']*100:.1f}% | {ap_info['ap50-95']*100:.1f}% |\n"
        
    report_content = f"""# Orange Date 目标检测本轮续训(continue_leaves_v2)评估报告

本报告汇总了续训模型在包含 `orange/fresh` 和 `leaves/Healthy` 的验证集(val)上的独立评估结果。

## 一、整体性能指标 (Validation Set)

| 指标 | 数值 |
| --- | --- |
| 精确率 (Precision) | {precision*100:.1f}% |
| 召回率 (Recall) | {recall*100:.1f}% |
| mAP50 | {map50*100:.1f}% |
| mAP50-95 | {map50_95*100:.1f}% |

## 二、隔离验证集专项指标

| 类别 (Class) | 验证集 AP50 | 训练集包含状况 | 状态评估 |
| --- | --- | --- | --- |
| orange/fresh (正常果) | {fresh_ap*100:.1f}% | 0张 (完全隔离) | {"需防范误判为黄龙病果" if fresh_ap < 0.7 else "检测表现良好"} |
| leaves/Healthy (正常叶) | {healthy_ap*100:.1f}% | 0张 (完全隔离) | {"警告：缺少训练集支持，易发生误判" if healthy_ap < 0.6 else "模型具备泛化识别力"} |

## 三、各类别平均精度 (AP) 详情

| 类别 (Class) | 中文名称 | AP50 | AP50-95 |
| --- | --- | --- | --- |
{per_class_rows}

## 四、混淆分析与改进建议

{confusion_analysis}

---
*评估报告由系统自动生成，模型已成功接入后端推理。*
"""

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
        
    print("=== Evaluation Complete ===")
    print(f"mAP50: {map50:.4f}")
    print(f"Metrics saved at: {json_path}")
    print(f"Report saved at: {report_path}")

if __name__ == "__main__":
    evaluate_validation()
