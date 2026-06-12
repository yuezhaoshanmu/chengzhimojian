# -*- coding: utf-8 -*-
"""JWT工具 - 管理员与用户Token隔离"""
import jwt
from datetime import datetime, timedelta
import config


def generate_token(user_id, role, secret_key=None):
    """生成JWT Token
    Args:
        user_id: 用户ID
        role: 用户角色
        secret_key: 自定义密钥，不传则根据角色自动选择
    Returns:
        token字符串
    """
    if secret_key is None:
        secret_key = config.ADMIN_JWT_SECRET if role == 'admin' else config.USER_JWT_SECRET

    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=config.JWT_EXPIRATION_HOURS),
        'iat': datetime.utcnow()
    }
    token = jwt.encode(payload, secret_key, algorithm='HS256')
    return token


def verify_token(token, secret_key=None, role=None):
    """验证JWT Token
    Args:
        token: JWT Token字符串
        secret_key: 自定义密钥
        role: 指定角色验证
    Returns:
        解码后的payload字典，失败返回None
    """
    try:
        if secret_key is None:
            if role == 'admin':
                secret_key = config.ADMIN_JWT_SECRET
            else:
                secret_key = config.USER_JWT_SECRET

        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def decode_token_without_verify(token):
    """不验证签名解码Token（仅用于获取payload信息）"""
    try:
        return jwt.decode(token, options={"verify_signature": False})
    except Exception:
        return None
