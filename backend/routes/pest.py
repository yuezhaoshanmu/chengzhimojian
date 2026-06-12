# -*- coding: utf-8 -*-
"""病虫害知识库路由 - CRUD、统计、区域分布、趋势、知识库管理"""
from flask import Blueprint, request, g
from models import db
from models.detection import PestDetection
from models.pest_knowledge import PestKnowledge
from services.auth_service import create_operation_log
from utils.response import success, error

pest_bp = Blueprint('pest', __name__, url_prefix='/api/pest')


@pest_bp.route('/knowledge', methods=['GET'])
def get_knowledge_list():
    """知识库列表"""
    keyword = request.args.get('keyword', '')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    query = PestKnowledge.query.filter_by(status='active')
    if keyword:
        query = query.filter(
            db.or_(
                PestKnowledge.name.contains(keyword),
                PestKnowledge.symptoms.contains(keyword)
            )
        )

    total = query.count()
    records = query.order_by(PestKnowledge.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })


@pest_bp.route('/knowledge', methods=['POST'])
def add_knowledge():
    """新增知识(管理员)"""
    user = getattr(g, 'current_user', None)
    if not user or user.role != 'admin':
        return error('权限不足', 403)

    data = request.get_json(silent=True) or {}
    if not data.get('name'):
        return error('病虫害名称不能为空')

    knowledge = PestKnowledge(
        name=data['name'],
        symptoms=data.get('symptoms', ''),
        season=data.get('season', ''),
        prevention=data.get('prevention', ''),
        reference_image=data.get('reference_image', ''),
        status=data.get('status', 'active')
    )
    db.session.add(knowledge)
    db.session.commit()
    create_operation_log(user.id, '新增知识', f'新增病虫害知识: {knowledge.name}', request.remote_addr)
    return success(knowledge.to_dict(), '添加成功')


@pest_bp.route('/knowledge/<int:knowledge_id>', methods=['PUT'])
def update_knowledge(knowledge_id):
    """编辑知识(管理员)"""
    user = getattr(g, 'current_user', None)
    if not user or user.role != 'admin':
        return error('权限不足', 403)

    knowledge = PestKnowledge.query.get(knowledge_id)
    if not knowledge:
        return error('知识不存在')

    data = request.get_json(silent=True) or {}
    if 'name' in data:
        knowledge.name = data['name']
    if 'symptoms' in data:
        knowledge.symptoms = data['symptoms']
    if 'season' in data:
        knowledge.season = data['season']
    if 'prevention' in data:
        knowledge.prevention = data['prevention']
    if 'reference_image' in data:
        knowledge.reference_image = data['reference_image']
    if 'status' in data:
        knowledge.status = data['status']

    db.session.commit()
    create_operation_log(user.id, '编辑知识', f'编辑病虫害知识: {knowledge.name}', request.remote_addr)
    return success(knowledge.to_dict(), '更新成功')


@pest_bp.route('/knowledge/<int:knowledge_id>', methods=['DELETE'])
def delete_knowledge(knowledge_id):
    """删除知识(管理员) - 软删除"""
    user = getattr(g, 'current_user', None)
    if not user or user.role != 'admin':
        return error('权限不足', 403)

    knowledge = PestKnowledge.query.get(knowledge_id)
    if not knowledge:
        return error('知识不存在')

    knowledge.status = 'inactive'
    db.session.commit()
    create_operation_log(user.id, '删除知识', f'删除病虫害知识: {knowledge.name}', request.remote_addr)
    return success(None, '删除成功')


@pest_bp.route('/statistics', methods=['GET'])
def statistics():
    """病虫害统计 - 病种分布、区域分布"""
    # 病种分布
    pest_type_stats = db.session.query(
        PestDetection.pest_type,
        db.func.count(PestDetection.id)
    ).filter(
        PestDetection.pest_type != '健康'
    ).group_by(PestDetection.pest_type).all()

    type_distribution = []
    for pest_type, count in pest_type_stats:
        type_distribution.append({
            'pest_type': pest_type,
            'count': count
        })

    # 按果园统计(区域分布)
    orchard_stats = db.session.query(
        PestDetection.orchard_id,
        db.func.count(PestDetection.id)
    ).filter(
        PestDetection.pest_type != '健康',
        PestDetection.orchard_id.isnot(None)
    ).group_by(PestDetection.orchard_id).all()

    from models.orchard import Orchard
    area_distribution = []
    for orchard_id, count in orchard_stats:
        orchard = Orchard.query.get(orchard_id)
        area_distribution.append({
            'orchard_id': orchard_id,
            'orchard_name': orchard.name if orchard else '未知',
            'address': orchard.address if orchard else '未知',
            'count': count
        })

    # 异常统计
    anomalous_count = PestDetection.query.filter_by(is_anomalous=True).count()
    total_count = PestDetection.query.filter(PestDetection.pest_type != '健康').count()

    return success({
        'type_distribution': type_distribution,
        'area_distribution': area_distribution,
        'anomalous_count': anomalous_count,
        'total_count': total_count,
        'anomalous_rate': round(anomalous_count / total_count * 100, 2) if total_count > 0 else 0
    })


@pest_bp.route('/distribution', methods=['GET'])
def distribution():
    """病虫害区域分布数据"""
    # 按果园地址统计
    from models.orchard import Orchard
    orchards = Orchard.query.all()

    distribution_data = []
    for orchard in orchards:
        pest_count = PestDetection.query.filter(
            PestDetection.orchard_id == orchard.id,
            PestDetection.pest_type != '健康'
        ).count()

        # 按病虫害类型统计
        type_stats = db.session.query(
            PestDetection.pest_type,
            db.func.count(PestDetection.id)
        ).filter(
            PestDetection.orchard_id == orchard.id,
            PestDetection.pest_type != '健康'
        ).group_by(PestDetection.pest_type).all()

        distribution_data.append({
            'orchard_id': orchard.id,
            'orchard_name': orchard.name,
            'address': orchard.address,
            'location': orchard.location,
            'total_pest_count': pest_count,
            'type_breakdown': [{'type': t, 'count': c} for t, c in type_stats]
        })

    return success(distribution_data)


@pest_bp.route('/trend', methods=['GET'])
def trend():
    """病虫害趋势数据（按月统计病害趋势）"""
    from datetime import datetime, timedelta

    # 近12个月趋势
    now = datetime.now()
    monthly_trend = []
    for i in range(11, -1, -1):
        month_start = (now - timedelta(days=30 * i)).replace(day=1, hour=0, minute=0, second=0)
        if i > 0:
            month_end = (now - timedelta(days=30 * (i - 1))).replace(day=1, hour=0, minute=0, second=0)
        else:
            month_end = now

        count = PestDetection.query.filter(
            PestDetection.created_at.between(month_start, month_end),
            PestDetection.pest_type != '健康'
        ).count()

        # 按类型统计
        type_stats = db.session.query(
            PestDetection.pest_type,
            db.func.count(PestDetection.id)
        ).filter(
            PestDetection.created_at.between(month_start, month_end),
            PestDetection.pest_type != '健康'
        ).group_by(PestDetection.pest_type).all()

        monthly_trend.append({
            'month': month_start.strftime('%Y-%m'),
            'total_count': count,
            'type_breakdown': [{'pest_type': t, 'count': c} for t, c in type_stats]
        })

    return success(monthly_trend)


@pest_bp.route('/region-stats', methods=['GET'])
def region_stats():
    """区域分布统计（按县区汇总病害数据）"""
    from models.orchard import Orchard

    # 从果园地址中提取县区信息，按县区汇总
    orchards = Orchard.query.all()

    # 按果园统计病害
    region_data = {}
    for orchard in orchards:
        # 从地址中提取县区名
        address = orchard.address or ''
        region_name = _extract_region(address)

        pest_count = PestDetection.query.filter(
            PestDetection.orchard_id == orchard.id,
            PestDetection.pest_type != '健康'
        ).count()

        # 按病害类型统计
        type_stats = db.session.query(
            PestDetection.pest_type,
            db.func.count(PestDetection.id)
        ).filter(
            PestDetection.orchard_id == orchard.id,
            PestDetection.pest_type != '健康'
        ).group_by(PestDetection.pest_type).all()

        if region_name not in region_data:
            region_data[region_name] = {
                'region': region_name,
                'total_count': 0,
                'orchard_count': 0,
                'type_breakdown': {}
            }

        region_data[region_name]['total_count'] += pest_count
        region_data[region_name]['orchard_count'] += 1

        for pest_type, cnt in type_stats:
            if pest_type in region_data[region_name]['type_breakdown']:
                region_data[region_name]['type_breakdown'][pest_type] += cnt
            else:
                region_data[region_name]['type_breakdown'][pest_type] = cnt

    # 转换为列表格式
    result = []
    for region_name, data in region_data.items():
        type_list = [{'pest_type': k, 'count': v} for k, v in data['type_breakdown'].items()]
        type_list.sort(key=lambda x: x['count'], reverse=True)
        result.append({
            'region': region_name,
            'total_count': data['total_count'],
            'orchard_count': data['orchard_count'],
            'type_breakdown': type_list
        })

    # 按总病害数排序
    result.sort(key=lambda x: x['total_count'], reverse=True)

    return success(result)


@pest_bp.route('/season-analysis', methods=['GET'])
def season_analysis():
    """季节病虫害风险分析 - 从知识库季节数据聚合"""
    knowledge_list = PestKnowledge.query.filter_by(status='active').all()

    # 四个季节的定义
    seasons = {
        '春季 (3-5月)': {'keywords': ['春', '3', '4', '5'], 'pests': [], 'name': '春季 (3-5月)', 'color': '#E6A23C'},
        '夏季 (6-8月)': {'keywords': ['夏', '6', '7', '8'], 'pests': [], 'name': '夏季 (6-8月)', 'color': '#F56C6C'},
        '秋季 (9-11月)': {'keywords': ['秋', '9', '10', '11'], 'pests': [], 'name': '秋季 (9-11月)', 'color': '#E6A23C'},
        '冬季 (12-2月)': {'keywords': ['冬', '12', '1', '2'], 'pests': [], 'name': '冬季 (12-2月)', 'color': '#67C23A'},
    }

    for k in knowledge_list:
        season_text = k.season or ''
        for season_key, season_info in seasons.items():
            for kw in season_info['keywords']:
                if kw in season_text:
                    if k.name not in season_info['pests']:
                        season_info['pests'].append(k.name)
                    break

    # 构建返回数据
    result = []
    for season_key, season_info in seasons.items():
        count = len(season_info['pests'])
        if count >= 5:
            level = '高风险'
        elif count >= 3:
            level = '中风险'
        elif count >= 1:
            level = '低风险'
        else:
            level = '无风险'

        pests_str = '、'.join(season_info['pests'][:3])
        if count > 3:
            pests_str += f'等{count}种'

        result.append({
            'name': season_info['name'],
            'pests': pests_str or '暂无数据',
            'level': level,
            'color': season_info['color'],
            'pest_count': count,
            'pest_list': season_info['pests']
        })

    return success(result)


def _extract_region(address):
    """从地址中提取县区名称"""
    import re
    # 先匹配"XX县"、"XX区"，再匹配"XX市"（排除省级）
    match = re.search(r'([\u4e00-\u9fa5]{2,6}(?:县|区))', address)
    if match:
        return match.group(1)
    # 匹配县级市（如瑞金市）
    match = re.search(r'([\u4e00-\u9fa5]{2,4}市)', address)
    if match:
        city = match.group(1)
        # 排除地级市"赣州市"
        if city != '赣州市':
            return city
    return '赣州市'
