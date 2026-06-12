# -*- coding: utf-8 -*-
"""检测模型 - 病虫害检测与品质检测"""
import os
from datetime import datetime
from models import db


def _get_image_url(image_path):
    """检查图片文件是否存在，存在则返回可访问URL，否则返回None"""
    if not image_path:
        return None
    # 获取项目根目录（backend目录）
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    full_path = os.path.join(base_dir, image_path)
    if os.path.isfile(full_path):
        return f'/{image_path}'
    return None


class PestDetection(db.Model):
    """病虫害检测记录表"""
    __tablename__ = 'pest_detections'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='检测用户ID')
    orchard_id = db.Column(db.Integer, db.ForeignKey('orchards.id'), comment='果园ID')
    image_path = db.Column(db.String(255), comment='检测图片路径')
    pest_type = db.Column(db.String(50), comment='病虫害类型')
    confidence = db.Column(db.Float, default=0, comment='置信度')
    bbox = db.Column(db.Text, comment='检测框坐标(JSON字符串)')
    is_anomalous = db.Column(db.Boolean, default=False, comment='是否标记为异常')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        """转换为字典"""
        import json
        bbox_data = None
        if self.bbox:
            try:
                bbox_data = json.loads(self.bbox)
            except (json.JSONDecodeError, TypeError):
                bbox_data = self.bbox
        return {
            'id': self.id,
            'user_id': self.user_id,
            'orchard_id': self.orchard_id,
            'image': _get_image_url(self.image_path),
            'image_path': self.image_path,
            'pest_type': self.pest_type,
            'confidence': round(self.confidence, 4) if self.confidence else 0,
            'bbox': bbox_data,
            'is_anomalous': self.is_anomalous,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'detector_name': self.detector.real_name if self.detector else None,
            'orchard_name': self.orchard.name if self.orchard else None,
            'type': 'pest'
        }


class QualityDetection(db.Model):
    """品质检测记录表"""
    __tablename__ = 'quality_detections'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='检测用户ID')
    orchard_id = db.Column(db.Integer, db.ForeignKey('orchards.id'), comment='果园ID')
    image_path = db.Column(db.String(255), comment='检测图片路径')
    grade = db.Column(db.String(20), comment='等级: 优等/中等/次果')
    completeness = db.Column(db.Float, default=0, comment='完整度')
    roundness = db.Column(db.Float, default=0, comment='圆整度')
    defect_ratio = db.Column(db.Float, default=0, comment='瑕疵占比')
    color_saturation = db.Column(db.Float, default=0, comment='色泽饱和度')
    size_score = db.Column(db.Float, default=0, comment='尺寸评分')
    fruit_size = db.Column(db.String(10), comment='果型大小: 大果/中果/小果')
    sweetness = db.Column(db.Float, default=0, comment='甜度(Brix)')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'orchard_id': self.orchard_id,
            'image': _get_image_url(self.image_path),
            'image_path': self.image_path,
            'grade': self.grade,
            'completeness': round(self.completeness, 4) if self.completeness else 0,
            'roundness': round(self.roundness, 4) if self.roundness else 0,
            'defect_ratio': round(self.defect_ratio, 4) if self.defect_ratio else 0,
            'color_saturation': round(self.color_saturation, 4) if self.color_saturation else 0,
            'size_score': round(self.size_score, 4) if self.size_score else 0,
            'fruit_size': self.fruit_size,
            'sweetness': round(self.sweetness, 1) if self.sweetness else 0,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'detector_name': self.detector.real_name if self.detector else None,
            'orchard_name': self.orchard.name if self.orchard else None,
            'type': 'quality'
        }
