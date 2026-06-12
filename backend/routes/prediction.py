# -*- coding: utf-8 -*-
"""预测路由 - 产量预测、价格预测、病虫害预测、滞销风险预警"""
from flask import Blueprint, g
from services.prediction_service import predict_production, predict_price, predict_pest, predict_risk
from utils.response import success, error

prediction_bp = Blueprint('prediction', __name__, url_prefix='/api/prediction')


@prediction_bp.route('/production', methods=['GET'])
def production():
    """产量预测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    result = predict_production()
    return success(result)


@prediction_bp.route('/price', methods=['GET'])
def price():
    """价格预测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    result = predict_price()
    return success(result)


@prediction_bp.route('/pest', methods=['GET'])
def pest():
    """病虫害爆发预测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    result = predict_pest()
    return success(result)


@prediction_bp.route('/risk', methods=['GET'])
def risk():
    """滞销风险预警"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    result = predict_risk()
    return success(result)
