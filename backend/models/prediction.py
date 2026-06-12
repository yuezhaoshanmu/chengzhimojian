# -*- coding: utf-8 -*-
"""预测模型"""
from datetime import datetime
from models import db


class Prediction(db.Model):
    """预测数据表"""
    __tablename__ = 'predictions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    type = db.Column(db.String(20), nullable=False, comment='类型: production/price/pest/risk')
    data = db.Column(db.Text, comment='预测数据(JSON格式)')
    period = db.Column(db.String(50), comment='预测周期')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        """转换为字典"""
        import json
        data_obj = None
        if self.data:
            try:
                data_obj = json.loads(self.data)
            except (json.JSONDecodeError, TypeError):
                data_obj = self.data
        return {
            'id': self.id,
            'type': self.type,
            'data': data_obj,
            'period': self.period,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
