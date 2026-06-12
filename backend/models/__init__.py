# -*- coding: utf-8 -*-
"""数据库模型包 - 导入所有模型并提供db对象"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# 导入所有模型
from models.user import User
from models.orchard import Orchard
from models.detection import PestDetection, QualityDetection
from models.pest_knowledge import PestKnowledge
from models.product import Product
from models.order import Order
from models.prediction import Prediction
from models.config import SystemConfig
from models.log import OperationLog
from models.detect import DetectionRecord, AlertRecord, MonitorDevice, GrowthPrediction
from models.maintenance import Device, WorkOrder, InspectionRecord, DeviceMaintenance

__all__ = [
    'db', 'User', 'Orchard', 'PestDetection', 'QualityDetection',
    'PestKnowledge', 'Product', 'Order', 'Prediction', 'SystemConfig', 'OperationLog',
    'DetectionRecord', 'AlertRecord', 'MonitorDevice', 'GrowthPrediction',
    'Device', 'WorkOrder', 'InspectionRecord', 'DeviceMaintenance'
]
