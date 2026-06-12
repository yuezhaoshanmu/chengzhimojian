# -*- coding: utf-8 -*-
"""监控API - 摄像头设备管理、抓拍、录像、监控流"""
from datetime import datetime
from flask import Blueprint, request, g
from models import db
from models.detect import MonitorDevice
from utils.response import success, error

monitor_bp = Blueprint('monitor', __name__, url_prefix='/api/monitor')


@monitor_bp.route('/devices', methods=['GET'])
def get_devices():
    """获取摄像头设备列表（支持按地区/农户筛选）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    region = request.args.get('region')
    owner_name = request.args.get('owner_name')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = MonitorDevice.query

    if region:
        query = query.filter(MonitorDevice.region.like(f'%{region}%'))
    if owner_name:
        query = query.filter(MonitorDevice.owner_name.like(f'%{owner_name}%'))

    # 普通农户只能看自己果园的设备
    if user.role == 'farmer':
        from models.orchard import Orchard
        orchard_ids = [o.id for o in Orchard.query.filter_by(user_id=user.id).all()]
        query = query.filter(MonitorDevice.orchard_id.in_(orchard_ids))

    total = query.count()
    devices = query.order_by(db.desc('created_at')).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'devices': [d.to_dict() for d in devices]
    })


@monitor_bp.route('/device/<int:device_id>/status', methods=['GET'])
def get_device_status(device_id):
    """获取设备在线状态"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    device = MonitorDevice.query.get(device_id)
    if not device:
        return error('设备不存在')

    return success({
        'id': device.id,
        'device_name': device.device_name,
        'status': device.status,
        'last_heartbeat': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    })


@monitor_bp.route('/capture', methods=['POST'])
def capture():
    """抓拍（保存抓拍记录）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    data = request.get_json(silent=True) or {}
    device_id = data.get('device_id')
    if not device_id:
        return error('请指定设备ID')

    device = MonitorDevice.query.get(device_id)
    if not device:
        return error('设备不存在')

    # 模拟抓拍
    capture_path = f"uploads/capture_{device_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.jpg"

    return success({
        'device_id': device_id,
        'device_name': device.device_name,
        'capture_path': capture_path,
        'capture_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    })


@monitor_bp.route('/recordings', methods=['GET'])
def get_recordings():
    """获取云端录像列表"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    device_id = request.args.get('device_id', type=int)
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    # 基于设备信息返回录像列表
    if device_id:
        device = MonitorDevice.query.get(device_id)
        if not device:
            return error('设备不存在')
        devices = [device]
    else:
        devices = MonitorDevice.query.limit(5).all()

    recordings = []
    now = datetime.now()
    for dev in devices:
        for j in range(min(page_size, 3)):
            rec_date = now.replace(hour=6 + j * 4, minute=0, second=0)
            recordings.append({
                'id': len(recordings) + 1,
                'device_id': dev.id,
                'device_name': dev.device_name,
                'file_path': f"recordings/rec_{dev.id}_{rec_date.strftime('%Y%m%d%H%M')}.mp4",
                'duration': 3600 + j * 600,
                'start_time': rec_date.strftime('%Y-%m-%d %H:%M:%S'),
                'end_time': rec_date.replace(hour=rec_date.hour + 1).strftime('%Y-%m-%d %H:%M:%S') if rec_date.hour < 23 else rec_date.strftime('%Y-%m-%d %H:%M:%S'),
                'size_mb': round(100 + j * 50, 1),
            })

    total_count = len(recordings)

    return success({
        'total': total_count,
        'page': page,
        'page_size': page_size,
        'recordings': recordings,
    })


@monitor_bp.route('/stream/<int:device_id>', methods=['GET'])
def get_stream(device_id):
    """获取监控流地址"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    device = MonitorDevice.query.get(device_id)
    if not device:
        return error('设备不存在')

    # 模拟流地址
    stream_url = device.device_url or f"rtsp://192.168.1.{100 + device_id}:554/live"

    return success({
        'device_id': device_id,
        'device_name': device.device_name,
        'stream_url': stream_url,
        'stream_type': 'rtsp',
        'status': device.status,
    })
