# -*- coding: utf-8 -*-
"""预测服务 - 产量/价格/病虫害/滞销风险预测
使用简单的统计模型(移动平均、趋势外推等)，不依赖复杂ML库
"""
import json
import random
from datetime import datetime, timedelta
from models import db
from models.detection import PestDetection
from models.product import Product
from models.order import Order
from models.prediction import Prediction


def predict_production():
    """产量预测 - 基于历史数据的移动平均与趋势外推"""
    # 获取果园面积等基础数据
    from models.orchard import Orchard
    orchards = Orchard.query.all()

    total_area = sum(o.area or 0 for o in orchards)
    total_trees = sum(o.tree_count or 0 for o in orchards)

    # 赣南脐橙平均亩产约2500-3500公斤
    avg_yield_per_mu = 3000  # 公斤/亩

    # 模拟历史产量数据（近6个月）
    now = datetime.now()
    history = []
    for i in range(5, -1, -1):
        month = now - timedelta(days=30 * i)
        # 添加季节性波动
        seasonal_factor = 1.0 + 0.15 * random.uniform(-1, 1)
        yield_val = round(total_area * avg_yield_per_mu * seasonal_factor / 1000, 2)  # 吨
        history.append({
            'month': month.strftime('%Y-%m'),
            'yield': yield_val
        })

    # 移动平均预测未来3个月
    recent_yields = [h['yield'] for h in history[-3:]]
    avg_yield = sum(recent_yields) / len(recent_yields) if recent_yields else 0

    # 简单趋势外推
    if len(recent_yields) >= 2:
        trend = (recent_yields[-1] - recent_yields[0]) / len(recent_yields)
    else:
        trend = 0

    predictions = []
    for i in range(1, 4):
        month = now + timedelta(days=30 * i)
        predicted = round(avg_yield + trend * i, 2)
        predictions.append({
            'month': month.strftime('%Y-%m'),
            'predicted_yield': max(0, predicted),
            'confidence': round(max(0.6, 0.9 - i * 0.1), 2)
        })

    result = {
        'total_area': total_area,
        'total_trees': total_trees,
        'avg_yield_per_mu': avg_yield_per_mu,
        'history': history,
        'predictions': predictions
    }

    # 保存预测记录
    _save_prediction('production', result)

    return result


def predict_price():
    """价格预测 - 基于历史数据的价格走势预测"""
    # 赣南脐橙市场参考价格
    base_price = 5.5  # 元/斤

    # 模拟历史价格数据
    now = datetime.now()
    history = []
    for i in range(11, -1, -1):
        month = now - timedelta(days=30 * i)
        # 季节性波动: 采摘季(11-12月)价格较低，其他时间较高
        month_num = month.month
        if month_num in [11, 12, 1]:
            seasonal = random.uniform(-0.8, -0.3)
        elif month_num in [2, 3, 4]:
            seasonal = random.uniform(-0.2, 0.3)
        elif month_num in [5, 6, 7]:
            seasonal = random.uniform(0.3, 0.8)
        else:
            seasonal = random.uniform(0.1, 0.5)
        price = round(base_price + seasonal, 2)
        history.append({
            'month': month.strftime('%Y-%m'),
            'price': price
        })

    # 移动平均预测
    recent_prices = [h['price'] for h in history[-3:]]
    avg_price = sum(recent_prices) / len(recent_prices) if recent_prices else base_price

    # 趋势
    if len(recent_prices) >= 2:
        trend = (recent_prices[-1] - recent_prices[0]) / len(recent_prices)
    else:
        trend = 0

    predictions = []
    for i in range(1, 4):
        month = now + timedelta(days=30 * i)
        month_num = month.month
        if month_num in [11, 12, 1]:
            seasonal_adj = -0.5
        elif month_num in [5, 6, 7]:
            seasonal_adj = 0.5
        else:
            seasonal_adj = 0.2
        predicted = round(avg_price + trend * i + seasonal_adj, 2)
        predictions.append({
            'month': month.strftime('%Y-%m'),
            'predicted_price': max(0, predicted),
            'confidence': round(max(0.6, 0.85 - i * 0.08), 2)
        })

    result = {
        'base_price': base_price,
        'history': history,
        'predictions': predictions
    }

    _save_prediction('price', result)
    return result


def predict_pest():
    """病虫害爆发预测 - 基于历史检测数据"""
    # 获取近期检测数据
    now = datetime.now()
    thirty_days_ago = now - timedelta(days=30)

    # 统计各病虫害类型的检测次数
    pest_stats = db.session.query(
        PestDetection.pest_type,
        db.func.count(PestDetection.id)
    ).filter(
        PestDetection.created_at >= thirty_days_ago,
        PestDetection.pest_type != '健康'
    ).group_by(PestDetection.pest_type).all()

    # 如果没有历史数据，使用模拟数据
    if not pest_stats:
        pest_stats = [
            ('溃疡病', 15), ('炭疽病', 12), ('红蜘蛛', 18),
            ('黄龙病', 5), ('日灼病', 8), ('缺素症', 10),
            ('锈壁虱', 7), ('柑橘木虱', 6)
        ]

    total_detections = sum(count for _, count in pest_stats)

    # 计算各病虫害风险等级
    pest_risks = []
    for pest_type, count in pest_stats:
        ratio = count / total_detections if total_detections > 0 else 0
        if ratio > 0.2:
            risk_level = '高'
        elif ratio > 0.1:
            risk_level = '中'
        else:
            risk_level = '低'

        pest_risks.append({
            'pest_type': pest_type,
            'detection_count': count,
            'ratio': round(ratio, 4),
            'risk_level': risk_level,
            'suggestion': _get_pest_suggestion(pest_type, risk_level)
        })

    # 按风险等级排序
    risk_order = {'高': 0, '中': 1, '低': 2}
    pest_risks.sort(key=lambda x: risk_order.get(x['risk_level'], 3))

    # 季节性预警
    current_month = now.month
    seasonal_warnings = _get_seasonal_warnings(current_month)

    result = {
        'total_detections': total_detections,
        'pest_risks': pest_risks,
        'seasonal_warnings': seasonal_warnings,
        'overall_risk': _calculate_overall_risk(pest_risks)
    }

    _save_prediction('pest', result)
    return result


def predict_risk():
    """滞销风险预警 - 基于供需关系分析"""
    # 获取商品数据
    active_products = Product.query.filter(
        Product.status.in_(['approved', 'active'])
    ).all()

    # 获取订单数据
    recent_orders = Order.query.filter(
        Order.created_at >= datetime.now() - timedelta(days=30)
    ).all()

    # 统计供应量
    total_supply = sum(p.quantity or 0 for p in active_products)
    avg_price = sum(p.price or 0 for p in active_products) / len(active_products) if active_products else 0

    # 统计需求量(近30天订单)
    total_demand = sum(o.quantity or 0 for o in recent_orders)
    total_transaction = sum(o.total_price or 0 for o in recent_orders)

    # 供需比
    supply_demand_ratio = total_supply / total_demand if total_demand > 0 else 999

    # 风险评估
    if supply_demand_ratio > 3:
        risk_level = '高'
        risk_desc = '供远大于求，存在严重滞销风险'
    elif supply_demand_ratio > 2:
        risk_level = '中'
        risk_desc = '供大于求，存在一定滞销风险'
    elif supply_demand_ratio > 1:
        risk_level = '低'
        risk_desc = '供需基本平衡，滞销风险较低'
    else:
        risk_level = '极低'
        risk_desc = '供不应求，无滞销风险'

    # 各品类风险分析
    category_risks = []
    product_by_grade = {}
    for p in active_products:
        grade = p.grade or '未分级'
        if grade not in product_by_grade:
            product_by_grade[grade] = {'supply': 0, 'count': 0}
        product_by_grade[grade]['supply'] += p.quantity or 0
        product_by_grade[grade]['count'] += 1

    for grade, info in product_by_grade.items():
        cat_ratio = info['supply'] / total_demand if total_demand > 0 else 999
        if cat_ratio > 3:
            cat_risk = '高'
        elif cat_ratio > 1.5:
            cat_risk = '中'
        else:
            cat_risk = '低'
        category_risks.append({
            'grade': grade,
            'supply': info['supply'],
            'product_count': info['count'],
            'risk_level': cat_risk
        })

    result = {
        'total_supply': total_supply,
        'total_demand': total_demand,
        'supply_demand_ratio': round(supply_demand_ratio, 2),
        'avg_price': round(avg_price, 2),
        'total_transaction': round(total_transaction, 2),
        'risk_level': risk_level,
        'risk_description': risk_desc,
        'category_risks': category_risks,
        'suggestions': _get_risk_suggestions(risk_level, supply_demand_ratio)
    }

    _save_prediction('risk', result)
    return result


def _get_pest_suggestion(pest_type, risk_level):
    """获取病虫害防治建议"""
    suggestions = {
        '溃疡病': '加强田间管理，及时剪除病枝，喷施铜制剂防治',
        '炭疽病': '注意排水通风，发病初期喷施咪鲜胺等药剂',
        '红蜘蛛': '释放捕食螨进行生物防治，必要时喷施阿维菌素',
        '黄龙病': '及时砍除病树，防治柑橘木虱传播',
        '日灼病': '合理修剪，果实套袋或涂白保护',
        '缺素症': '根据缺素类型补充相应微量元素肥料',
        '锈壁虱': '喷施阿维菌素或螺螨酯防治',
        '柑橘木虱': '喷施吡虫啉等药剂，及时清除病树',
        '疮痂病': '春梢萌发期喷施波尔多液预防',
        '黑斑病': '采后及时处理，喷施代森锰锌防治',
        '蚜虫': '喷施吡虫啉或啶虫脒防治',
        '介壳虫': '若虫期喷施毒死蜱或矿物油防治',
        '潜叶蛾': '抹除零星嫩梢，喷施阿维菌素防治',
        '树脂病': '刮除病组织，涂抹杀菌剂保护',
        '脚腐病': '改善排水条件，刮除病斑涂药'
    }
    base = suggestions.get(pest_type, '请咨询当地农技专家')
    if risk_level == '高':
        return f'⚠️ 紧急: {base}，建议立即采取防治措施'
    elif risk_level == '中':
        return f'⚡ 注意: {base}，建议近期安排防治'
    return base


def _get_seasonal_warnings(month):
    """获取季节性预警"""
    warnings = []
    if month in [3, 4, 5]:
        warnings.append('春季高发期: 注意红蜘蛛、蚜虫、疮痂病防治')
    if month in [6, 7, 8]:
        warnings.append('夏季高发期: 注意溃疡病、日灼病、锈壁虱防治')
    if month in [9, 10, 11]:
        warnings.append('秋季高发期: 注意炭疽病、红蜘蛛、潜叶蛾防治')
    if month in [12, 1, 2]:
        warnings.append('冬季: 注意防冻害，做好清园工作')
    if month in [4, 5, 6]:
        warnings.append('柑橘木虱活跃期: 注意黄龙病传播防控')
    return warnings


def _calculate_overall_risk(pest_risks):
    """计算综合风险等级"""
    high_count = sum(1 for r in pest_risks if r['risk_level'] == '高')
    mid_count = sum(1 for r in pest_risks if r['risk_level'] == '中')
    if high_count >= 2:
        return '高风险'
    elif high_count >= 1 or mid_count >= 3:
        return '中风险'
    elif mid_count >= 1:
        return '低风险'
    return '安全'


def _get_risk_suggestions(risk_level, ratio):
    """获取滞销风险应对建议"""
    suggestions = []
    if risk_level == '高':
        suggestions.append('建议适当降低售价，加快出货速度')
        suggestions.append('拓展线上销售渠道，如电商平台、直播带货')
        suggestions.append('联系加工企业，将鲜果加工为橙汁、橙酱等产品')
        suggestions.append('申请农产品冷链仓储，延长销售期')
    elif risk_level == '中':
        suggestions.append('关注市场行情，灵活调整定价策略')
        suggestions.append('加强品牌宣传，提升产品附加值')
        suggestions.append('开发礼盒装等差异化产品')
    else:
        suggestions.append('当前供需平衡，维持现有经营策略')
        suggestions.append('持续关注市场动态，做好风险预案')
    return suggestions


def _save_prediction(pred_type, data):
    """保存预测记录"""
    record = Prediction(
        type=pred_type,
        data=json.dumps(data, ensure_ascii=False),
        period=datetime.now().strftime('%Y-%m')
    )
    db.session.add(record)
    db.session.commit()
