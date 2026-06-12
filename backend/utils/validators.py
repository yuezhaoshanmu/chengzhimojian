# -*- coding: utf-8 -*-
"""参数校验工具"""
import re


def validate_required(data, fields):
    """校验必填字段
    Args:
        data: 请求数据字典
        fields: 必填字段名列表
    Returns:
        (bool, str) - (是否通过, 错误信息)
    """
    if not data:
        return False, "请求数据不能为空"
    for field in fields:
        if field not in data or data[field] is None or str(data[field]).strip() == '':
            return False, f"字段 '{field}' 不能为空"
    return True, ""


def validate_phone(phone):
    """校验手机号格式"""
    if not phone:
        return True  # 手机号非必填
    pattern = r'^1[3-9]\d{9}$'
    if not re.match(pattern, phone):
        return False
    return True


def validate_role(role):
    """校验用户角色"""
    valid_roles = ['farmer', 'buyer', 'merchant', 'admin', 'tech']
    return role in valid_roles


def validate_username(username):
    """校验用户名 - 3-20位字母数字下划线"""
    if not username:
        return False
    pattern = r'^[a-zA-Z0-9_]{3,20}$'
    return bool(re.match(pattern, username))


def validate_password(password):
    """校验密码 - 至少6位"""
    if not password or len(password) < 6:
        return False
    return True
