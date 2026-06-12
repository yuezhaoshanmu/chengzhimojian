# -*- coding: utf-8 -*-
"""订单模型"""
from datetime import datetime
from models import db


class Order(db.Model):
    """订单表"""
    __tablename__ = 'orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='买家ID')
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='卖家ID')
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    quantity = db.Column(db.Float, default=0, comment='购买数量')
    total_price = db.Column(db.Float, default=0, comment='总价')
    status = db.Column(db.String(20), default='pending', comment='状态: pending/paid/shipped/completed/cancelled/disputed')
    address = db.Column(db.String(255), comment='收货地址')
    note = db.Column(db.Text, comment='备注')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    def to_dict(self):
        """转换为字典"""
        product_image_url = self.product.image if self.product else None
        # 返回相对路径，由前端拼接完整URL
        if not product_image_url:
            product_image_url = ''
        return {
            'id': self.id,
            'buyer_id': self.buyer_id,
            'seller_id': self.seller_id,
            'product_id': self.product_id,
            'quantity': self.quantity,
            'total_price': self.total_price,
            'status': self.status,
            'address': self.address,
            'note': self.note,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
            'buyer_name': self.buyer.real_name if self.buyer else None,
            'seller_name': self.seller.real_name if self.seller else None,
            'product_name': self.product.name if self.product else None,
            'product_image': product_image_url
        }
