# -*- coding: utf-8 -*-
"""AI检测相关数据模型 - 检测记录、告警记录、监控设备、长势预测"""
import json
import os
from datetime import datetime
from models import db


def _public_file_url(path):
    if not path:
        return None
    if path.startswith('http') or path.startswith('/'):
        return path
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    full_path = os.path.join(base_dir, path.replace('/', os.sep))
    if os.path.isfile(full_path):
        return '/' + path.replace('\\', '/').lstrip('/')
    return '/' + path.replace('\\', '/').lstrip('/')


def _json_loads(value, fallback=None):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback if fallback is not None else value


class DetectionRecord(db.Model):
    """检测记录表"""
    __tablename__ = 'detection_records'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='检测用户ID')
    type = db.Column(db.String(10), nullable=False, default='image', comment='检测类型: image/video')
    file_path = db.Column(db.String(255), comment='原始文件路径')
    result_path = db.Column(db.String(255), comment='检测结果文件路径(标注图/视频)')
    orchard_id = db.Column(db.Integer, db.ForeignKey('orchards.id'), comment='果园ID')
    mode = db.Column(db.String(20), default='pest', comment='检测模式')
    disease_type = db.Column(db.String(50), comment='病害类型')
    pest_type = db.Column(db.String(50), comment='病虫害类别')
    quality_grade = db.Column(db.String(20), comment='品质等级')
    quality_score = db.Column(db.Float, default=0, comment='品质评分')
    ripeness = db.Column(db.String(20), comment='成熟度')
    size_grade = db.Column(db.String(20), comment='大小等级')
    confidence = db.Column(db.Float, default=0, comment='置信度')
    bbox_json = db.Column(db.Text, comment='检测框 JSON')
    raw_result_json = db.Column(db.Text, comment='完整检测结果 JSON')
    is_anomalous = db.Column(db.Boolean, default=False, comment='是否异常')
    status = db.Column(db.String(20), default='pending', comment='状态: pending/detected/rechecked')
    source = db.Column(db.String(20), default='self_test', comment='来源: self_test/admin')
    recheck_result = db.Column(db.String(200), comment='复检结果')
    recheck_by = db.Column(db.Integer, comment='复检人ID')
    recheck_at = db.Column(db.DateTime, comment='复检时间')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'type': self.type,
            'file_path': self.file_path,
            'result_path': self.result_path,
            'image': _public_file_url(self.file_path),
            'image_url': _public_file_url(self.file_path),
            'original_image': self.file_path,
            'annotated_image': self.result_path,
            'annotated_image_url': _public_file_url(self.result_path),
            'orchard_id': self.orchard_id,
            'mode': self.mode,
            'disease_type': self.disease_type,
            'pest_type': self.pest_type or self.disease_type,
            'quality_grade': self.quality_grade,
            'quality_score': round(self.quality_score, 2) if self.quality_score else 0,
            'ripeness': self.ripeness,
            'size_grade': self.size_grade,
            'confidence': round(self.confidence, 4) if self.confidence else 0,
            'bbox': _json_loads(self.bbox_json, []),
            'bbox_json': _json_loads(self.bbox_json, []),
            'raw_result': _json_loads(self.raw_result_json, {}),
            'raw_result_json': _json_loads(self.raw_result_json, {}),
            'is_anomalous': self.is_anomalous,
            'status': self.status,
            'source': self.source,
            'recheck_result': self.recheck_result,
            'recheck_by': self.recheck_by,
            'recheck_at': self.recheck_at.strftime('%Y-%m-%d %H:%M:%S') if self.recheck_at else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'detector_name': self.detector.real_name if self.detector else None,
        }


class AlertRecord(db.Model):
    """告警记录表"""
    __tablename__ = 'alert_records'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey('monitor_devices.id'), comment='设备ID')
    orchard_id = db.Column(db.Integer, db.ForeignKey('orchards.id'), comment='果园ID')
    alert_type = db.Column(db.String(50), comment='告警类型: disease/device/weather')
    severity = db.Column(db.String(10), default='medium', comment='严重程度: low/medium/high/critical')
    description = db.Column(db.String(500), comment='告警描述')
    handled = db.Column(db.Boolean, default=False, comment='是否已处理')
    handled_by = db.Column(db.Integer, comment='处理人ID')
    handled_at = db.Column(db.DateTime, comment='处理时间')
    handle_remark = db.Column(db.String(500), comment='处理备注')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'orchard_id': self.orchard_id,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'description': self.description,
            'handled': self.handled,
            'handled_by': self.handled_by,
            'handled_at': self.handled_at.strftime('%Y-%m-%d %H:%M:%S') if self.handled_at else None,
            'handle_remark': self.handle_remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }


class MonitorDevice(db.Model):
    """监控设备表"""
    __tablename__ = 'monitor_devices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    orchard_id = db.Column(db.Integer, db.ForeignKey('orchards.id'), comment='所属果园ID')
    device_name = db.Column(db.String(100), nullable=False, comment='设备名称')
    device_url = db.Column(db.String(255), comment='监控流地址')
    status = db.Column(db.String(20), default='offline', comment='状态: online/offline')
    region = db.Column(db.String(100), comment='所属地区')
    owner_name = db.Column(db.String(50), comment='农户姓名')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        return {
            'id': self.id,
            'orchard_id': self.orchard_id,
            'device_name': self.device_name,
            'device_url': self.device_url,
            'status': self.status,
            'region': self.region,
            'owner_name': self.owner_name,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }


class GrowthPrediction(db.Model):
    """长势预测表"""
    __tablename__ = 'growth_predictions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    orchard_id = db.Column(db.Integer, db.ForeignKey('orchards.id'), nullable=False, comment='果园ID')
    yield_estimate = db.Column(db.Float, default=0, comment='预估产量(吨)')
    quality_rate = db.Column(db.Float, default=0, comment='优质果率(%)')
    maturity_cycle = db.Column(db.String(50), comment='成熟周期')
    data_sources = db.Column(db.String(200), comment='数据来源(逗号分隔)')
    prediction_date = db.Column(db.Date, comment='预测日期')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')

    def to_dict(self):
        return {
            'id': self.id,
            'orchard_id': self.orchard_id,
            'yield_estimate': round(self.yield_estimate, 2) if self.yield_estimate else 0,
            'quality_rate': round(self.quality_rate, 2) if self.quality_rate else 0,
            'maturity_cycle': self.maturity_cycle,
            'data_sources': self.data_sources.split(',') if self.data_sources else [],
            'prediction_date': self.prediction_date.strftime('%Y-%m-%d') if self.prediction_date else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }
