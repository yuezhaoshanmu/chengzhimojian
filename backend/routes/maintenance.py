# -*- coding: utf-8 -*-
"""运维API路由 - 设备管理、工单管理、巡检管理、维保台账、运维统计"""
from datetime import datetime, date
from flask import Blueprint, request, g
from sqlalchemy import func
from models import db
from models.maintenance import Device, WorkOrder, InspectionRecord, DeviceMaintenance
from models.orchard import Orchard
from utils.response import success, error

maintenance_bp = Blueprint('maintenance', __name__, url_prefix='/api/maintenance')


# ========== 设备管理 ==========

@maintenance_bp.route('/devices', methods=['GET'])
def get_devices():
    """获取设备列表（支持按果园/区域/状态筛选）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    query = Device.query

    orchard_id = request.args.get('orchard_id')
    status = request.args.get('status')
    device_type = request.args.get('device_type')
    location = request.args.get('location')

    if orchard_id:
        query = query.filter_by(orchard_id=int(orchard_id))
    if status:
        query = query.filter_by(status=status)
    if device_type:
        query = query.filter_by(device_type=device_type)
    if location:
        query = query.filter(Device.location.like(f'%{location}%'))

    devices = query.order_by(Device.created_at.desc()).all()
    return success([d.to_dict() for d in devices])


@maintenance_bp.route('/device/<int:device_id>', methods=['GET'])
def get_device(device_id):
    """获取设备详情（含维保记录）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    device = Device.query.get(device_id)
    if not device:
        return error('设备不存在')

    device_dict = device.to_dict()
    # 附加维保记录
    maintenance_list = DeviceMaintenance.query.filter_by(device_id=device_id)\
        .order_by(DeviceMaintenance.created_at.desc()).limit(20).all()
    device_dict['maintenance_records'] = [m.to_dict() for m in maintenance_list]

    # 附加最近工单
    work_orders = WorkOrder.query.filter_by(device_id=device_id)\
        .order_by(WorkOrder.created_at.desc()).limit(10).all()
    device_dict['recent_work_orders'] = [w.to_dict() for w in work_orders]

    return success(device_dict)


@maintenance_bp.route('/device/<int:device_id>/status', methods=['POST'])
def update_device_status(device_id):
    """更新设备状态"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    device = Device.query.get(device_id)
    if not device:
        return error('设备不存在')

    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    if new_status not in ('online', 'offline', 'fault'):
        return error('状态值无效，可选: online/offline/fault')

    device.status = new_status
    db.session.commit()
    return success(device.to_dict(), '状态更新成功')


# ========== 工单管理 ==========

@maintenance_bp.route('/repair', methods=['POST'])
def submit_repair():
    """农户提交报修工单"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    data = request.get_json(silent=True) or {}
    device_id = data.get('device_id')
    description = data.get('description', '')

    if not device_id:
        return error('设备ID不能为空')

    device = Device.query.get(device_id)
    if not device:
        return error('设备不存在')

    work_order = WorkOrder(
        device_id=device_id,
        reporter_id=user.id,
        description=description,
        status='pending',
        images=','.join(data.get('images', [])) if isinstance(data.get('images'), list) else data.get('images', '')
    )
    db.session.add(work_order)
    db.session.commit()
    return success(work_order.to_dict(), '报修工单提交成功')


@maintenance_bp.route('/workorders', methods=['GET'])
def get_workorders():
    """获取工单列表（支持按状态/运维人员筛选）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    query = WorkOrder.query

    status = request.args.get('status')
    handler_id = request.args.get('handler_id')
    device_id = request.args.get('device_id')

    if status:
        query = query.filter_by(status=status)
    if handler_id:
        query = query.filter_by(handler_id=int(handler_id))
    if device_id:
        query = query.filter_by(device_id=int(device_id))

    work_orders = query.order_by(WorkOrder.created_at.desc()).all()
    return success([w.to_dict() for w in work_orders])


@maintenance_bp.route('/workorder/<int:order_id>/accept', methods=['POST'])
def accept_workorder(order_id):
    """运维人员接单"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    work_order = WorkOrder.query.get(order_id)
    if not work_order:
        return error('工单不存在')

    if work_order.status != 'pending':
        return error('工单状态不允许接单')

    work_order.handler_id = user.id
    work_order.status = 'accepted'
    db.session.commit()
    return success(work_order.to_dict(), '接单成功')


@maintenance_bp.route('/workorder/<int:order_id>/complete', methods=['POST'])
def complete_workorder(order_id):
    """完成维修（上传检修记录）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    work_order = WorkOrder.query.get(order_id)
    if not work_order:
        return error('工单不存在')

    if work_order.status != 'accepted':
        return error('工单状态不允许完成操作')

    data = request.get_json(silent=True) or {}
    work_order.repair_record = data.get('repair_record', '')
    if data.get('images'):
        work_order.images = ','.join(data['images']) if isinstance(data['images'], list) else data['images']
    work_order.status = 'completed'
    work_order.completed_at = datetime.now()

    # 更新设备最近维保时间
    device = Device.query.get(work_order.device_id)
    if device:
        device.last_maintenance = datetime.now()
        device.status = 'online'

    # 同时创建维保记录
    maintenance = DeviceMaintenance(
        device_id=work_order.device_id,
        type='repair',
        description=work_order.repair_record or work_order.description,
        operator_id=user.id,
        cost=data.get('cost', 0)
    )
    db.session.add(maintenance)
    db.session.commit()
    return success(work_order.to_dict(), '维修完成')


@maintenance_bp.route('/workorder/<int:order_id>/close', methods=['POST'])
def close_workorder(order_id):
    """关闭工单"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    work_order = WorkOrder.query.get(order_id)
    if not work_order:
        return error('工单不存在')

    if work_order.status != 'completed':
        return error('只有已完成的工单才能关闭')

    work_order.status = 'closed'
    db.session.commit()
    return success(work_order.to_dict(), '工单已关闭')


# ========== 巡检管理 ==========

@maintenance_bp.route('/inspection', methods=['POST'])
def submit_inspection():
    """提交巡检记录"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    data = request.get_json(silent=True) or {}
    device_id = data.get('device_id')
    if not device_id:
        return error('设备ID不能为空')

    device = Device.query.get(device_id)
    if not device:
        return error('设备不存在')

    plan_date = data.get('plan_date')
    check_time = data.get('check_time')
    result = data.get('result', 'normal')

    if result not in ('normal', 'abnormal'):
        return error('巡检结果值无效，可选: normal/abnormal')

    record = InspectionRecord(
        device_id=device_id,
        inspector_id=user.id,
        plan_date=datetime.strptime(plan_date, '%Y-%m-%d').date() if plan_date else date.today(),
        check_time=datetime.strptime(check_time, '%Y-%m-%d %H:%M:%S') if check_time else datetime.now(),
        result=result,
        notes=data.get('notes', ''),
        images=','.join(data.get('images', [])) if isinstance(data.get('images'), list) else data.get('images', '')
    )
    db.session.add(record)

    # 如果巡检结果异常，自动创建工单
    if result == 'abnormal':
        work_order = WorkOrder(
            device_id=device_id,
            reporter_id=user.id,
            description=f'巡检发现异常: {data.get("notes", "设备异常")}',
            status='pending'
        )
        db.session.add(work_order)
        # 更新设备状态为故障
        device.status = 'fault'

    db.session.commit()
    return success(record.to_dict(), '巡检记录提交成功')


@maintenance_bp.route('/inspections', methods=['GET'])
def get_inspections():
    """获取巡检记录列表"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    query = InspectionRecord.query

    device_id = request.args.get('device_id')
    result = request.args.get('result')
    inspector_id = request.args.get('inspector_id')

    if device_id:
        query = query.filter_by(device_id=int(device_id))
    if result:
        query = query.filter_by(result=result)
    if inspector_id:
        query = query.filter_by(inspector_id=int(inspector_id))

    records = query.order_by(InspectionRecord.created_at.desc()).all()
    return success([r.to_dict() for r in records])


# ========== 设备台账 ==========

@maintenance_bp.route('/ledger', methods=['GET'])
def get_ledger():
    """获取设备台账列表"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    query = Device.query

    orchard_id = request.args.get('orchard_id')
    device_type = request.args.get('device_type')
    status = request.args.get('status')

    if orchard_id:
        query = query.filter_by(orchard_id=int(orchard_id))
    if device_type:
        query = query.filter_by(device_type=device_type)
    if status:
        query = query.filter_by(status=status)

    devices = query.order_by(Device.created_at.desc()).all()

    ledger_list = []
    for d in devices:
        item = d.to_dict()
        # 附加果园信息
        orchard = Orchard.query.get(d.orchard_id) if d.orchard_id else None
        item['orchard_name'] = orchard.name if orchard else None
        # 附加维保次数
        item['maintenance_count'] = DeviceMaintenance.query.filter_by(device_id=d.id).count()
        # 附加工单统计
        item['work_order_count'] = WorkOrder.query.filter_by(device_id=d.id).count()
        item['pending_order_count'] = WorkOrder.query.filter_by(device_id=d.id, status='pending').count()
        ledger_list.append(item)

    return success(ledger_list)


# ========== 运维统计 ==========

@maintenance_bp.route('/stats', methods=['GET'])
def get_stats():
    """运维统计数据（设备在线率、工单完成率等）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    # 设备统计
    total_devices = Device.query.count()
    online_devices = Device.query.filter_by(status='online').count()
    offline_devices = Device.query.filter_by(status='offline').count()
    fault_devices = Device.query.filter_by(status='fault').count()
    online_rate = round(online_devices / total_devices * 100, 1) if total_devices > 0 else 0

    # 工单统计
    total_orders = WorkOrder.query.count()
    pending_orders = WorkOrder.query.filter_by(status='pending').count()
    accepted_orders = WorkOrder.query.filter_by(status='accepted').count()
    completed_orders = WorkOrder.query.filter_by(status='completed').count()
    closed_orders = WorkOrder.query.filter_by(status='closed').count()
    order_completion_rate = round((completed_orders + closed_orders) / total_orders * 100, 1) if total_orders > 0 else 0

    # 巡检统计
    total_inspections = InspectionRecord.query.count()
    normal_inspections = InspectionRecord.query.filter_by(result='normal').count()
    abnormal_inspections = InspectionRecord.query.filter_by(result='abnormal').count()

    # 维保统计
    total_maintenances = DeviceMaintenance.query.count()
    routine_count = DeviceMaintenance.query.filter_by(type='routine').count()
    repair_count = DeviceMaintenance.query.filter_by(type='repair').count()
    upgrade_count = DeviceMaintenance.query.filter_by(type='upgrade').count()
    total_cost = db.session.query(func.sum(DeviceMaintenance.cost)).scalar() or 0

    # 设备类型分布
    sensor_count = Device.query.filter_by(device_type='sensor').count()
    detector_count = Device.query.filter_by(device_type='detector').count()
    camera_count = Device.query.filter_by(device_type='camera').count()

    stats = {
        'device': {
            'total': total_devices,
            'online': online_devices,
            'offline': offline_devices,
            'fault': fault_devices,
            'online_rate': online_rate,
            'type_distribution': {
                'sensor': sensor_count,
                'detector': detector_count,
                'camera': camera_count
            }
        },
        'work_order': {
            'total': total_orders,
            'pending': pending_orders,
            'accepted': accepted_orders,
            'completed': completed_orders,
            'closed': closed_orders,
            'completion_rate': order_completion_rate
        },
        'inspection': {
            'total': total_inspections,
            'normal': normal_inspections,
            'abnormal': abnormal_inspections
        },
        'maintenance': {
            'total': total_maintenances,
            'routine': routine_count,
            'repair': repair_count,
            'upgrade': upgrade_count,
            'total_cost': round(float(total_cost), 2)
        }
    }
    return success(stats)
