# -*- coding: utf-8 -*-
"""系统配置路由 - 获取/更新配置(管理员)"""
from flask import Blueprint, request, g
from models import db
from models.config import SystemConfig
from services.auth_service import create_operation_log
from utils.response import success, error

config_bp = Blueprint('config', __name__, url_prefix='/api/config')


@config_bp.route('', methods=['GET'])
def get_config():
    """获取系统配置"""
    user = getattr(g, 'current_user', None)
    if not user or user.role != 'admin':
        return error('权限不足', 403)

    configs = SystemConfig.query.all()
    return success({c.key: c.value for c in configs})


@config_bp.route('', methods=['PUT'])
def update_config():
    """更新系统配置"""
    user = getattr(g, 'current_user', None)
    if not user or user.role != 'admin':
        return error('权限不足', 403)

    data = request.get_json(silent=True) or {}
    updated = []
    for key, value in data.items():
        config_item = SystemConfig.query.filter_by(key=key).first()
        if config_item:
            config_item.value = str(value)
            updated.append(key)
        else:
            config_item = SystemConfig(key=key, value=str(value))
            db.session.add(config_item)
            updated.append(key)

    db.session.commit()
    create_operation_log(user.id, '更新配置', f'更新配置项: {", ".join(updated)}', request.remote_addr)
    return success(None, '配置更新成功')
