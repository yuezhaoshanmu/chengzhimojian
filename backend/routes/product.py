# -*- coding: utf-8 -*-
"""商品货源路由 - 发布、列表、详情、更新、删除"""
import os
from flask import Blueprint, request, g
from werkzeug.utils import secure_filename
from models import db
from models.product import Product
from services.auth_service import create_operation_log
from utils.response import success, error
import config

product_bp = Blueprint('product', __name__, url_prefix='/api/products')


def _allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS


def _save_uploaded_file(file_obj):
    if not file_obj:
        return None
    filename = secure_filename(file_obj.filename)
    if not filename:
        return None
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    name, ext = os.path.splitext(filename)
    filename = f"{name}_{timestamp}{ext}"
    filepath = os.path.join(config.UPLOAD_FOLDER, filename)
    file_obj.save(filepath)
    return f"uploads/{filename}"


@product_bp.route('', methods=['POST'])
def create_product():
    """发布货源/商品"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    data = request.get_json(silent=True) or {}
    if not data.get('name'):
        return error('商品名称不能为空')

    product = Product(
        user_id=user.id,
        type=data.get('type', 'source'),
        name=data['name'],
        description=data.get('description', ''),
        price=data.get('price', 0),
        quantity=data.get('quantity', 0),
        unit=data.get('unit', '斤'),
        grade=data.get('grade', ''),
        origin=data.get('origin', ''),
        image=data.get('image', ''),
        status='pending'  # 待审核
    )
    db.session.add(product)
    db.session.commit()
    create_operation_log(user.id, '发布商品', f'发布商品: {product.name}', request.remote_addr)
    return success(product.to_dict(), '发布成功')


@product_bp.route('', methods=['GET'])
def get_products():
    """商品列表"""
    p_type = request.args.get('type', '')
    status = request.args.get('status', '')
    grade = request.args.get('grade', '')
    origin = request.args.get('origin', '')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = Product.query

    # 非管理员只能看到已审核通过的和自己的
    user = getattr(g, 'current_user', None)
    if not user or user.role != 'admin':
        query = query.filter(Product.status.in_(['approved', 'active']))
        if user:
            query = query.filter(db.or_(Product.user_id == user.id, Product.status.in_(['approved', 'active'])))

    if p_type:
        query = query.filter_by(type=p_type)
    if status:
        query = query.filter_by(status=status)
    if grade:
        query = query.filter_by(grade=grade)
    if origin:
        query = query.filter_by(origin=origin)

    total = query.count()
    products = query.order_by(Product.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [p.to_dict() for p in products]
    })


@product_bp.route('/<int:product_id>', methods=['GET'])
def get_product(product_id):
    """商品详情"""
    product = Product.query.get(product_id)
    if not product:
        return error('商品不存在')
    return success(product.to_dict())


@product_bp.route('/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    """更新商品"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    product = Product.query.get(product_id)
    if not product:
        return error('商品不存在')

    # 只能更新自己的商品(管理员除外)
    if user.role != 'admin' and product.user_id != user.id:
        return error('无权操作', 403)

    data = request.get_json(silent=True) or {}
    if 'name' in data:
        product.name = data['name']
    if 'description' in data:
        product.description = data['description']
    if 'price' in data:
        product.price = data['price']
    if 'quantity' in data:
        product.quantity = data['quantity']
    if 'unit' in data:
        product.unit = data['unit']
    if 'grade' in data:
        product.grade = data['grade']
    if 'origin' in data:
        product.origin = data['origin']
    if 'image' in data:
        product.image = data['image']
    if 'type' in data:
        product.type = data['type']

    db.session.commit()
    create_operation_log(user.id, '更新商品', f'更新商品: {product.name}', request.remote_addr)
    return success(product.to_dict(), '更新成功')


@product_bp.route('/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    """删除商品"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    product = Product.query.get(product_id)
    if not product:
        return error('商品不存在')

    if user.role != 'admin' and product.user_id != user.id:
        return error('无权操作', 403)

    product.status = 'inactive'
    db.session.commit()
    create_operation_log(user.id, '删除商品', f'删除商品: {product.name}', request.remote_addr)
    return success(None, '删除成功')
