# -*- coding: utf-8 -*-
"""病虫害知识库模型"""
from datetime import datetime
from models import db


class PestKnowledge(db.Model):
    """病虫害知识库表"""
    __tablename__ = 'pest_knowledge'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, comment='病虫害名称')
    symptoms = db.Column(db.Text, comment='症状描述')
    season = db.Column(db.String(50), comment='高发季节')
    prevention = db.Column(db.Text, comment='防治方法')
    reference_image = db.Column(db.String(255), comment='参考图片路径')
    status = db.Column(db.String(20), default='active', comment='状态: active/inactive')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'symptoms': self.symptoms,
            'season': self.season,
            'prevention': self.prevention,
            'reference_image': self.reference_image,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
