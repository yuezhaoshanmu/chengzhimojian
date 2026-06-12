# -*- coding: utf-8 -*-
"""商品货源模型"""
from datetime import datetime
from models import db


class Product(db.Model):
    """商品/货源表"""
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='发布者ID')
    type = db.Column(db.String(20), nullable=False, default='source', comment='类型: source货源/goods商品')
    name = db.Column(db.String(200), nullable=False, comment='名称')
    description = db.Column(db.Text, comment='描述')
    price = db.Column(db.Float, default=0, comment='价格')
    quantity = db.Column(db.Float, default=0, comment='数量')
    unit = db.Column(db.String(20), default='斤', comment='单位')
    grade = db.Column(db.String(20), comment='等级')
    origin = db.Column(db.String(100), comment='产地')
    image = db.Column(db.String(255), comment='图片路径')
    status = db.Column(db.String(20), default='pending', comment='状态: pending/approved/rejected/active/inactive')
    review_note = db.Column(db.Text, comment='审核备注')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联
    orders = db.relationship('Order', backref='product', lazy='dynamic')

    def to_dict(self):
        """转换为字典"""
        image_url = self.image or ''
        # 返回相对路径，由前端拼接完整URL
        return {
            'id': self.id,
            'user_id': self.user_id,
            'type': self.type,
            'name': self.name,
            'description': self.description,
            'price': self.price,
            'quantity': self.quantity,
            'unit': self.unit,
            'grade': self.grade,
            'origin': self.origin,
            'image': image_url,
            'status': self.status,
            'review_note': self.review_note,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
            'seller_name': self.seller.real_name if self.seller else None
        }
