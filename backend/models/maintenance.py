# -*- coding: utf-8 -*-
"""运维相关数据模型 - 设备、工单、巡检记录、维保记录"""
from datetime import datetime
from models import db


class Device(db.Model):
    """设备表"""
    __tablename__ = 'maintenance_devices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, comment='设备名称')
    device_type = db.Column(db.String(20), nullable=False, default='sensor', comment='设备类型: sensor/detector/camera')
    orchard_id = db.Column(db.Integer, db.ForeignKey('orchards.id'), comment='所属果园ID')
    status = db.Column(db.String(20), default='online', comment='状态: online/offline/fault')
    location = db.Column(db.String(200), comment='安装位置')
    model = db.Column(db.String(100), comment='设备型号')
    install_date = db.Column(db.Date, comment='安装日期')
    last_maintenance = db.Column(db.DateTime, comment='最近维保时间')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    # 关联
    work_orders = db.relationship('WorkOrder', backref='device', lazy='dynamic')
    inspection_records = db.relationship('InspectionRecord', backref='device', lazy='dynamic')
    maintenance_records = db.relationship('DeviceMaintenance', backref='device', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'device_type': self.device_type,
            'orchard_id': self.orchard_id,
            'status': self.status,
            'location': self.location,
            'model': self.model,
            'install_date': self.install_date.strftime('%Y-%m-%d') if self.install_date else None,
            'last_maintenance': self.last_maintenance.strftime('%Y-%m-%d %H:%M:%S') if self.last_maintenance else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }


class WorkOrder(db.Model):
    """工单表"""
    __tablename__ = 'maintenance_work_orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey('maintenance_devices.id'), nullable=False, comment='设备ID')
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'), comment='报修人ID(农户)')
    handler_id = db.Column(db.Integer, db.ForeignKey('users.id'), comment='处理人ID(运维人员)')
    description = db.Column(db.String(500), comment='故障描述')
    status = db.Column(db.String(20), default='pending', comment='状态: pending/accepted/completed/closed')
    repair_record = db.Column(db.Text, comment='检修记录')
    images = db.Column(db.String(1000), comment='图片(逗号分隔)')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    completed_at = db.Column(db.DateTime, comment='完成时间')

    # 关联到User
    reporter = db.relationship('User', foreign_keys=[reporter_id], backref='reported_work_orders')
    handler = db.relationship('User', foreign_keys=[handler_id], backref='handled_work_orders')

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'reporter_id': self.reporter_id,
            'handler_id': self.handler_id,
            'description': self.description,
            'status': self.status,
            'repair_record': self.repair_record,
            'images': self.images.split(',') if self.images else [],
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'completed_at': self.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.completed_at else None,
            'device_name': self.device.name if self.device else None,
            'reporter_name': self.reporter.real_name if self.reporter else None,
            'handler_name': self.handler.real_name if self.handler else None,
        }


class InspectionRecord(db.Model):
    """巡检记录表"""
    __tablename__ = 'maintenance_inspection_records'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey('maintenance_devices.id'), nullable=False, comment='设备ID')
    inspector_id = db.Column(db.Integer, db.ForeignKey('users.id'), comment='巡检人ID')
    plan_date = db.Column(db.Date, comment='计划巡检日期')
    check_time = db.Column(db.DateTime, comment='实际巡检时间')
    result = db.Column(db.String(20), default='normal', comment='巡检结果: normal/abnormal')
    notes = db.Column(db.String(500), comment='备注')
    images = db.Column(db.String(1000), comment='图片(逗号分隔)')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    # 关联到User
    inspector = db.relationship('User', foreign_keys=[inspector_id], backref='inspection_records')

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'inspector_id': self.inspector_id,
            'plan_date': self.plan_date.strftime('%Y-%m-%d') if self.plan_date else None,
            'check_time': self.check_time.strftime('%Y-%m-%d %H:%M:%S') if self.check_time else None,
            'result': self.result,
            'notes': self.notes,
            'images': self.images.split(',') if self.images else [],
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'device_name': self.device.name if self.device else None,
            'inspector_name': self.inspector.real_name if self.inspector else None,
        }


class DeviceMaintenance(db.Model):
    """维保记录表"""
    __tablename__ = 'maintenance_device_maintenances'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey('maintenance_devices.id'), nullable=False, comment='设备ID')
    type = db.Column(db.String(20), nullable=False, default='routine', comment='维保类型: routine/repair/upgrade')
    description = db.Column(db.String(500), comment='维保描述')
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'), comment='操作人ID')
    cost = db.Column(db.Float, default=0, comment='费用')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    # 关联到User
    operator = db.relationship('User', foreign_keys=[operator_id], backref='device_maintenance_records')

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'type': self.type,
            'description': self.description,
            'operator_id': self.operator_id,
            'cost': round(self.cost, 2) if self.cost else 0,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'device_name': self.device.name if self.device else None,
            'operator_name': self.operator.real_name if self.operator else None,
        }
