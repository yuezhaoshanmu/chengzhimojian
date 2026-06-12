# -*- coding: utf-8 -*-
"""认证路由 - 登录、注册、获取用户信息"""
from flask import Blueprint, request, g
from services.auth_service import register_user, login_user, get_user_by_token, create_operation_log
from utils.response import success, error

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/login', methods=['POST'])
def login():
    """登录接口"""
    data = request.get_json(silent=True) or {}
    ok, msg, result = login_user(data)
    if ok:
        # 记录登录日志
        create_operation_log(
            user_id=result['user']['id'],
            action='登录',
            detail=f"用户 {result['user']['username']} 登录系统",
            ip=request.remote_addr
        )
        return success(result, msg)
    return error(msg)


@auth_bp.route('/register', methods=['POST'])
def register():
    """注册接口"""
    data = request.get_json(silent=True) or {}
    ok, msg, user = register_user(data)
    if ok:
        return success(user.to_dict(), msg)
    return error(msg)


@auth_bp.route('/profile', methods=['GET'])
def profile():
    """获取当前用户信息"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)
    return success(user.to_dict())
