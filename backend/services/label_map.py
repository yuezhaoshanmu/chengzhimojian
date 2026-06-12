# -*- coding: utf-8 -*-
"""视觉检测类别映射与展示配置。"""

LABEL_ZH = {
    'healthy': '健康',
    'canker': '溃疡病',
    'greening': '黄龙病',
    'black_spot': '黑斑病',
    'scab': '疮痂病',
    'melanose': '黑点病/煤烟病',
    'leaf_disease': '叶片病害',
    'pest_damage': '虫害损伤',
    'unknown_disease': '未知病害',
    'model_not_loaded': '未知 (模型未加载)',
    'rotten': '腐烂果',
    'defective': '瑕疵果',
    'premium': '优质果',
    'good': '良好果',
    'normal': '普通果',
    'ripe': '成熟',
    'unripe': '未成熟',
    'overripe': '过熟',
    'small': '小果',
    'medium': '中果',
    'large': '大果',
    'orange': '脐橙',
    'fruit': '果实',
}

LABEL_COLOR = {
    'healthy': '#22c55e',
    'canker': '#ef4444',
    'greening': '#f97316',
    'black_spot': '#a855f7',
    'scab': '#eab308',
    'melanose': '#8b5cf6',
    'leaf_disease': '#10b981',
    'pest_damage': '#f59e0b',
    'unknown_disease': '#64748b',
    'rotten': '#7f1d1d',
    'defective': '#f97316',
    'premium': '#22c55e',
    'good': '#3b82f6',
    'normal': '#eab308',
    'ripe': '#f97316',
    'unripe': '#22c55e',
    'overripe': '#b45309',
    'small': '#60a5fa',
    'medium': '#22c55e',
    'large': '#f97316',
    'orange': '#22c55e',
    'fruit': '#22c55e',
}

QUALITY_SCORE = {
    'premium': 95,
    'good': 84,
    'normal': 70,
    'defective': 48,
    'rotten': 25,
}

HIGH_RISK_LABELS = {'greening', 'canker', 'rotten', 'overripe'}
MEDIUM_RISK_LABELS = {
    'black_spot',
    'scab',
    'melanose',
    'leaf_disease',
    'pest_damage',
    'unknown_disease',
    'defective',
}


def zh(label):
    """返回类别中文名，未知类别保留原值。"""
    return LABEL_ZH.get(label, label or '')


def color_for(label, task=None):
    """返回标注框颜色。"""
    if label in LABEL_COLOR:
        return LABEL_COLOR[label]
    if task == 'pest':
        return '#ef4444'
    if task == 'quality':
        return '#3b82f6'
    if task == 'ripeness':
        return '#f97316'
    return '#22c55e'


def normalize_label(raw_label, task=None):
    """把不同数据集里的类别名尽量归一到项目标准英文类别。"""
    if raw_label is None:
        return 'unknown_disease' if task == 'pest' else 'normal'

    text = str(raw_label).strip().lower()
    normalized = (
        text.replace('-', '_')
        .replace(' ', '_')
        .replace('/', '_')
        .replace('__', '_')
    )

    # 病虫害/叶片病害数据集常见别名。
    if any(k in normalized for k in ('healthy', 'normal_leaf', 'good_leaf')):
        return 'healthy'
    if any(k in normalized for k in ('canker', 'ulcer')):
        return 'canker'
    if any(k in normalized for k in ('greening', 'huanglong', 'hlb')):
        return 'greening'
    if 'black' in normalized and 'spot' in normalized:
        return 'black_spot'
    if 'scab' in normalized:
        return 'scab'
    if any(k in normalized for k in ('melanose', 'sooty', 'smoke')):
        return 'melanose'
    if any(k in normalized for k in ('leaf', 'leaves')):
        return 'leaf_disease'
    if any(k in normalized for k in ('pest', 'insect', 'weevil', 'mite', 'damage')):
        return 'pest_damage'

    # 品质分类常见别名。
    if any(k in normalized for k in ('premium', 'excellent', 'best', 'fresh')):
        return 'premium'
    if any(k in normalized for k in ('good', 'ripe_good')):
        return 'good'
    if any(k in normalized for k in ('normal', 'average', 'medium_quality')):
        return 'normal'
    if any(k in normalized for k in ('defective', 'defect', 'bad', 'blemish')):
        return 'defective'
    if any(k in normalized for k in ('rotten', 'rot', 'mold', 'spoiled')):
        return 'rotten'

    # 成熟度与大小。
    if 'overripe' in normalized or 'over_ripe' in normalized:
        return 'overripe'
    if 'unripe' in normalized or 'un_ripe' in normalized or 'green' in normalized:
        return 'unripe'
    if 'ripe' in normalized or 'mature' in normalized:
        return 'ripe'
    if any(k in normalized for k in ('small', 's_', 'grade_s')):
        return 'small'
    if any(k in normalized for k in ('large', 'big', 'l_', 'grade_l')):
        return 'large'
    if any(k in normalized for k in ('medium', 'mid', 'm_', 'grade_m')):
        return 'medium'
    if any(k in normalized for k in ('orange', 'citrus', 'fruit')):
        return 'orange'

    if task == 'quality':
        return 'normal'
    if task == 'ripeness':
        return 'ripe'
    if task == 'size':
        return 'orange'
    return 'unknown_disease'
