# -*- coding: utf-8 -*-
"""果园路由 - 创建、列表、详情、更新"""
from flask import Blueprint, request, g
from models import db
from models.orchard import Orchard
from models.maintenance import Device
from models.detection import PestDetection, QualityDetection
from services.auth_service import create_operation_log
from utils.response import success, error

orchard_bp = Blueprint('orchard', __name__, url_prefix='/api/orchards')


@orchard_bp.route('', methods=['POST'])
def create_orchard():
    """创建果园"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    data = request.get_json(silent=True) or {}
    if not data.get('name'):
        return error('果园名称不能为空')

    orchard = Orchard(
        user_id=user.id,
        name=data['name'],
        area=data.get('area', 0),
        tree_count=data.get('tree_count', 0),
        location=data.get('location', ''),
        address=data.get('address', '')
    )
    db.session.add(orchard)
    db.session.commit()
    create_operation_log(user.id, '创建果园', f'创建果园: {orchard.name}', request.remote_addr)
    return success(orchard.to_dict(), '创建成功')


@orchard_bp.route('', methods=['GET'])
def get_orchards():
    """果园列表"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    # 管理员可查看所有，普通用户只能看自己的
    query = Orchard.query
    if user.role != 'admin':
        query = query.filter_by(user_id=user.id)

    orchards = query.order_by(Orchard.created_at.desc()).all()
    result = []
    for o in orchards:
        item = o.to_dict()
        # 设备在线率
        devices = Device.query.filter_by(orchard_id=o.id).all()
        if devices:
            online_count = sum(1 for d in devices if d.status == 'online')
            item['device_online_rate'] = round(online_count / len(devices) * 100)
            item['device_total'] = len(devices)
            item['device_offline'] = len(devices) - online_count
        else:
            item['device_online_rate'] = 0
            item['device_total'] = 0
            item['device_offline'] = 0
        # 最近检测时间
        last_pest = PestDetection.query.filter_by(orchard_id=o.id).order_by(PestDetection.created_at.desc()).first()
        last_quality = QualityDetection.query.filter_by(orchard_id=o.id).order_by(QualityDetection.created_at.desc()).first()
        pest_time = last_pest.created_at if last_pest else None
        quality_time = last_quality.created_at if last_quality else None
        if pest_time and quality_time:
            item['last_detection_time'] = max(pest_time, quality_time).strftime('%Y-%m-%d %H:%M:%S')
        elif pest_time:
            item['last_detection_time'] = pest_time.strftime('%Y-%m-%d %H:%M:%S')
        elif quality_time:
            item['last_detection_time'] = quality_time.strftime('%Y-%m-%d %H:%M:%S')
        else:
            item['last_detection_time'] = None
        result.append(item)
    return success(result)


@orchard_bp.route('/<int:orchard_id>', methods=['GET'])
def get_orchard(orchard_id):
    """果园详情"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    orchard = Orchard.query.get(orchard_id)
    if not orchard:
        return error('果园不存在')

    if user.role != 'admin' and orchard.user_id != user.id:
        return error('无权访问', 403)

    return success(orchard.to_dict())


@orchard_bp.route('/<int:orchard_id>', methods=['PUT'])
def update_orchard(orchard_id):
    """更新果园"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    orchard = Orchard.query.get(orchard_id)
    if not orchard:
        return error('果园不存在')

    if user.role != 'admin' and orchard.user_id != user.id:
        return error('无权操作', 403)

    data = request.get_json(silent=True) or {}
    if 'name' in data:
        orchard.name = data['name']
    if 'area' in data:
        orchard.area = data['area']
    if 'tree_count' in data:
        orchard.tree_count = data['tree_count']
    if 'location' in data:
        orchard.location = data['location']
    if 'address' in data:
        orchard.address = data['address']

    db.session.commit()
    create_operation_log(user.id, '更新果园', f'更新果园: {orchard.name}', request.remote_addr)
    return success(orchard.to_dict(), '更新成功')
