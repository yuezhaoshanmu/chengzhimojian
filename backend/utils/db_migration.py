# -*- coding: utf-8 -*-
"""轻量级兼容迁移，避免新增检测字段破坏旧库。"""

from sqlalchemy import inspect, text

from models import db


DETECTION_RECORD_COLUMNS = {
    'orchard_id': {
        'sqlite': 'INTEGER',
        'mysql': 'INT NULL',
        'default': 'INTEGER',
    },
    'mode': {
        'sqlite': "VARCHAR(20) DEFAULT 'pest'",
        'mysql': "VARCHAR(20) DEFAULT 'pest'",
        'default': "VARCHAR(20) DEFAULT 'pest'",
    },
    'pest_type': {
        'sqlite': 'VARCHAR(50)',
        'mysql': 'VARCHAR(50) NULL',
        'default': 'VARCHAR(50)',
    },
    'quality_grade': {
        'sqlite': 'VARCHAR(20)',
        'mysql': 'VARCHAR(20) NULL',
        'default': 'VARCHAR(20)',
    },
    'quality_score': {
        'sqlite': 'FLOAT DEFAULT 0',
        'mysql': 'FLOAT DEFAULT 0',
        'default': 'FLOAT DEFAULT 0',
    },
    'ripeness': {
        'sqlite': 'VARCHAR(20)',
        'mysql': 'VARCHAR(20) NULL',
        'default': 'VARCHAR(20)',
    },
    'size_grade': {
        'sqlite': 'VARCHAR(20)',
        'mysql': 'VARCHAR(20) NULL',
        'default': 'VARCHAR(20)',
    },
    'bbox_json': {
        'sqlite': 'TEXT',
        'mysql': 'TEXT NULL',
        'default': 'TEXT',
    },
    'raw_result_json': {
        'sqlite': 'TEXT',
        'mysql': 'TEXT NULL',
        'default': 'TEXT',
    },
    'is_anomalous': {
        'sqlite': 'BOOLEAN DEFAULT 0',
        'mysql': 'BOOLEAN DEFAULT FALSE',
        'default': 'BOOLEAN DEFAULT FALSE',
    },
}


def ensure_detection_record_columns(logger=None):
    """为旧 detection_records 表补齐新增字段。"""
    engine = db.engine
    inspector = inspect(engine)
    if not inspector.has_table('detection_records'):
        return

    existing = {col['name'] for col in inspector.get_columns('detection_records')}
    dialect = engine.dialect.name
    missing = [name for name in DETECTION_RECORD_COLUMNS if name not in existing]
    if not missing:
        return

    with engine.begin() as conn:
        for column in missing:
            definition = DETECTION_RECORD_COLUMNS[column].get(
                dialect,
                DETECTION_RECORD_COLUMNS[column]['default'],
            )
            sql = f'ALTER TABLE detection_records ADD COLUMN {column} {definition}'
            conn.execute(text(sql))
            if logger:
                logger.info('Added column detection_records.%s', column)


def cleanup_invalid_records(logger=None):
    """清理已有的无效历史记录"""
    try:
        from models.detect import DetectionRecord
        import json

        # 1. 查找并删除基本无效的记录：没有图片、disease_type 包含“未检测到”或“请调整”、bbox_json 为空等
        invalid_records = DetectionRecord.query.filter(
            (DetectionRecord.file_path == None) |
            (DetectionRecord.file_path == '') |
            (DetectionRecord.disease_type.like('%未检测到%')) |
            (DetectionRecord.disease_type.like('%请调整%')) |
            (DetectionRecord.bbox_json == None) |
            (DetectionRecord.bbox_json == '') |
            (DetectionRecord.bbox_json == '[]')
        ).all()

        deleted_count = 0
        for rec in invalid_records:
            db.session.delete(rec)
            deleted_count += 1

        # 2. 查找 raw_result_json 明确包含 should_save: false 或 success: false 的记录
        all_records = DetectionRecord.query.all()
        for rec in all_records:
            if rec.raw_result_json:
                try:
                    raw = json.loads(rec.raw_result_json)
                    if isinstance(raw, dict):
                        if raw.get('should_save') is False or raw.get('success') is False or raw.get('status') == 'no_target':
                            db.session.delete(rec)
                            deleted_count += 1
                except Exception:
                    pass

        if deleted_count > 0:
            db.session.commit()
            if logger:
                logger.info(f"Cleaned up {deleted_count} invalid detection records from database.")
    except Exception as exc:
        db.session.rollback()
        if logger:
            logger.warning(f"Failed to cleanup invalid records: {exc}")

