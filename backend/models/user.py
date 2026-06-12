# -*- coding: utf-8 -*-
"""用户模型"""
from datetime import datetime
from models import db


class User(db.Model):
    """用户表"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False, comment='用户名')
    password_hash = db.Column(db.String(255), nullable=False, comment='密码哈希')
    role = db.Column(db.String(20), nullable=False, default='farmer', comment='角色: farmer/buyer/merchant/admin')
    real_name = db.Column(db.String(50), comment='真实姓名')
    phone = db.Column(db.String(20), comment='手机号')
    avatar = db.Column(db.String(255), comment='头像路径')
    status = db.Column(db.String(20), default='active', comment='状态: active/disabled')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联
    orchards = db.relationship('Orchard', backref='owner', lazy='dynamic')
    pest_detections = db.relationship('PestDetection', backref='detector', lazy='dynamic')
    quality_detections = db.relationship('QualityDetection', backref='detector', lazy='dynamic')
    products = db.relationship('Product', backref='seller', lazy='dynamic')
    buy_orders = db.relationship('Order', foreign_keys='Order.buyer_id', backref='buyer', lazy='dynamic')
    sell_orders = db.relationship('Order', foreign_keys='Order.seller_id', backref='seller', lazy='dynamic')
    operation_logs = db.relationship('OperationLog', backref='operator', lazy='dynamic')
    detection_records = db.relationship('DetectionRecord', backref='detector', lazy='dynamic')

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'real_name': self.real_name,
            'phone': self.phone,
            'avatar': self.avatar,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
