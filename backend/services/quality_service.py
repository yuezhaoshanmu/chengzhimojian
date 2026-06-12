# -*- coding: utf-8 -*-
"""品质服务 - 多维度评分与自动分级"""
from services.detection_service import _calculate_grade, _simulate_quality_scores


def evaluate_quality(image_path=None):
    """品质评估
    Args:
        image_path: 图片路径(可选)
    Returns:
        评估结果字典
    """
    # 如果有图片，可以结合图像分析
    # 这里使用模拟评分
    scores = _simulate_quality_scores()
    grade = _calculate_grade(scores)

    return {
        'grade': grade,
        'scores': scores,
        'description': _get_grade_description(grade)
    }


def _get_grade_description(grade):
    """获取等级描述"""
    descriptions = {
        '优等': '果形端正、色泽鲜艳、表皮光滑无瑕疵，品质上乘',
        '中等': '果形较端正、色泽较好、表皮有少量瑕疵，品质中等',
        '次果': '果形不规则、色泽暗淡、表皮有明显瑕疵，品质较差'
    }
    return descriptions.get(grade, '未知等级')


def get_quality_statistics(user_id=None):
    """获取品质统计
    Returns:
        各等级占比统计
    """
    from models import db
    from models.detection import QualityDetection

    query = db.session.query(
        QualityDetection.grade,
        db.func.count(QualityDetection.id)
    ).group_by(QualityDetection.grade)

    if user_id:
        query = query.filter_by(user_id=user_id)

    results = query.all()
    total = sum(count for _, count in results)

    stats = {}
    for grade, count in results:
        stats[grade] = {
            'count': count,
            'percentage': round(count / total * 100, 2) if total > 0 else 0
        }

    return {
        'total': total,
        'distribution': stats
    }
