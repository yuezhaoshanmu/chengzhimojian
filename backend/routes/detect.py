# -*- coding: utf-8 -*-
"""AI检测API - 图片检测、视频检测、检测记录、农户存档、管理员复检、品质统计、报告"""
import os
from datetime import datetime
from flask import Blueprint, request, g
from werkzeug.utils import secure_filename
from services.detect_service import detect_image, detect_image_batch, detect_video, recheck_record
from models import db
from models.detection import PestDetection, QualityDetection
from utils.response import success, error
import config

detect_bp = Blueprint('detect', __name__, url_prefix='/api/detect')


def _allowed_file(filename):
    """检查文件扩展名"""
    allowed = config.ALLOWED_EXTENSIONS | {'mp4', 'avi', 'mov', 'mkv'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


def _save_uploaded_file(file_obj):
    """保存上传文件"""
    if not file_obj:
        return None
    filename = secure_filename(file_obj.filename)
    if not filename:
        return None
    from datetime import datetime as _dt
    timestamp = _dt.now().strftime('%Y%m%d%H%M%S')
    name, ext = os.path.splitext(filename)
    filename = f"{name}_{timestamp}{ext}"
    filepath = os.path.join(config.UPLOAD_FOLDER, filename)
    file_obj.save(filepath)
    return f"uploads/{filename}"


@detect_bp.route('/image', methods=['POST'])
def detect_image_api():
    """图片AI检测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    if 'image' not in request.files:
        return error('请上传图片')

    file = request.files['image']
    if file.filename == '':
        return error('未选择文件')

    if not _allowed_file(file.filename):
        return error('不支持的文件格式')

    image_path = _save_uploaded_file(file)
    if not image_path:
        return error('文件保存失败')

    source = request.form.get('source', 'self_test')
    result = detect_image(image_path, user.id, source)
    return success(result)


@detect_bp.route('/image/batch', methods=['POST'])
def detect_image_batch_api():
    """批量图片检测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    files = request.files.getlist('images')
    if not files:
        return error('请上传图片')

    file_paths = []
    for f in files:
        if f.filename and _allowed_file(f.filename):
            path = _save_uploaded_file(f)
            if path:
                file_paths.append(path)

    if not file_paths:
        return error('没有有效的图片文件')

    source = request.form.get('source', 'self_test')
    results = detect_image_batch(file_paths, user.id, source)
    return success(results)


@detect_bp.route('/image/records', methods=['GET'])
def get_image_records():
    """获取图片检测记录（支持农户自测/管理员抽检筛选）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    from models.detect import DetectionRecord
    from services.history_record_utils import apply_valid_record_sql_filters, filter_valid_records
    source = request.args.get('source')  # self_test / admin
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = DetectionRecord.query.filter_by(type='image')

    if source:
        query = query.filter_by(source=source)

    # 普通用户只能看自己的记录
    if user.role != 'admin':
        query = query.filter_by(user_id=user.id)

    query = apply_valid_record_sql_filters(query, DetectionRecord)

    raw_records = query.order_by(db.desc('created_at')).offset((page - 1) * page_size * 4).limit(page_size * 4).all()
    records = filter_valid_records(raw_records, check_image_exists=True)[:page_size]

    return success({
        'total': len(records),
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })


@detect_bp.route('/image/farmer-archives', methods=['GET'])
def get_farmer_image_archives():
    """获取农户自测存档图片列表（管理员用）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)
    if user.role != 'admin':
        return error('权限不足', 403)

    from models.detect import DetectionRecord
    from services.history_record_utils import apply_valid_record_sql_filters, filter_valid_records
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))
    user_id = request.args.get('user_id', type=int)

    query = DetectionRecord.query.filter_by(type='image', source='self_test')

    if user_id:
        query = query.filter_by(user_id=user_id)

    query = apply_valid_record_sql_filters(query, DetectionRecord)

    raw_records = query.order_by(db.desc('created_at')).offset((page - 1) * page_size * 4).limit(page_size * 4).all()
    records = filter_valid_records(raw_records, check_image_exists=True)[:page_size]

    return success({
        'total': len(records),
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })


@detect_bp.route('/video', methods=['POST'])
def detect_video_api():
    """视频AI检测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    if 'video' not in request.files:
        return error('请上传视频')

    file = request.files['video']
    if file.filename == '':
        return error('未选择文件')

    if not _allowed_file(file.filename):
        return error('不支持的视频格式')

    video_path = _save_uploaded_file(file)
    if not video_path:
        return error('文件保存失败')

    source = request.form.get('source', 'self_test')
    result = detect_video(video_path, user.id, source)
    return success(result)


@detect_bp.route('/video/records', methods=['GET'])
def get_video_records():
    """获取视频检测记录"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    from models.detect import DetectionRecord
    source = request.args.get('source')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = DetectionRecord.query.filter_by(type='video')

    if source:
        query = query.filter_by(source=source)

    if user.role != 'admin':
        query = query.filter_by(user_id=user.id)

    # 过滤掉无效记录
    query = query.filter(
        DetectionRecord.file_path.isnot(None),
        DetectionRecord.file_path != '',
        DetectionRecord.disease_type.isnot(None),
        ~DetectionRecord.disease_type.like('%未检测到%'),
        ~DetectionRecord.disease_type.like('%请调整%')
    )

    total = query.count()
    records = query.order_by(db.desc('created_at')).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })


@detect_bp.route('/video/farmer-archives', methods=['GET'])
def get_farmer_video_archives():
    """获取农户自测存档视频列表"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)
    if user.role != 'admin':
        return error('权限不足', 403)

    from models.detect import DetectionRecord
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))
    user_id = request.args.get('user_id', type=int)

    query = DetectionRecord.query.filter_by(type='video', source='self_test')

    if user_id:
        query = query.filter_by(user_id=user_id)

    # 过滤掉无效记录
    query = query.filter(
        DetectionRecord.file_path.isnot(None),
        DetectionRecord.file_path != '',
        DetectionRecord.disease_type.isnot(None),
        ~DetectionRecord.disease_type.like('%未检测到%'),
        ~DetectionRecord.disease_type.like('%请调整%')
    )

    total = query.count()
    records = query.order_by(db.desc('created_at')).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })


@detect_bp.route('/recheck/<int:record_id>', methods=['POST'])
def recheck(record_id):
    """管理员二次复检"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)
    if user.role != 'admin':
        return error('权限不足', 403)

    data = request.get_json(silent=True) or {}
    recheck_result = data.get('recheck_result')
    if not recheck_result:
        return error('请填写复检结果')

    ok, msg = recheck_record(record_id, recheck_result, user.id)
    if ok:
        return success(None, msg)
    return error(msg)


@detect_bp.route('/quality-stats', methods=['GET'])
def quality_stats():
    """果型大小统计（大果/中果/小果占比）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    # 按果型大小统计
    size_stats = db.session.query(
        QualityDetection.fruit_size,
        db.func.count(QualityDetection.id)
    ).filter(
        QualityDetection.fruit_size.isnot(None)
    ).group_by(QualityDetection.fruit_size).all()

    total = sum(c for _, c in size_stats)
    size_distribution = []
    for fruit_size, count in size_stats:
        size_distribution.append({
            'fruit_size': fruit_size,
            'count': count,
            'percentage': round(count / total * 100, 2) if total > 0 else 0
        })

    # 按等级统计
    grade_stats = db.session.query(
        QualityDetection.grade,
        db.func.count(QualityDetection.id)
    ).group_by(QualityDetection.grade).all()

    grade_distribution = []
    for grade, count in grade_stats:
        grade_distribution.append({
            'grade': grade,
            'count': count
        })

    # 按果型+等级交叉统计
    cross_stats = db.session.query(
        QualityDetection.fruit_size,
        QualityDetection.grade,
        db.func.count(QualityDetection.id)
    ).filter(
        QualityDetection.fruit_size.isnot(None)
    ).group_by(QualityDetection.fruit_size, QualityDetection.grade).all()

    cross_distribution = []
    for fruit_size, grade, count in cross_stats:
        cross_distribution.append({
            'fruit_size': fruit_size,
            'grade': grade,
            'count': count
        })

    return success({
        'size_distribution': size_distribution,
        'grade_distribution': grade_distribution,
        'cross_distribution': cross_distribution,
        'total': total
    })


@detect_bp.route('/sweetness-stats', methods=['GET'])
def sweetness_stats():
    """甜度预测统计"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    # 整体甜度统计
    sweetness_result = db.session.query(
        db.func.avg(QualityDetection.sweetness),
        db.func.min(QualityDetection.sweetness),
        db.func.max(QualityDetection.sweetness),
        db.func.count(QualityDetection.id)
    ).filter(QualityDetection.sweetness > 0).first()

    avg_sweetness, min_sweetness, max_sweetness, total = sweetness_result

    # 按等级统计甜度
    grade_sweetness = db.session.query(
        QualityDetection.grade,
        db.func.avg(QualityDetection.sweetness),
        db.func.min(QualityDetection.sweetness),
        db.func.max(QualityDetection.sweetness),
        db.func.count(QualityDetection.id)
    ).filter(
        QualityDetection.sweetness > 0
    ).group_by(QualityDetection.grade).all()

    grade_stats = []
    for grade, avg_s, min_s, max_s, cnt in grade_sweetness:
        grade_stats.append({
            'grade': grade,
            'avg_sweetness': round(float(avg_s), 1) if avg_s else 0,
            'min_sweetness': round(float(min_s), 1) if min_s else 0,
            'max_sweetness': round(float(max_s), 1) if max_s else 0,
            'count': cnt
        })

    # 按果型统计甜度
    size_sweetness = db.session.query(
        QualityDetection.fruit_size,
        db.func.avg(QualityDetection.sweetness),
        db.func.min(QualityDetection.sweetness),
        db.func.max(QualityDetection.sweetness),
        db.func.count(QualityDetection.id)
    ).filter(
        QualityDetection.sweetness > 0,
        QualityDetection.fruit_size.isnot(None)
    ).group_by(QualityDetection.fruit_size).all()

    size_stats = []
    for fruit_size, avg_s, min_s, max_s, cnt in size_sweetness:
        size_stats.append({
            'fruit_size': fruit_size,
            'avg_sweetness': round(float(avg_s), 1) if avg_s else 0,
            'min_sweetness': round(float(min_s), 1) if min_s else 0,
            'max_sweetness': round(float(max_s), 1) if max_s else 0,
            'count': cnt
        })

    # 甜度分布区间
    ranges = [(0, 9), (9, 10), (10, 11), (11, 12), (12, 13), (13, 14), (14, 20)]
    range_distribution = []
    for low, high in ranges:
        cnt = QualityDetection.query.filter(
            QualityDetection.sweetness >= low,
            QualityDetection.sweetness < high,
            QualityDetection.sweetness > 0
        ).count()
        range_distribution.append({
            'range': f'{low}-{high}',
            'count': cnt
        })

    return success({
        'overall': {
            'avg_sweetness': round(float(avg_sweetness), 1) if avg_sweetness else 0,
            'min_sweetness': round(float(min_sweetness), 1) if min_sweetness else 0,
            'max_sweetness': round(float(max_sweetness), 1) if max_sweetness else 0,
            'total': total
        },
        'grade_stats': grade_stats,
        'size_stats': size_stats,
        'range_distribution': range_distribution
    })


@detect_bp.route('/report/<int:record_id>', methods=['GET'])
def get_report(record_id):
    """获取检测报告详情（病害+果型+甜度综合报告）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    from models.detect import DetectionRecord
    record = DetectionRecord.query.get(record_id)
    if not record:
        return error('检测记录不存在')

    report = record.to_dict()

    # 尝试关联病虫害检测数据
    pest_detection = PestDetection.query.filter_by(user_id=record.user_id)\
        .order_by(PestDetection.created_at.desc()).first()
    if pest_detection:
        report['pest_info'] = pest_detection.to_dict()

    # 尝试关联品质检测数据
    quality_detection = QualityDetection.query.filter_by(user_id=record.user_id)\
        .order_by(QualityDetection.created_at.desc()).first()
    if quality_detection:
        report['quality_info'] = quality_detection.to_dict()

    return success(report)


@detect_bp.route('/generate-report', methods=['POST'])
def generate_report():
    """生成综合检测报告"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    data = request.get_json(silent=True) or {}
    orchard_id = data.get('orchard_id')
    start_date = data.get('start_date')
    end_date = data.get('end_date')

    if not orchard_id:
        return error('请指定果园ID')

    from models.orchard import Orchard
    orchard = Orchard.query.get(orchard_id)
    if not orchard:
        return error('果园不存在')

    # 病虫害检测统计
    pest_query = PestDetection.query.filter_by(orchard_id=orchard_id)
    if start_date:
        pest_query = pest_query.filter(PestDetection.created_at >= start_date)
    if end_date:
        pest_query = pest_query.filter(PestDetection.created_at <= end_date + ' 23:59:59')

    pest_total = pest_query.count()
    pest_diseased = pest_query.filter(PestDetection.pest_type != '健康').count()
    pest_healthy = pest_total - pest_diseased

    # 病害类型分布
    pest_type_stats = db.session.query(
        PestDetection.pest_type,
        db.func.count(PestDetection.id)
    ).filter(
        PestDetection.orchard_id == orchard_id,
        PestDetection.pest_type != '健康'
    )
    if start_date:
        pest_type_stats = pest_type_stats.filter(PestDetection.created_at >= start_date)
    if end_date:
        pest_type_stats = pest_type_stats.filter(PestDetection.created_at <= end_date + ' 23:59:59')
    pest_type_stats = pest_type_stats.group_by(PestDetection.pest_type).all()

    # 品质检测统计
    quality_query = QualityDetection.query.filter_by(orchard_id=orchard_id)
    if start_date:
        quality_query = quality_query.filter(QualityDetection.created_at >= start_date)
    if end_date:
        quality_query = quality_query.filter(QualityDetection.created_at <= end_date + ' 23:59:59')

    quality_total = quality_query.count()

    # 等级分布
    grade_stats = db.session.query(
        QualityDetection.grade,
        db.func.count(QualityDetection.id)
    ).filter(QualityDetection.orchard_id == orchard_id)
    if start_date:
        grade_stats = grade_stats.filter(QualityDetection.created_at >= start_date)
    if end_date:
        grade_stats = grade_stats.filter(QualityDetection.created_at <= end_date + ' 23:59:59')
    grade_stats = grade_stats.group_by(QualityDetection.grade).all()

    # 果型大小分布
    size_stats = db.session.query(
        QualityDetection.fruit_size,
        db.func.count(QualityDetection.id)
    ).filter(
        QualityDetection.orchard_id == orchard_id,
        QualityDetection.fruit_size.isnot(None)
    )
    if start_date:
        size_stats = size_stats.filter(QualityDetection.created_at >= start_date)
    if end_date:
        size_stats = size_stats.filter(QualityDetection.created_at <= end_date + ' 23:59:59')
    size_stats = size_stats.group_by(QualityDetection.fruit_size).all()

    # 甜度统计
    sweetness_result = db.session.query(
        db.func.avg(QualityDetection.sweetness),
        db.func.min(QualityDetection.sweetness),
        db.func.max(QualityDetection.sweetness)
    ).filter(
        QualityDetection.orchard_id == orchard_id,
        QualityDetection.sweetness > 0
    )
    if start_date:
        sweetness_result = sweetness_result.filter(QualityDetection.created_at >= start_date)
    if end_date:
        sweetness_result = sweetness_result.filter(QualityDetection.created_at <= end_date + ' 23:59:59')
    sweetness_result = sweetness_result.first()

    avg_sweet, min_sweet, max_sweet = sweetness_result

    report = {
        'orchard': orchard.to_dict(),
        'period': {'start_date': start_date, 'end_date': end_date},
        'pest_summary': {
            'total': pest_total,
            'diseased': pest_diseased,
            'healthy': pest_healthy,
            'disease_rate': round(pest_diseased / pest_total * 100, 2) if pest_total > 0 else 0,
            'type_distribution': [{'pest_type': t, 'count': c} for t, c in pest_type_stats]
        },
        'quality_summary': {
            'total': quality_total,
            'grade_distribution': [{'grade': g, 'count': c} for g, c in grade_stats],
            'size_distribution': [{'fruit_size': s, 'count': c} for s, c in size_stats],
            'sweetness': {
                'avg': round(float(avg_sweet), 1) if avg_sweet else 0,
                'min': round(float(min_sweet), 1) if min_sweet else 0,
                'max': round(float(max_sweet), 1) if max_sweet else 0,
            }
        },
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    return success(report)
