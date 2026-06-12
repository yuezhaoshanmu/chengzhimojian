# -*- coding: utf-8 -*-
"""全局配置文件"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-me')

# JWT密钥 - 管理员与用户隔离
ADMIN_JWT_SECRET = os.environ.get('ADMIN_JWT_SECRET', 'dev-admin-jwt-secret-change-me')
USER_JWT_SECRET = os.environ.get('USER_JWT_SECRET', 'dev-user-jwt-secret-change-me')

# JWT过期时间(小时)
JWT_EXPIRATION_HOURS = 24

# 数据库配置 - MySQL
SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL',
    'mysql+pymysql://user:password@localhost:3306/czmj')
SQLALCHEMY_TRACK_MODIFICATIONS = False

# 上传配置
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

# AI 视觉工程目录。uploads 只放用户上传图，训练集、模型和推理产物分开管理。
DATASET_FOLDER = os.path.join(BASE_DIR, 'datasets')
RAW_DATASET_FOLDER = os.path.join(DATASET_FOLDER, 'raw')
PROCESSED_DATASET_FOLDER = os.path.join(DATASET_FOLDER, 'processed')
MODEL_FOLDER = os.path.join(BASE_DIR, 'models')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'outputs')
ANNOTATED_FOLDER = os.path.join(OUTPUT_FOLDER, 'annotated')
REPORT_FOLDER = os.path.join(OUTPUT_FOLDER, 'reports')
METRICS_FOLDER = os.path.join(OUTPUT_FOLDER, 'metrics')
EXPORTED_MODEL_FOLDER = os.path.join(MODEL_FOLDER, 'exported')

MODEL_PATHS = {
    'pest': os.path.join(MODEL_FOLDER, 'pest_best.pt'),
    'pest_cls': os.path.join(MODEL_FOLDER, 'pest_cls_best.pt'),
    'quality': os.path.join(MODEL_FOLDER, 'quality_best.pt'),
    'ripeness': os.path.join(MODEL_FOLDER, 'ripeness_best.pt'),
    'size': os.path.join(MODEL_FOLDER, 'size_best.pt'),
}

# ORANGE_DATE 专用分类模型配置
ORANGE_DATE_ONLY = True
ORANGE_DATE_CONF_THRESHOLD = float(os.environ.get('ORANGE_DATE_CONF_THRESHOLD', '0.20'))
ORANGE_DATE_IOU_THRESHOLD = float(os.environ.get('ORANGE_DATE_IOU_THRESHOLD', '0.45'))
ORANGE_DATE_MODEL_FOLDER = os.path.join(MODEL_FOLDER, 'orange_date')
MODEL_PATHS.update({
    'orange_date_fruit': os.path.join(ORANGE_DATE_MODEL_FOLDER, 'orange_date_fruit_cls_best.pt'),
    'orange_date_leaf': os.path.join(ORANGE_DATE_MODEL_FOLDER, 'orange_date_leaf_cls_best.pt'),
    'orange_date_unified': os.path.join(ORANGE_DATE_MODEL_FOLDER, 'orange_date_unified_cls_best.pt'),
    'orange_date_det': os.path.join(ORANGE_DATE_MODEL_FOLDER, 'orange_date_det_best.pt'),
    'orange_date_seg': os.path.join(ORANGE_DATE_MODEL_FOLDER, 'orange_date_seg_best.pt'),
})

# 允许的图片扩展名
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}

# touch to reload

# touch to restore
