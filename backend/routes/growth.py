# -*- coding: utf-8 -*-
"""长势预测API - 果园长势产量预测、历史记录、趋势数据"""
from datetime import datetime, timedelta
from flask import Blueprint, request, g
from models import db
from models.detect import GrowthPrediction
from models.orchard import Orchard
from utils.response import success, error

growth_bp = Blueprint('growth', __name__, url_prefix='/api/growth')


@growth_bp.route('/prediction/<int:orchard_id>', methods=['GET'])
def get_prediction(orchard_id):
    """获取果园长势产量预测（基于数据库数据）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    # 查询最新预测记录
    prediction = GrowthPrediction.query.filter_by(orchard_id=orchard_id).order_by(db.desc('created_at')).first()

    if prediction:
        result = prediction.to_dict()
        # 补充详细信息
        orchard = Orchard.query.get(orchard_id)
        result['orchard_name'] = orchard.name if orchard else None
        result['details'] = {
            'tree_health_index': round(prediction.quality_rate / 100, 2) if prediction.quality_rate else 0,
            'growth_stage': _get_growth_stage(),
            'estimated_harvest_date': (datetime.now() + timedelta(days=120)).strftime('%Y-%m-%d'),
            'risk_factors': _get_risk_factors(),
        }
    else:
        # 无数据时返回空结果
        result = {
            'orchard_id': orchard_id,
            'yield_estimate': 0,
            'quality_rate': 0,
            'maturity_cycle': None,
            'data_sources': [],
            'prediction_date': None,
            'details': None
        }

    return success(result)


@growth_bp.route('/history/<int:orchard_id>', methods=['GET'])
def get_history(orchard_id):
    """获取历史预测记录（基于数据库数据）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = GrowthPrediction.query.filter_by(orchard_id=orchard_id)
    total = query.count()
    records = query.order_by(db.desc('created_at')).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })


@growth_bp.route('/trend/<int:orchard_id>', methods=['GET'])
def get_trend(orchard_id):
    """获取长势趋势数据（基于数据库历史预测记录）"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    # 从数据库获取该果园的所有预测记录
    predictions = GrowthPrediction.query.filter_by(orchard_id=orchard_id)\
        .order_by(GrowthPrediction.prediction_date.asc()).all()

    months = []
    yield_data = []
    quality_data = []

    if predictions:
        for pred in predictions:
            if pred.prediction_date:
                months.append(pred.prediction_date.strftime('%Y-%m'))
                yield_data.append(pred.yield_estimate or 0)
                quality_data.append(pred.quality_rate or 0)

    # 如果数据不足12个月，补充未来预测月份
    now = datetime.now()
    if len(months) < 12:
        # 获取最后一个已知月份
        if months:
            last_month_str = months[-1]
            last_date = datetime.strptime(last_month_str, '%Y-%m')
        else:
            last_date = now

        # 基于已有数据的平均值做简单预测
        avg_yield = sum(yield_data) / len(yield_data) if yield_data else 0
        avg_quality = sum(quality_data) / len(quality_data) if quality_data else 0

        for i in range(len(months), 12):
            future_date = last_date + timedelta(days=30 * (i - len(months) + 1))
            months.append(future_date.strftime('%Y-%m'))
            # 产量随季节波动
            month_num = future_date.month
            if month_num in [10, 11, 12]:
                yield_factor = 1.2
            elif month_num in [1, 2, 3]:
                yield_factor = 0.7
            else:
                yield_factor = 0.9
            yield_data.append(round(avg_yield * yield_factor, 2) if avg_yield else 0)
            quality_data.append(round(avg_quality, 2) if avg_quality else 0)

    return success({
        'orchard_id': orchard_id,
        'months': months,
        'yield_trend': yield_data,
        'quality_trend': quality_data,
    })


def _get_growth_stage():
    """根据当前月份返回生长阶段"""
    month = datetime.now().month
    if month in [3, 4]:
        return '春梢萌发期'
    elif month in [5, 6]:
        return '生理落果期'
    elif month in [7, 8]:
        return '膨大期'
    elif month in [9, 10]:
        return '着色期'
    elif month in [11, 12]:
        return '成熟采收期'
    else:
        return '休眠期'


def _get_risk_factors():
    """根据当前月份返回风险因素"""
    month = datetime.now().month
    if month in [3, 4, 5]:
        return ['春雨多，溃疡病风险', '红蜘蛛高发期']
    elif month in [6, 7, 8]:
        return ['高温干旱', '日灼病风险', '锈壁虱高发']
    elif month in [9, 10]:
        return ['秋雨多，炭疽病风险', '吸果夜蛾']
    else:
        return ['低温冻害风险', '采后树势恢复']
