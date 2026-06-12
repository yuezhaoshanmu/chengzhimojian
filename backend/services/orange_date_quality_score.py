# -*- coding: utf-8 -*-
"""根据 orange_date 检测类别与置信度计算品质评分或健康评分。"""

def calculate_score(label: str, confidence: float):
    """
    根据检测出的类别及其置信度，计算相应的品质或健康评分。
    
    参数:
    - label: 规范化后的类别名 (如 'fresh', 'HLB', 'Healthy' 等，支持带前缀 'fruit_' 或 'leaf_')
    - confidence: 预测置信度 (0.0 到 1.0)
    
    返回字典:
    {
        "object_type": "fruit" | "leaf",
        "quality_score": int (仅 fruit 有),
        "quality_grade": str (仅 fruit 有),
        "health_score": int (仅 leaf 有),
        "risk_level": "low" | "medium" | "high",
        "score_note": str
    }
    """
    # 统一去掉可能存在的前缀
    clean_label = label
    if clean_label.startswith("fruit_"):
        clean_label = clean_label.replace("fruit_", "")
    elif clean_label.startswith("leaf_"):
        clean_label = clean_label.replace("leaf_", "")
        
    # 定义类别归属
    fruit_classes = {'fresh', 'unripe', 'blackspot', 'canker', 'greening', 'grenning'}
    leaf_classes = {
        'Healthy', 'HLB', 'Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 
        'Red_scale', 'Red_scale_sequelae', 'Fe', 'Mg', 'Mn', 'N', 'Zn'
    }
    
    # 兼容性归一
    if clean_label == 'grenning':
        clean_label = 'greening'
        
    note = "评分基于 orange_date 检测类别与置信度，不再使用旧 HSV 兜底规则"
    
    # 1. 如果是水果类别
    if clean_label in fruit_classes:
        if clean_label == 'fresh':
            score = int(90 + confidence * 10)
            grade = "优质 / 新鲜正常"
            risk = "low"
        elif clean_label == 'unripe':
            score = int(60 + confidence * 15)
            grade = "未成熟"
            risk = "medium"
        elif clean_label == 'blackspot':
            score = int(max(0, 40 - confidence * 40))
            grade = "腐坏 / 劣质"
            risk = "high"
        elif clean_label == 'canker':
            score = int(max(0, 50 - confidence * 30))
            grade = "病害果 / 溃疡"
            risk = "high"
        else: # greening
            score = int(max(0, 45 - confidence * 35))
            grade = "病害果 / 黄龙病"
            risk = "high"
            
        return {
            "object_type": "fruit",
            "quality_score": score,
            "quality_grade": grade,
            "risk_level": risk,
            "score_note": note
        }
        
    # 2. 如果是叶片类别
    elif clean_label in leaf_classes:
        if clean_label == 'Healthy':
            score = int(90 + confidence * 10)
            risk = "low"
        elif clean_label == 'HLB':
            score = int(max(0, (1.0 - confidence) * 70))
            risk = "high"
        elif clean_label in ('Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 'Red_scale', 'Red_scale_sequelae'):
            score = int(max(0, (1.0 - confidence) * 70))
            risk = "high" if clean_label == 'HLB' else "medium"
        else: # 缺素
            score = int(max(0, (1.0 - confidence) * 70))
            risk = "medium"
            
        if clean_label == 'HLB':
            risk = "high"
            
        return {
            "object_type": "leaf",
            "health_score": score,
            "risk_level": risk,
            "score_note": note
        }
        
    # 3. 兜底未匹配项
    return {
        "object_type": "fruit",
        "quality_score": 60,
        "quality_grade": "普通 / 未明",
        "risk_level": "medium",
        "score_note": "未匹配到类别，采用默认兜底品质评分"
    }
