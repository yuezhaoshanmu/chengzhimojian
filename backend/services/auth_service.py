# -*- coding: utf-8 -*-
"""认证服务 - 密码hash/验证、JWT生成/验证、用户注册/登录"""
from werkzeug.security import generate_password_hash, check_password_hash
from utils.jwt_utils import generate_token, verify_token, decode_token_without_verify
from utils.validators import validate_required, validate_username, validate_password, validate_phone, validate_role
from models import db
from models.user import User
from models.log import OperationLog


def register_user(data):
    """用户注册
    Args:
        data: {username, password, role, real_name, phone, ...}
    Returns:
        (bool, str, User|None) - (是否成功, 消息, 用户对象)
    """
    # 校验必填字段
    valid, msg = validate_required(data, ['username', 'password', 'role'])
    if not valid:
        return False, msg, None

    # 校验用户名格式
    if not validate_username(data['username']):
        return False, '用户名格式不正确(3-20位字母数字下划线)', None

    # 校验密码
    if not validate_password(data['password']):
        return False, '密码长度不能少于6位', None

    # 校验角色
    if not validate_role(data['role']):
        return False, '角色类型不正确', None

    # 校验手机号
    if 'phone' in data and data['phone'] and not validate_phone(data['phone']):
        return False, '手机号格式不正确', None

    # 检查用户名是否已存在
    if User.query.filter_by(username=data['username']).first():
        return False, '用户名已存在', None

    # 创建用户
    user = User(
        username=data['username'],
        password_hash=generate_password_hash(data['password']),
        role=data['role'],
        real_name=data.get('real_name', ''),
        phone=data.get('phone', ''),
        status='active'
    )
    db.session.add(user)
    db.session.commit()

    return True, '注册成功', user


def login_user(data):
    """用户登录
    Args:
        data: {username, password, role}
    Returns:
        (bool, str, dict|None) - (是否成功, 消息, {token, user})
    """
    valid, msg = validate_required(data, ['username', 'password'])
    if not valid:
        return False, msg, None

    user = User.query.filter_by(username=data['username']).first()
    if not user:
        return False, '用户名或密码错误', None

    if not check_password_hash(user.password_hash, data['password']):
        return False, '用户名或密码错误', None

    if user.status != 'active':
        return False, '账号已被禁用', None

    # 如果指定了角色，校验角色是否匹配
    if 'role' in data and data['role'] and data['role'] != user.role:
        return False, '角色不匹配', None

    # 生成Token
    token = generate_token(user.id, user.role)

    return True, '登录成功', {
        'token': token,
        'user': user.to_dict()
    }


def get_user_by_token(token):
    """通过Token获取用户
    Args:
        token: JWT Token
    Returns:
        User对象或None
    """
    # 先解码获取角色信息
    payload = decode_token_without_verify(token)
    if not payload:
        return None

    role = payload.get('role')
    user_id = payload.get('user_id')

    # 用对应密钥验证
    payload_verified = verify_token(token, role=role)
    if not payload_verified:
        return None

    return User.query.get(payload_verified['user_id'])


def create_operation_log(user_id, action, detail, ip=''):
    """创建操作日志"""
    log = OperationLog(
        user_id=user_id,
        action=action,
        detail=detail,
        ip=ip
    )
    db.session.add(log)
    db.session.commit()
