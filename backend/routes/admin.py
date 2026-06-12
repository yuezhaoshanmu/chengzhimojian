# -*- coding: utf-8 -*-
"""管理员路由 - 仪表盘、用户管理、商品审核、订单管理"""
from flask import Blueprint, request, g
from models import db
from models.user import User
from models.orchard import Orchard
from models.detection import PestDetection, QualityDetection
from models.product import Product
from models.order import Order
from models.log import OperationLog
from services.auth_service import create_operation_log
from services.history_record_utils import apply_valid_record_sql_filters, filter_valid_records
from utils.response import success, error

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


def _require_admin():
    """校验管理员权限"""
    user = getattr(g, 'current_user', None)
    if not user:
        return None, error('未登录', 401)
    if user.role != 'admin':
        return None, error('权限不足', 403)
    return user, None


@admin_bp.route('/dashboard', methods=['GET'])
def dashboard():
    """仪表盘总览数据"""
    user, err = _require_admin()
    if err:
        return err

    # 基础统计
    user_count = User.query.count()
    orchard_count = Orchard.query.count()
    pest_count = PestDetection.query.count()
    quality_count = QualityDetection.query.count()
    try:
        from models.detect import DetectionRecord

        valid_detection_query = apply_valid_record_sql_filters(
            DetectionRecord.query.filter_by(type='image'),
            DetectionRecord,
        )
        valid_detection_records = filter_valid_records(valid_detection_query.all(), check_image_exists=True)
        valid_detection_count = len(valid_detection_records)
    except Exception:
        valid_detection_query = None
        valid_detection_records = []
        valid_detection_count = pest_count + quality_count
    product_count = Product.query.count()
    order_count = Order.query.count()

    # 交易总额
    total_amount = db.session.query(
        db.func.sum(Order.total_price)
    ).filter(Order.status.in_(['paid', 'shipped', 'completed'])).scalar() or 0

    # 用户角色分布
    role_stats = db.session.query(
        User.role, db.func.count(User.id)
    ).group_by(User.role).all()
    role_distribution = {role: count for role, count in role_stats}

    # 近7天注册趋势
    from datetime import datetime, timedelta
    now = datetime.now()
    recent_users = []
    for i in range(6, -1, -1):
        day = now - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        count = User.query.filter(
            User.created_at.between(day_start, day_end)
        ).count()
        recent_users.append({
            'date': day.strftime('%Y-%m-%d'),
            'count': count
        })

    # 近7天检测趋势
    recent_detections = []
    for i in range(6, -1, -1):
        day = now - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        if valid_detection_query is not None:
            pest_c = sum(1 for record in valid_detection_records if day_start <= record.created_at <= day_end)
            quality_c = 0
        else:
            pest_c = PestDetection.query.filter(
                PestDetection.created_at.between(day_start, day_end)
            ).count()
            quality_c = QualityDetection.query.filter(
                QualityDetection.created_at.between(day_start, day_end)
            ).count()
        recent_detections.append({
            'date': day.strftime('%Y-%m-%d'),
            'pest_count': pest_c,
            'quality_count': quality_c
        })

    # 订单状态分布
    order_status_stats = db.session.query(
        Order.status, db.func.count(Order.id)
    ).group_by(Order.status).all()
    order_status_distribution = {status: count for status, count in order_status_stats}

    # 商品状态分布
    product_status_stats = db.session.query(
        Product.status, db.func.count(Product.id)
    ).group_by(Product.status).all()
    product_status_distribution = {status: count for status, count in product_status_stats}

    data = {
        'user_count': user_count,
        'orchard_count': orchard_count,
        'detection_count': valid_detection_count,
        'pest_count': pest_count,
        'quality_count': quality_count,
        'product_count': product_count,
        'order_count': order_count,
        'total_amount': round(total_amount, 2),
        'role_distribution': role_distribution,
        'recent_users': recent_users,
        'recent_detections': recent_detections,
        'order_status_distribution': order_status_distribution,
        'product_status_distribution': product_status_distribution
    }
    return success(data)


@admin_bp.route('/users', methods=['GET'])
def get_users():
    """用户列表"""
    user, err = _require_admin()
    if err:
        return err

    role = request.args.get('role', '')
    status = request.args.get('status', '')
    keyword = request.args.get('keyword', '')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = User.query
    if role:
        query = query.filter_by(role=role)
    if status:
        query = query.filter_by(status=status)
    if keyword:
        query = query.filter(
            db.or_(
                User.username.contains(keyword),
                User.real_name.contains(keyword),
                User.phone.contains(keyword)
            )
        )

    total = query.count()
    users = query.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [u.to_dict() for u in users]
    })


@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    """更新用户信息"""
    admin, err = _require_admin()
    if err:
        return err

    target = User.query.get(user_id)
    if not target:
        return error('用户不存在')

    data = request.get_json(silent=True) or {}
    if 'real_name' in data:
        target.real_name = data['real_name']
    if 'phone' in data:
        target.phone = data['phone']
    if 'role' in data:
        target.role = data['role']
    if 'avatar' in data:
        target.avatar = data['avatar']

    db.session.commit()
    create_operation_log(admin.id, '更新用户', f'更新用户 {target.username} 信息', request.remote_addr)
    return success(target.to_dict(), '更新成功')


@admin_bp.route('/users/<int:user_id>/status', methods=['PUT'])
def toggle_user_status(user_id):
    """启用/禁用用户"""
    admin, err = _require_admin()
    if err:
        return err

    target = User.query.get(user_id)
    if not target:
        return error('用户不存在')

    data = request.get_json(silent=True) or {}
    new_status = data.get('status', 'active')
    if new_status not in ['active', 'disabled']:
        return error('无效的状态值')

    target.status = new_status
    db.session.commit()
    create_operation_log(admin.id, '变更用户状态', f'将用户 {target.username} 状态改为 {new_status}', request.remote_addr)
    return success(target.to_dict(), '操作成功')


@admin_bp.route('/users/<int:user_id>/logs', methods=['GET'])
def get_user_logs(user_id):
    """用户操作日志"""
    admin, err = _require_admin()
    if err:
        return err

    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = OperationLog.query.filter_by(user_id=user_id)
    total = query.count()
    logs = query.order_by(OperationLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [l.to_dict() for l in logs]
    })


@admin_bp.route('/products/<int:product_id>/review', methods=['PUT'])
def review_product(product_id):
    """审核商品"""
    admin, err = _require_admin()
    if err:
        return err

    product = Product.query.get(product_id)
    if not product:
        return error('商品不存在')

    data = request.get_json(silent=True) or {}
    status = data.get('status', '')
    if status not in ['approved', 'rejected']:
        return error('无效的审核状态')

    product.status = status
    product.review_note = data.get('review_note', '')
    db.session.commit()
    create_operation_log(admin.id, '审核商品', f'审核商品 {product.name} 为 {status}', request.remote_addr)
    return success(product.to_dict(), '审核完成')


@admin_bp.route('/orders', methods=['GET'])
def get_orders():
    """全平台订单列表"""
    admin, err = _require_admin()
    if err:
        return err

    status = request.args.get('status', '')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = Order.query
    if status:
        query = query.filter_by(status=status)

    total = query.count()
    orders = query.order_by(Order.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [o.to_dict() for o in orders]
    })


@admin_bp.route('/orders/<int:order_id>/dispute', methods=['PUT'])
def handle_dispute(order_id):
    """处理纠纷"""
    admin, err = _require_admin()
    if err:
        return err

    order = Order.query.get(order_id)
    if not order:
        return error('订单不存在')

    data = request.get_json(silent=True) or {}
    new_status = data.get('status', '')
    if new_status not in ['completed', 'cancelled']:
        return error('无效的订单状态')

    order.status = new_status
    order.note = data.get('note', order.note or '')
    db.session.commit()
    create_operation_log(admin.id, '处理纠纷', f'处理订单 {order.id} 纠纷，结果: {new_status}', request.remote_addr)
    return success(order.to_dict(), '处理完成')
