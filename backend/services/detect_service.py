# -*- coding: utf-8 -*-
"""AI检测业务逻辑 - 图片检测、视频检测、批量检测"""
import os
import json
import random
from datetime import datetime
from flask import current_app
from models import db
from models.detect import DetectionRecord


# 赣南脐橙常见病害类型
DISEASE_TYPES = [
    '溃疡病', '炭疽病', '日灼病', '黄龙病', '疮痂病',
    '黑斑病', '缺素症', '树脂病', '脚腐病', '煤烟病'
]

# 病害严重程度映射
SEVERITY_MAP = {
    '黄龙病': 'critical',
    '溃疡病': 'high',
    '炭疽病': 'high',
    '黑斑病': 'medium',
    '疮痂病': 'medium',
    '日灼病': 'low',
    '缺素症': 'low',
    '树脂病': 'medium',
    '脚腐病': 'medium',
    '煤烟病': 'low',
}


def detect_image(file_path, user_id, source='self_test'):
    """图片AI检测（模拟YOLOv8）
    Args:
        file_path: 图片路径
        user_id: 用户ID
        source: 来源 self_test/admin
    Returns:
        检测结果字典
    """
    try:
        from ultralytics import YOLO
        model_path = os.path.join(current_app.root_path, 'models', 'pest_best.pt')
        if os.path.exists(model_path):
            model = YOLO(model_path)
            results = model(file_path)
            detections = []
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    disease_name = model.names.get(cls_id, f'未知类型{cls_id}')
                    detections.append({
                        'disease_type': disease_name,
                        'confidence': conf,
                    })
            if detections:
                best = max(detections, key=lambda x: x['confidence'])
                disease_type = best['disease_type']
                confidence = best['confidence']
            else:
                disease_type = '健康'
                confidence = 0.95
        else:
            disease_type, confidence = _simulate_detection()
    except Exception as e:
        current_app.logger.warning(f'YOLO检测失败，使用模拟数据: {str(e)}')
        disease_type, confidence = _simulate_detection()

    # 生成标注图路径（模拟）
    result_path = file_path.replace('uploads/', 'uploads/result_') if file_path else None

    record = DetectionRecord(
        user_id=user_id,
        type='image',
        file_path=file_path,
        result_path=result_path,
        disease_type=disease_type,
        confidence=confidence,
        status='detected',
        source=source,
    )
    db.session.add(record)
    db.session.commit()

    result = record.to_dict()
    result['severity'] = SEVERITY_MAP.get(disease_type, 'low')
    return result


def detect_image_batch(file_paths, user_id, source='self_test'):
    """批量图片检测
    Args:
        file_paths: 图片路径列表
        user_id: 用户ID
        source: 来源
    Returns:
        批量检测结果列表
    """
    results = []
    for fp in file_paths:
        result = detect_image(fp, user_id, source)
        results.append(result)
    return results


def detect_video(file_path, user_id, source='self_test'):
    """视频AI检测（模拟帧解析）
    Args:
        file_path: 视频路径
        user_id: 用户ID
        source: 来源
    Returns:
        视频检测结果字典（含帧统计）
    """
    # 模拟帧解析：随机生成多帧检测结果
    frame_count = random.randint(30, 120)
    disease_stats = {}
    total_confidence = 0
    detected_frames = 0

    for _ in range(frame_count):
        is_healthy = random.random() < 0.4
        if is_healthy:
            disease = '健康'
            conf = round(random.uniform(0.85, 0.98), 4)
        else:
            disease = random.choice(DISEASE_TYPES)
            conf = round(random.uniform(0.60, 0.95), 4)
            detected_frames += 1

        disease_stats[disease] = disease_stats.get(disease, 0) + 1
        total_confidence += conf

    avg_confidence = round(total_confidence / frame_count, 4) if frame_count > 0 else 0

    # 取出现最多的病害类型（排除健康）
    disease_only = {k: v for k, v in disease_stats.items() if k != '健康'}
    if disease_only:
        main_disease = max(disease_only, key=disease_only.get)
    else:
        main_disease = '健康'

    result_path = file_path.replace('uploads/', 'uploads/result_') if file_path else None

    record = DetectionRecord(
        user_id=user_id,
        type='video',
        file_path=file_path,
        result_path=result_path,
        disease_type=main_disease,
        confidence=avg_confidence,
        status='detected',
        source=source,
    )
    db.session.add(record)
    db.session.commit()

    result = record.to_dict()
    result['frame_count'] = frame_count
    result['detected_frames'] = detected_frames
    result['disease_stats'] = disease_stats
    result['severity'] = SEVERITY_MAP.get(main_disease, 'low')
    return result


def recheck_record(record_id, recheck_result, recheck_by):
    """管理员二次复检
    Args:
        record_id: 检测记录ID
        recheck_result: 复检结果
        recheck_by: 复检人ID
    Returns:
        (bool, str)
    """
    record = DetectionRecord.query.get(record_id)
    if not record:
        return False, '记录不存在'
    record.status = 'rechecked'
    record.recheck_result = recheck_result
    record.recheck_by = recheck_by
    record.recheck_at = datetime.now()
    db.session.commit()
    return True, '复检完成'


def _simulate_detection():
    """模拟检测结果"""
    is_healthy = random.random() < 0.3
    if is_healthy:
        return '健康', round(random.uniform(0.85, 0.98), 4)
    else:
        disease = random.choice(DISEASE_TYPES)
        confidence = round(random.uniform(0.65, 0.95), 4)
        return disease, confidence


# ===== 新版图片检测入口：继续兼容 /api/detect/image 及批量接口 =====
def detect_image(file_path, user_id, source='self_test'):
    """图片 AI 检测：使用统一多模型服务，保存到 detection_records。"""
    from services.detection_service import _save_unified_record
    from services.vision_service import VisionService

    analysis = VisionService().analyze_image(file_path, mode='all')
    record = _save_unified_record(analysis, user_id, source=source)
    if record:
        result = record.to_dict()
    else:
        summary = analysis.get('summary') or {}
        result = {
            'id': None,
            'file_path': file_path,
            'result_path': (analysis.get('annotated_image_path') or '').lstrip('/'),
            'disease_type': summary.get('pest_type_zh') or summary.get('pest_type'),
            'confidence': summary.get('confidence') or 0,
            'status': 'detected',
            'source': source,
        }

    result.update({
        'success': True,
        'severity': (analysis.get('summary') or {}).get('risk_level', 'low'),
        'summary': analysis.get('summary'),
        'detections': analysis.get('detections') or [],
        'model_loaded': analysis.get('model_loaded'),
        'annotated_image_url': analysis.get('annotated_image_url'),
        'raw_result': analysis,
    })
    return result
