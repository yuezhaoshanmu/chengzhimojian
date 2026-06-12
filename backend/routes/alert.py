# -*- coding: utf-8 -*-
"""告警API - 告警列表、统计、处理、热力图、实时监测"""
from datetime import datetime, timedelta
from flask import Blueprint, request, g
from models import db
from models.detect import AlertRecord, MonitorDevice
from models.detection import PestDetection
from models.orchard import Orchard
from utils.response import success, error

alert_bp = Blueprint('alert', __name__, url_prefix='/api/alert')


@alert_bp.route('/list', methods=['GET'])
def get_alert_list():
    """获取告警列表（支持类型/时间筛选）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    alert_type = request.args.get('alert_type')  # disease/device/weather
    severity = request.args.get('severity')  # low/medium/high/critical
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    handled = request.args.get('handled')  # true/false
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = AlertRecord.query

    if alert_type:
        query = query.filter_by(alert_type=alert_type)
    if severity:
        query = query.filter_by(severity=severity)
    if handled is not None and handled != '':
        query = query.filter_by(handled=handled.lower() == 'true')
    if start_date:
        query = query.filter(AlertRecord.created_at >= start_date)
    if end_date:
        query = query.filter(AlertRecord.created_at <= end_date + ' 23:59:59')

    total = query.count()
    records = query.order_by(db.desc('created_at')).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })


@alert_bp.route('/stats', methods=['GET'])
def get_alert_stats():
    """获取告警统计（今日/本周/本月）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())
    month_start = today_start.replace(day=1)

    today_count = AlertRecord.query.filter(AlertRecord.created_at >= today_start).count()
    week_count = AlertRecord.query.filter(AlertRecord.created_at >= week_start).count()
    month_count = AlertRecord.query.filter(AlertRecord.created_at >= month_start).count()

    today_handled = AlertRecord.query.filter(AlertRecord.created_at >= today_start, AlertRecord.handled == True).count()
    week_handled = AlertRecord.query.filter(AlertRecord.created_at >= week_start, AlertRecord.handled == True).count()
    month_handled = AlertRecord.query.filter(AlertRecord.created_at >= month_start, AlertRecord.handled == True).count()

    # 按类型统计
    type_stats = {}
    for t in ['disease', 'device', 'weather']:
        type_stats[t] = AlertRecord.query.filter_by(alert_type=t).count()

    # 按严重程度统计
    severity_stats = {}
    for s in ['low', 'medium', 'high', 'critical']:
        severity_stats[s] = AlertRecord.query.filter_by(severity=s).count()

    return success({
        'today': {'total': today_count, 'handled': today_handled, 'unhandled': today_count - today_handled},
        'week': {'total': week_count, 'handled': week_handled, 'unhandled': week_count - week_handled},
        'month': {'total': month_count, 'handled': month_handled, 'unhandled': month_count - month_handled},
        'by_type': type_stats,
        'by_severity': severity_stats,
    })


@alert_bp.route('/<int:alert_id>/handle', methods=['POST'])
def handle_alert(alert_id):
    """处理告警"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)
    if user.role != 'admin':
        return error('权限不足', 403)

    alert = AlertRecord.query.get(alert_id)
    if not alert:
        return error('告警不存在')

    data = request.get_json(silent=True) or {}
    handle_remark = data.get('handle_remark', '')

    alert.handled = True
    alert.handled_by = user.id
    alert.handled_at = datetime.now()
    alert.handle_remark = handle_remark
    db.session.commit()

    return success(alert.to_dict(), '处理成功')


@alert_bp.route('/heatmap', methods=['GET'])
def get_heatmap():
    """获取病害热力图数据（基于数据库真实数据）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    # 赣南地区各县区坐标
    region_coords = {
        '信丰县': {'lng': 114.93, 'lat': 25.39},
        '安远县': {'lng': 115.39, 'lat': 25.14},
        '寻乌县': {'lng': 115.65, 'lat': 24.96},
        '瑞金市': {'lng': 116.03, 'lat': 25.89},
        '会昌县': {'lng': 115.79, 'lat': 25.60},
        '于都县': {'lng': 115.41, 'lat': 25.95},
        '宁都县': {'lng': 116.01, 'lat': 26.47},
        '兴国县': {'lng': 115.36, 'lat': 26.34},
        '赣县区': {'lng': 115.01, 'lat': 25.86},
        '南康区': {'lng': 114.77, 'lat': 25.66},
        '大余县': {'lng': 114.36, 'lat': 25.40},
        '上犹县': {'lng': 114.54, 'lat': 25.79},
        '崇义县': {'lng': 114.31, 'lat': 25.68},
        '龙南市': {'lng': 114.79, 'lat': 24.91},
        '定南县': {'lng': 115.03, 'lat': 24.78},
        '全南县': {'lng': 114.56, 'lat': 24.74},
        '石城县': {'lng': 116.35, 'lat': 26.32},
    }

    # 从数据库统计各果园的病害数量
    import re
    orchards = Orchard.query.all()
    region_counts = {}

    for orchard in orchards:
        address = orchard.address or ''
        match = re.search(r'([\u4e00-\u9fa]{2,4}(?:县|市|区))', address)
        region_name = match.group(1) if match else '赣州市'

        pest_count = PestDetection.query.filter(
            PestDetection.orchard_id == orchard.id,
            PestDetection.pest_type != '健康'
        ).count()

        if region_name not in region_counts:
            region_counts[region_name] = 0
        region_counts[region_name] += pest_count

    # 构建热力图数据
    regions = []
    for region_name, count in region_counts.items():
        coords = region_coords.get(region_name, {'lng': 114.93, 'lat': 25.85})
        regions.append({
            'name': region_name,
            'lng': coords['lng'],
            'lat': coords['lat'],
            'count': count
        })

    # 补充没有数据但属于赣南的县区
    for region_name, coords in region_coords.items():
        if region_name not in region_counts:
            regions.append({
                'name': region_name,
                'lng': coords['lng'],
                'lat': coords['lat'],
                'count': 0
            })

    return success(regions)


@alert_bp.route('/realtime', methods=['GET'])
def get_realtime():
    """获取实时监测数据（基于数据库真实数据）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # 设备在线统计
    total_devices = MonitorDevice.query.count()
    online_devices = MonitorDevice.query.filter_by(status='online').count()

    # 今日告警统计
    today_alerts = AlertRecord.query.filter(AlertRecord.created_at >= today_start).count()
    unhandled_alerts = AlertRecord.query.filter(AlertRecord.handled == False).count()

    # 最新5条告警
    latest_alerts_records = AlertRecord.query.order_by(AlertRecord.created_at.desc()).limit(5).all()

    # 判断监控状态
    monitoring_status = 'normal'
    if unhandled_alerts > 10:
        monitoring_status = 'critical'
    elif unhandled_alerts > 5:
        monitoring_status = 'warning'
    elif unhandled_alerts > 0:
        monitoring_status = 'attention'

    realtime_data = {
        'online_devices': online_devices,
        'total_devices': total_devices,
        'today_alerts': today_alerts,
        'unhandled_alerts': unhandled_alerts,
        'latest_alerts': [r.to_dict() for r in latest_alerts_records],
        'monitoring_status': monitoring_status,
    }

    return success(realtime_data)
