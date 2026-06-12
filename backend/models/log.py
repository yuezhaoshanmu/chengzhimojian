# -*- coding: utf-8 -*-
"""操作日志模型"""
from datetime import datetime
from models import db


class OperationLog(db.Model):
    """操作日志表"""
    __tablename__ = 'operation_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), comment='操作用户ID')
    action = db.Column(db.String(100), comment='操作类型')
    detail = db.Column(db.Text, comment='操作详情')
    ip = db.Column(db.String(50), comment='IP地址')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'detail': self.detail,
            'ip': self.ip,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'username': self.operator.username if self.operator else None,
            'real_name': self.operator.real_name if self.operator else None
        }
