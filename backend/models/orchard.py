# -*- coding: utf-8 -*-
"""果园模型"""
from datetime import datetime
from models import db


class Orchard(db.Model):
    """果园表"""
    __tablename__ = 'orchards'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='所属用户ID')
    name = db.Column(db.String(100), nullable=False, comment='果园名称')
    area = db.Column(db.Float, default=0, comment='面积(亩)')
    tree_count = db.Column(db.Integer, default=0, comment='果树数量')
    location = db.Column(db.String(200), comment='位置坐标')
    address = db.Column(db.String(255), comment='详细地址')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    # 关联
    pest_detections = db.relationship('PestDetection', backref='orchard', lazy='dynamic')
    quality_detections = db.relationship('QualityDetection', backref='orchard', lazy='dynamic')

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'area': self.area,
            'tree_count': self.tree_count,
            'location': self.location,
            'address': self.address,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'owner_name': self.owner.real_name if self.owner else None
        }
