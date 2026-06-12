# -*- coding: utf-8 -*-
"""检测服务 - 病虫害检测(YOLOv8)与品质评分"""
import os
import json
import random
from datetime import datetime
from flask import current_app
from models import db
from models.detection import PestDetection, QualityDetection


# 赣南脐橙常见病虫害类型
PEST_TYPES = [
    '溃疡病', '炭疽病', '日灼病', '红蜘蛛', '缺素症',
    '黄龙病', '疮痂病', '黑斑病', '锈壁虱', '潜叶蛾',
    '蚜虫', '介壳虫', '柑橘木虱', '树脂病', '脚腐病'
]


def detect_pest(image_path, user_id, orchard_id):
    """病虫害检测
    Args:
        image_path: 图片路径
        user_id: 用户ID
        orchard_id: 果园ID
    Returns:
        检测结果字典
    """
    try:
        # 尝试使用YOLOv8模型
        from ultralytics import YOLO
        model_path = os.path.join(current_app.root_path, 'models', 'pest_best.pt')
        if os.path.exists(model_path):
            model = YOLO(model_path)
            results = model(image_path)
            # 解析YOLO结果
            detections = []
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    bbox = box.xyxy[0].tolist()
                    pest_name = model.names.get(cls_id, f'未知类型{cls_id}')
                    detections.append({
                        'pest_type': pest_name,
                        'confidence': conf,
                        'bbox': bbox
                    })

            if detections:
                # 取置信度最高的
                best = max(detections, key=lambda x: x['confidence'])
                detection = PestDetection(
                    user_id=user_id,
                    orchard_id=orchard_id,
                    image_path=image_path,
                    pest_type=best['pest_type'],
                    confidence=best['confidence'],
                    bbox=json.dumps(best['bbox']),
                    is_anomalous=best['confidence'] > 0.8
                )
            else:
                detection = PestDetection(
                    user_id=user_id,
                    orchard_id=orchard_id,
                    image_path=image_path,
                    pest_type='健康',
                    confidence=0.95,
                    bbox=json.dumps([]),
                    is_anomalous=False
                )
        else:
            # 模型文件不存在，使用模拟数据
            detection = _simulate_pest_detection(image_path, user_id, orchard_id)

    except Exception as e:
        # YOLO加载失败，使用模拟数据
        current_app.logger.warning(f'YOLO检测失败，使用模拟数据: {str(e)}')
        detection = _simulate_pest_detection(image_path, user_id, orchard_id)

    db.session.add(detection)
    db.session.commit()
    return detection.to_dict()


def _simulate_pest_detection(image_path, user_id, orchard_id):
    """模拟病虫害检测（模型不可用时使用）"""
    # 随机生成检测结果
    is_healthy = random.random() < 0.3  # 30%概率为健康
    if is_healthy:
        pest_type = '健康'
        confidence = round(random.uniform(0.85, 0.98), 4)
        bbox = []
    else:
        pest_type = random.choice(PEST_TYPES)
        confidence = round(random.uniform(0.65, 0.95), 4)
        # 模拟检测框
        x1 = round(random.uniform(0.05, 0.3), 4)
        y1 = round(random.uniform(0.05, 0.3), 4)
        x2 = round(random.uniform(0.5, 0.9), 4)
        y2 = round(random.uniform(0.5, 0.9), 4)
        bbox = [x1, y1, x2, y2]

    return PestDetection(
        user_id=user_id,
        orchard_id=orchard_id,
        image_path=image_path,
        pest_type=pest_type,
        confidence=confidence,
        bbox=json.dumps(bbox),
        is_anomalous=(not is_healthy and confidence > 0.8)
    )


def detect_quality(image_path, user_id, orchard_id):
    """品质检测
    Args:
        image_path: 图片路径
        user_id: 用户ID
        orchard_id: 果园ID
    Returns:
        品质检测结果字典
    """
    try:
        # 尝试使用YOLOv8进行品质检测
        from ultralytics import YOLO
        model_path = os.path.join(current_app.root_path, 'models', 'quality_best.pt')
        if os.path.exists(model_path):
            model = YOLO(model_path)
            results = model(image_path)
            # 解析品质检测结果
            # 这里简化处理，实际应根据模型输出解析
            scores = _extract_quality_scores_from_yolo(results)
        else:
            scores = _simulate_quality_scores()
    except Exception as e:
        current_app.logger.warning(f'品质检测失败，使用模拟数据: {str(e)}')
        scores = _simulate_quality_scores()

    # 计算综合评分和等级
    grade = _calculate_grade(scores)

    detection = QualityDetection(
        user_id=user_id,
        orchard_id=orchard_id,
        image_path=image_path,
        grade=grade,
        completeness=scores['completeness'],
        roundness=scores['roundness'],
        defect_ratio=scores['defect_ratio'],
        color_saturation=scores['color_saturation'],
        size_score=scores['size_score']
    )
    db.session.add(detection)
    db.session.commit()
    return detection.to_dict()


def _simulate_quality_scores():
    """模拟品质评分"""
    return {
        'completeness': round(random.uniform(0.7, 1.0), 4),      # 完整度
        'roundness': round(random.uniform(0.6, 1.0), 4),         # 圆整度
        'defect_ratio': round(random.uniform(0.0, 0.3), 4),      # 瑕疵占比
        'color_saturation': round(random.uniform(0.6, 1.0), 4),  # 色泽饱和度
        'size_score': round(random.uniform(0.5, 1.0), 4)         # 尺寸评分
    }


def _extract_quality_scores_from_yolo(results):
    """从YOLO结果中提取品质评分"""
    # 简化处理，实际应根据模型输出解析
    return _simulate_quality_scores()


def _calculate_grade(scores):
    """根据多维度评分计算等级
    评分规则:
    - 完整度权重: 0.25
    - 圆整度权重: 0.15
    - 瑕疵占比权重: 0.25 (越低越好)
    - 色泽饱和度权重: 0.20
    - 尺寸评分权重: 0.15
    """
    weighted_score = (
        scores['completeness'] * 0.25 +
        scores['roundness'] * 0.15 +
        (1 - scores['defect_ratio']) * 0.25 +
        scores['color_saturation'] * 0.20 +
        scores['size_score'] * 0.15
    )

    if weighted_score >= 0.8:
        return '优等'
    elif weighted_score >= 0.6:
        return '中等'
    else:
        return '次果'


def get_detection_records(query_type='pest', user_id=None, page=1, page_size=10):
    """获取检测记录列表"""
    if query_type == 'pest':
        query = PestDetection.query
    else:
        query = QualityDetection.query

    if user_id:
        query = query.filter_by(user_id=user_id)

    query = query.order_by(db.desc('created_at'))
    total = query.count()
    records = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    }


def get_detection_record(record_id, query_type='pest'):
    """获取检测记录详情"""
    if query_type == 'pest':
        record = PestDetection.query.get(record_id)
        if not record:
            # 自动尝试品质检测表
            record = QualityDetection.query.get(record_id)
    else:
        record = QualityDetection.query.get(record_id)
        if not record:
            # 自动尝试病虫害检测表
            record = PestDetection.query.get(record_id)

    return record.to_dict() if record else None


def flag_anomalous(record_id, is_anomalous):
    """标记异常（管理员操作）"""
    record = PestDetection.query.get(record_id)
    if not record:
        return False, '记录不存在'
    record.is_anomalous = is_anomalous
    db.session.commit()
    return True, '操作成功'


# ===== 新版多模型检测入口：覆盖上面的旧模拟实现，保持原函数名兼容路由和小程序 =====
def _json_dumps(data):
    return json.dumps(data, ensure_ascii=False)


def _to_relative_path(path):
    if not path:
        return ''
    path_str = str(path).replace('\\', '/')
    if 'outputs/' in path_str:
        return 'outputs/' + path_str.split('outputs/')[-1]
    if 'uploads/' in path_str:
        return 'uploads/' + path_str.split('uploads/')[-1]
    return path_str.lstrip('/')


def _save_unified_record(analysis, user_id, orchard_id=None, source='admin'):
    """保存新版统一检测记录；旧库未迁移时不影响主流程。"""
    try:
        from models.detect import DetectionRecord
        from services.history_record_utils import is_valid_analysis_result

        summary = analysis.get('summary') or {}
        diagnosis = analysis.get('diagnosis') or {}
        detections = analysis.get('detections') or []
        if not analysis.get('object_type') and detections:
            if any((d.get('type') == 'leaf' or d.get('task') == 'pest') for d in detections if isinstance(d, dict)):
                analysis['object_type'] = 'leaf'
            else:
                analysis['object_type'] = 'orange'

        if not diagnosis and detections:
            diagnosis = {
                'disease_type': summary.get('pest_type_zh') or summary.get('pest_type') or summary.get('main_result') or '健康',
                'disease_count': summary.get('detection_count') if summary.get('detection_count') is not None else len(detections),
                'quality_grade': summary.get('quality_grade_zh') or summary.get('quality_grade') or '不适用',
                'maturity': summary.get('ripeness_zh') or summary.get('ripeness') or '不适用',
                'size_grade': summary.get('size_grade_zh') or summary.get('size_grade') or '不适用',
                'risk_level': summary.get('risk_level') or 'low',
                'confidence': summary.get('confidence') or 0,
                'suggestion': (analysis.get('advice') or [''])[0] if isinstance(analysis.get('advice'), list) else '',
            }
            analysis['diagnosis'] = diagnosis

        if diagnosis:
            summary.setdefault('pest_type_zh', diagnosis.get('disease_type'))
            summary.setdefault('pest_type', diagnosis.get('disease_type'))
            summary.setdefault('quality_grade', diagnosis.get('quality_grade'))
            summary.setdefault('ripeness', diagnosis.get('maturity'))
            summary.setdefault('size_grade', diagnosis.get('size_grade'))
            summary.setdefault('confidence', diagnosis.get('confidence'))
            summary.setdefault('detection_count', diagnosis.get('disease_count'))
            summary.setdefault('risk_level', diagnosis.get('risk_level'))

        file_path = _to_relative_path(analysis.get('image_url') or analysis.get('file_path') or '')
        result_path = _to_relative_path(analysis.get('annotated_image_url') or analysis.get('annotated_image_path') or analysis.get('result_path') or '')

        normalized_analysis = dict(analysis)
        normalized_analysis['summary'] = summary
        normalized_analysis.setdefault('success', True)
        normalized_analysis.setdefault('status', 'detected')
        normalized_analysis.setdefault('has_target', bool(normalized_analysis.get('detections')))
        normalized_analysis.setdefault('should_save', True)
        normalized_analysis.setdefault('image_url', file_path)
        normalized_analysis.setdefault('annotated_image_url', result_path)

        if not is_valid_analysis_result(normalized_analysis, check_image_exists=False):
            return None
        
        record = DetectionRecord(
            user_id=user_id,
            type='image',
            file_path=file_path,
            result_path=result_path,
            orchard_id=orchard_id,
            mode=analysis.get('mode') or 'all',
            disease_type=diagnosis.get('disease_type') or summary.get('pest_type_zh') or summary.get('pest_type'),
            pest_type=summary.get('pest_type'),
            quality_grade=summary.get('quality_grade'),
            quality_score=summary.get('quality_score') or 0,
            ripeness=summary.get('ripeness'),
            size_grade=summary.get('size_grade'),
            confidence=summary.get('confidence') or 0,
            bbox_json=_json_dumps(normalized_analysis.get('detections') or []),
            raw_result_json=_json_dumps(normalized_analysis),
            is_anomalous=summary.get('risk_level') in ('medium', 'high'),
            status='detected',
            source=source,
        )
        db.session.add(record)
        db.session.commit()
        return record
    except Exception as exc:
        db.session.rollback()
        current_app.logger.warning(f'统一检测记录保存失败，已保留旧记录链路: {exc}')
        return None


def _first_bbox(analysis, task='pest'):
    for item in analysis.get('detections') or []:
        if item.get('task') == task and item.get('bbox'):
            return item.get('bbox')
    return []


def detect_pest(image_path, user_id, orchard_id):
    """病虫害检测：优先真实模型，缺模型时返回明确兜底结果。"""
    from services.label_map import zh
    from services.vision_service import VisionService

    analysis = VisionService().analyze_image(image_path, mode='pest', orchard_id=orchard_id)
    summary = analysis.get('summary') or {}
    pest_type = summary.get('pest_type') or 'healthy'
    confidence = summary.get('confidence') or 0

    detection = PestDetection(
        user_id=user_id,
        orchard_id=orchard_id,
        image_path=image_path,
        pest_type=zh(pest_type),
        confidence=confidence,
        bbox=_json_dumps(_first_bbox(analysis, 'pest')),
        is_anomalous=summary.get('risk_level') in ('medium', 'high')
    )
    db.session.add(detection)
    db.session.commit()
    unified = _save_unified_record(analysis, user_id, orchard_id, source='admin')

    result = detection.to_dict()
    result.update({
        'success': True,
        'mode': 'pest',
        'record_id': unified.id if unified else None,
        'image_url': analysis.get('image_url'),
        'annotated_image_url': analysis.get('annotated_image_url'),
        'model_loaded': analysis.get('model_loaded'),
        'summary': summary,
        'detections': analysis.get('detections') or [],
        'advice': analysis.get('advice') or [],
    })
    return result


def detect_quality(image_path, user_id, orchard_id):
    """品质检测：优先 YOLO 分类模型，缺模型时使用图像特征估计。"""
    from services.label_map import zh
    from services.vision_service import VisionService

    analysis = VisionService().analyze_image(image_path, mode='all', orchard_id=orchard_id)
    summary = analysis.get('summary') or {}
    quality = analysis.get('quality') or {}
    size = analysis.get('size') or {}
    features = quality.get('features') or {}
    score = quality.get('quality_score') or summary.get('quality_score') or 70
    grade = quality.get('quality_grade') or summary.get('quality_grade') or 'normal'

    detection = QualityDetection(
        user_id=user_id,
        orchard_id=orchard_id,
        image_path=image_path,
        grade=zh(grade),
        completeness=round(score / 100, 4),
        roundness=round(max(0.4, min(1.0, features.get('brightness') or 0.7)), 4),
        defect_ratio=0.25 if grade in ('defective', 'rotten') else 0.05,
        color_saturation=round(max(0.1, min(1.0, features.get('saturation') or 0.75)), 4),
        size_score=round(size.get('size_confidence') or 0.5, 4),
        fruit_size=zh(size.get('size_grade')) if size else None,
    )
    db.session.add(detection)
    db.session.commit()
    unified = _save_unified_record(analysis, user_id, orchard_id, source='admin')

    result = detection.to_dict()
    result.update({
        'success': True,
        'mode': 'quality',
        'record_id': unified.id if unified else None,
        'image_url': analysis.get('image_url'),
        'annotated_image_url': analysis.get('annotated_image_url'),
        'model_loaded': analysis.get('model_loaded'),
        'summary': summary,
        'detections': analysis.get('detections') or [],
        'size': size,
        'quality': quality,
        'ripeness_result': analysis.get('ripeness_result'),
        'advice': analysis.get('advice') or [],
    })
    return result


def get_detection_records(query_type='pest', user_id=None, page=1, page_size=10):
    """获取检测记录列表；type=all 返回新版统一检测记录。"""
    if query_type in ('all', 'analyze', 'vision'):
        from models.detect import DetectionRecord
        from services.history_record_utils import apply_valid_record_sql_filters, filter_valid_records

        query = DetectionRecord.query.filter_by(type='image')
        if user_id:
            query = query.filter_by(user_id=user_id)
            
        query = apply_valid_record_sql_filters(query, DetectionRecord)
        
        query = query.order_by(db.desc(DetectionRecord.created_at))
        valid_records = []
        offset = 0
        fetch_size = max(page_size * 4, 40)
        target_count = page * page_size
        total_scan_count = query.count()
        while len(valid_records) < target_count:
            batch = query.offset(offset).limit(fetch_size).all()
            if not batch:
                break
            valid_records.extend(filter_valid_records(batch, check_image_exists=True))
            offset += fetch_size
        records = valid_records[(page - 1) * page_size: page * page_size]
        return {
            'total': len(valid_records) if len(valid_records) < total_scan_count else total_scan_count,
            'page': page,
            'page_size': page_size,
            'records': [r.to_dict() for r in records]
        }

    query = PestDetection.query if query_type == 'pest' else QualityDetection.query
    if user_id:
        query = query.filter_by(user_id=user_id)

    query = query.order_by(db.desc('created_at'))
    total = query.count()
    records = query.offset((page - 1) * page_size).limit(page_size).all()
    return {
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    }


def get_detection_record(record_id, query_type='pest'):
    """获取检测记录详情；type=all 返回新版统一检测记录。"""
    if query_type in ('all', 'analyze', 'vision'):
        from models.detect import DetectionRecord

        record = DetectionRecord.query.get(record_id)
        return record.to_dict() if record else None

    if query_type == 'pest':
        record = PestDetection.query.get(record_id) or QualityDetection.query.get(record_id)
    else:
        record = QualityDetection.query.get(record_id) or PestDetection.query.get(record_id)
    return record.to_dict() if record else None


def flag_anomalous(record_id, is_anomalous):
    """标记异常，兼容旧 pest 表和新版统一记录表。"""
    record = PestDetection.query.get(record_id)
    if record:
        record.is_anomalous = is_anomalous
        db.session.commit()
        return True, '操作成功'

    try:
        from models.detect import DetectionRecord

        unified = DetectionRecord.query.get(record_id)
        if unified:
            unified.is_anomalous = is_anomalous
            db.session.commit()
            return True, '操作成功'
    except Exception:
        db.session.rollback()

    return False, '记录不存在'
