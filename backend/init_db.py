# -*- coding: utf-8 -*-
"""数据库初始化脚本 - 创建表、插入管理员账号和示例数据"""
import os
import sys
import json
import random
from datetime import datetime, timedelta

# 确保项目根目录在sys.path中
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from models import db
from models.user import User
from models.orchard import Orchard
from models.detection import PestDetection, QualityDetection
from models.pest_knowledge import PestKnowledge
from models.product import Product
from models.order import Order
from models.prediction import Prediction
from models.config import SystemConfig
from models.log import OperationLog
from models.detect import DetectionRecord, AlertRecord, MonitorDevice, GrowthPrediction
from models.maintenance import Device, WorkOrder, InspectionRecord, DeviceMaintenance
from werkzeug.security import generate_password_hash


def create_admin():
    """创建管理员账号"""
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            real_name='系统管理员',
            phone='13800000000',
            status='active'
        )
        db.session.add(admin)
        db.session.commit()
        print('✅ 管理员账号创建成功: admin / admin123')
    else:
        print('ℹ️ 管理员账号已存在')
    return admin


def create_farmers():
    """创建农户示例数据"""
    farmers_data = [
        {'username': 'farmer_zhang', 'real_name': '张明华', 'phone': '13912345678', 'address': '江西省赣州市信丰县嘉定镇'},
        {'username': 'farmer_li', 'real_name': '李建国', 'phone': '13823456789', 'address': '江西省赣州市安远县欣山镇'},
        {'username': 'farmer_wang', 'real_name': '王秀英', 'phone': '13734567890', 'address': '江西省赣州市寻乌县长宁镇'},
        {'username': 'farmer_liu', 'real_name': '刘大伟', 'phone': '13645678901', 'address': '江西省赣州市瑞金市象湖镇'},
        {'username': 'farmer_chen', 'real_name': '陈志强', 'phone': '13556789012', 'address': '江西省赣州市宁都县梅江镇'},
        {'username': 'farmer_zhao', 'real_name': '赵小红', 'phone': '13467890123', 'address': '江西省赣州市于都县贡江镇'},
        {'username': 'farmer_sun', 'real_name': '孙国平', 'phone': '13378901234', 'address': '江西省赣州市兴国县潋江镇'},
        {'username': 'farmer_huang', 'real_name': '黄丽芳', 'phone': '13289012345', 'address': '江西省赣州市会昌县文武坝镇'},
    ]

    farmers = []
    for data in farmers_data:
        if not User.query.filter_by(username=data['username']).first():
            farmer = User(
                username=data['username'],
                password_hash=generate_password_hash('123456'),
                role='farmer',
                real_name=data['real_name'],
                phone=data['phone'],
                status='active'
            )
            db.session.add(farmer)
            farmers.append(farmer)
    db.session.commit()
    print(f'✅ 创建 {len(farmers)} 个农户账号')
    return User.query.filter_by(role='farmer').all()


def create_buyers():
    """创建收购商示例数据"""
    buyers_data = [
        {'username': 'buyer_wu', 'real_name': '吴海涛', 'phone': '13190123456', 'company': '赣州果品贸易公司'},
        {'username': 'buyer_zheng', 'real_name': '郑美玲', 'phone': '13001234567', 'company': '江西鲜果供应链'},
        {'username': 'buyer_feng', 'real_name': '冯国栋', 'phone': '15912345678', 'company': '华南果业集团'},
        {'username': 'buyer_xu', 'real_name': '徐建华', 'phone': '15823456789', 'company': '赣南果品批发市场'},
    ]

    for data in buyers_data:
        if not User.query.filter_by(username=data['username']).first():
            buyer = User(
                username=data['username'],
                password_hash=generate_password_hash('123456'),
                role='buyer',
                real_name=data['real_name'],
                phone=data['phone'],
                status='active'
            )
            db.session.add(buyer)
    db.session.commit()
    print(f'✅ 创建收购商账号')
    return User.query.filter_by(role='buyer').all()


def create_merchants():
    """创建商家示例数据"""
    merchants_data = [
        {'username': 'merchant_he', 'real_name': '何晓东', 'phone': '15734567890', 'shop': '橙心橙意旗舰店'},
        {'username': 'merchant_luo', 'real_name': '罗芳芳', 'phone': '15645678901', 'shop': '赣南优果专卖店'},
        {'username': 'merchant_deng', 'real_name': '邓伟明', 'phone': '15556789012', 'shop': '果鲜生电商'},
    ]

    for data in merchants_data:
        if not User.query.filter_by(username=data['username']).first():
            merchant = User(
                username=data['username'],
                password_hash=generate_password_hash('123456'),
                role='merchant',
                real_name=data['real_name'],
                phone=data['phone'],
                status='active'
            )
            db.session.add(merchant)
    db.session.commit()
    print(f'✅ 创建商家账号')
    return User.query.filter_by(role='merchant').all()


def create_techs():
    """创建技术运维人员示例数据"""
    techs_data = [
        {'username': 'tech_wang', 'real_name': '王工', 'phone': '15111111111'},
        {'username': 'tech_li', 'real_name': '李工', 'phone': '15222222222'},
        {'username': 'tech_zhang', 'real_name': '张工', 'phone': '15333333333'},
    ]

    for data in techs_data:
        if not User.query.filter_by(username=data['username']).first():
            tech = User(
                username=data['username'],
                password_hash=generate_password_hash('123456'),
                role='tech',
                real_name=data['real_name'],
                phone=data['phone'],
                status='active'
            )
            db.session.add(tech)
    db.session.commit()
    print(f'✅ 创建技术运维账号')
    return User.query.filter_by(role='tech').all()


def create_orchards(farmers):
    """创建果园示例数据"""
    orchards_data = [
        {'name': '金橙果园', 'area': 50, 'tree_count': 2500, 'address': '江西省赣州市信丰县嘉定镇水北村', 'location': '114.93,25.39'},
        {'name': '绿源果园', 'area': 35, 'tree_count': 1800, 'address': '江西省赣州市安远县欣山镇古田村', 'location': '115.39,25.14'},
        {'name': '丰产果园', 'area': 80, 'tree_count': 4000, 'address': '江西省赣州市寻乌县长宁镇三二五村', 'location': '115.65,24.95'},
        {'name': '阳光果园', 'area': 25, 'tree_count': 1200, 'address': '江西省赣州市瑞金市象湖镇金星村', 'location': '116.03,25.89'},
        {'name': '红土地果园', 'area': 60, 'tree_count': 3000, 'address': '江西省赣州市宁都县梅江镇土围村', 'location': '116.01,26.47'},
        {'name': '锦绣果园', 'area': 45, 'tree_count': 2200, 'address': '江西省赣州市于都县贡江镇楂林村', 'location': '115.41,25.95'},
        {'name': '丰收果园', 'area': 70, 'tree_count': 3500, 'address': '江西省赣州市兴国县潋江镇坝南村', 'location': '115.36,26.31'},
        {'name': '甜蜜果园', 'area': 30, 'tree_count': 1500, 'address': '江西省赣州市会昌县文武坝镇林岗村', 'location': '115.79,25.58'},
        {'name': '春华果园', 'area': 55, 'tree_count': 2800, 'address': '江西省赣州市信丰县大塘埠镇', 'location': '114.88,25.33'},
        {'name': '秋实果园', 'area': 40, 'tree_count': 2000, 'address': '江西省赣州市安远县版石镇', 'location': '115.32,25.21'},
    ]

    orchards = []
    for i, data in enumerate(orchards_data):
        if not Orchard.query.filter_by(name=data['name']).first():
            farmer = farmers[i % len(farmers)]
            orchard = Orchard(
                user_id=farmer.id,
                name=data['name'],
                area=data['area'],
                tree_count=data['tree_count'],
                address=data['address'],
                location=data['location']
            )
            db.session.add(orchard)
            orchards.append(orchard)
    db.session.commit()
    print(f'✅ 创建 {len(orchards)} 个果园')
    return Orchard.query.all()


def create_pest_detections(farmers, orchards):
    """创建病虫害检测记录（50条，覆盖更多病害类型和地区）"""
    pest_types_pool = [
        ('溃疡病', 0.92), ('炭疽病', 0.88), ('红蜘蛛', 0.85),
        ('黄龙病', 0.78), ('日灼病', 0.82), ('缺素症', 0.75),
        ('锈壁虱', 0.87), ('柑橘木虱', 0.80), ('疮痂病', 0.83),
        ('黑斑病', 0.79), ('蚜虫', 0.86), ('介壳虫', 0.81),
        ('潜叶蛾', 0.84), ('脚腐病', 0.76), ('树脂病', 0.77),
        ('健康', 0.95), ('健康', 0.93), ('健康', 0.96),
    ]

    count = 0
    now = datetime.now()
    for i in range(50):
        pest_type, base_conf = random.choice(pest_types_pool)
        # 给置信度加一些随机波动
        conf = min(1.0, max(0.5, base_conf + random.uniform(-0.08, 0.08)))
        conf = round(conf, 4)
        farmer = farmers[i % len(farmers)]
        orchard = orchards[i % len(orchards)]
        days_ago = random.randint(0, 90)
        created = now - timedelta(days=days_ago)

        bbox = json.dumps([round(random.uniform(0.05, 0.3), 4),
                          round(random.uniform(0.05, 0.3), 4),
                          round(random.uniform(0.5, 0.9), 4),
                          round(random.uniform(0.5, 0.9), 4)]) if pest_type != '健康' else json.dumps([])

        detection = PestDetection(
            user_id=farmer.id,
            orchard_id=orchard.id,
            image_path=f'uploads/pest_sample_{i+1}.jpg',
            pest_type=pest_type,
            confidence=conf,
            bbox=bbox,
            is_anomalous=(pest_type != '健康' and conf > 0.85),
            created_at=created
        )
        db.session.add(detection)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条病虫害检测记录')


def create_quality_detections(farmers, orchards):
    """创建品质检测记录（含果型大小和甜度数据）"""
    grades = ['优等', '中等', '次果']
    grade_weights = [0.4, 0.45, 0.15]
    fruit_sizes = ['大果', '中果', '小果']
    fruit_size_weights = [0.3, 0.5, 0.2]

    count = 0
    now = datetime.now()
    for i in range(30):
        farmer = farmers[i % len(farmers)]
        orchard = orchards[i % len(orchards)]
        days_ago = random.randint(0, 90)
        created = now - timedelta(days=days_ago)

        grade = random.choices(grades, weights=grade_weights, k=1)[0]
        fruit_size = random.choices(fruit_sizes, weights=fruit_size_weights, k=1)[0]

        if grade == '优等':
            completeness = round(random.uniform(0.88, 1.0), 4)
            roundness = round(random.uniform(0.85, 1.0), 4)
            defect_ratio = round(random.uniform(0.0, 0.05), 4)
            color_saturation = round(random.uniform(0.85, 1.0), 4)
            size_score = round(random.uniform(0.8, 1.0), 4)
            sweetness = round(random.uniform(12.0, 16.0), 1)
        elif grade == '中等':
            completeness = round(random.uniform(0.7, 0.9), 4)
            roundness = round(random.uniform(0.65, 0.85), 4)
            defect_ratio = round(random.uniform(0.05, 0.2), 4)
            color_saturation = round(random.uniform(0.6, 0.85), 4)
            size_score = round(random.uniform(0.5, 0.8), 4)
            sweetness = round(random.uniform(10.0, 13.0), 1)
        else:
            completeness = round(random.uniform(0.5, 0.7), 4)
            roundness = round(random.uniform(0.4, 0.65), 4)
            defect_ratio = round(random.uniform(0.2, 0.5), 4)
            color_saturation = round(random.uniform(0.3, 0.6), 4)
            size_score = round(random.uniform(0.3, 0.5), 4)
            sweetness = round(random.uniform(8.0, 11.0), 1)

        # 根据果型大小微调甜度
        if fruit_size == '大果':
            sweetness = round(sweetness + random.uniform(-0.5, 0.5), 1)
        elif fruit_size == '小果':
            sweetness = round(sweetness + random.uniform(0.5, 1.5), 1)

        detection = QualityDetection(
            user_id=farmer.id,
            orchard_id=orchard.id,
            image_path=f'uploads/quality_sample_{i+1}.jpg',
            grade=grade,
            completeness=completeness,
            roundness=roundness,
            defect_ratio=defect_ratio,
            color_saturation=color_saturation,
            size_score=size_score,
            fruit_size=fruit_size,
            sweetness=sweetness,
            created_at=created
        )
        db.session.add(detection)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条品质检测记录')


def create_pest_knowledge():
    """创建病虫害知识库"""
    knowledge_data = [
        {
            'name': '柑橘溃疡病',
            'symptoms': '叶片初期出现针头大小的黄色油渍状小斑点，后扩大成近圆形病斑，病斑隆起，木栓化，中央凹陷破裂呈火山口状，周围有黄色晕环。果实病斑与叶片相似，但火山口状更为明显。',
            'season': '春梢期(3-5月)、夏梢期(6-8月)、秋梢期(9-10月)',
            'prevention': '1.加强检疫，严禁从疫区调入苗木；2.及时剪除病枝病叶，集中烧毁；3.新梢抽发期喷施0.5%波尔多液或72%农用链霉素可湿性粉剂2500倍液；4.合理施肥，增强树势。'
        },
        {
            'name': '柑橘炭疽病',
            'symptoms': '叶片受害后出现黄褐色至黑褐色不规则病斑，边缘色深，后期病斑上散生黑色小点。果实受害多从蒂部开始，病斑茶褐色至黑褐色，稍凹陷，果肉变黑腐烂。',
            'season': '高温多雨季节(5-9月)',
            'prevention': '1.加强栽培管理，增施有机肥；2.及时排水，改善通风透光条件；3.发病初期喷施25%咪鲜胺乳油1500倍液或80%代森锰锌可湿性粉剂600倍液；4.采前7-10天喷药预防。'
        },
        {
            'name': '柑橘红蜘蛛',
            'symptoms': '以成螨和若螨群集在叶片、果实上吸食汁液。叶片受害后呈现灰白色失绿斑点，严重时叶片枯黄脱落。果实受害后果皮粗糙，色淡，影响品质和产量。',
            'season': '春季3-5月和秋季9-11月为高峰期',
            'prevention': '1.释放捕食螨(如胡瓜钝绥螨)进行生物防治；2.冬季清园喷施1-2度石硫合剂；3.发生期喷施1.8%阿维菌素乳油3000倍液或15%哒螨灵乳油2000倍液；4.避免频繁使用广谱性杀虫剂。'
        },
        {
            'name': '柑橘黄龙病',
            'symptoms': '初期病树部分新梢叶片黄化，呈斑驳状黄化，即叶片基部和边缘黄化，中间保留绿色。后期全株黄化，叶片变小，果实小而畸形，着色不均匀(红鼻子果)，味酸。',
            'season': '全年均可发病，以秋梢期最为明显',
            'prevention': '1.严格检疫，种植无病毒苗木；2.及时砍除病树，消除传染源；3.防治柑橘木虱(传播媒介)，新梢期喷施10%吡虫啉可湿性粉剂2000倍液；4.加强栽培管理，增强树势。'
        },
        {
            'name': '柑橘日灼病',
            'symptoms': '果实向阳面出现黄褐色至黑褐色凹陷病斑，果皮变硬，果肉干枯。严重时果实大面积灼伤，失去商品价值。多发生在树冠外围向阳面的果实上。',
            'season': '高温强光季节(7-9月)',
            'prevention': '1.合理修剪，适当留枝叶遮蔽果实；2.果实套袋保护；3.高温期喷施2%石灰乳或白涂剂涂白；4.间作或覆盖减少地面反射光。'
        },
        {
            'name': '柑橘缺素症',
            'symptoms': '缺氮：叶片均匀黄化，新梢短细；缺磷：老叶暗绿色，新梢生长缓慢；缺钾：老叶叶尖黄化，果小皮薄；缺锌：新叶小而窄，脉间黄化；缺铁：新叶叶脉绿色而脉间黄化；缺硼：幼果脱落，果面有褐色斑。',
            'season': '全年均可发生，以生长季节最为明显',
            'prevention': '1.缺锌：喷施0.2%硫酸锌+0.1%石灰；2.缺铁：喷施0.2%硫酸亚铁或施用螯合铁；3.缺硼：花期喷施0.1%硼砂溶液；4.缺钾：追施硫酸钾或草木灰；5.增施有机肥，改良土壤。'
        },
        {
            'name': '柑橘锈壁虱',
            'symptoms': '果实受害后表皮变为黑褐色或铜绿色，粗糙无光泽，俗称"黑皮果"或"铜皮果"。叶片受害后背面变为锈褐色，严重时大量落叶。影响果实外观和品质。',
            'season': '6-9月为危害高峰期',
            'prevention': '1.冬季清园喷施1-2度石硫合剂；2.6-7月开始喷药防治，使用1.8%阿维菌素乳油3000倍液或73%克螨特乳油2000倍液；3.保护利用食螨瓢虫等天敌；4.定期检查，及时防治。'
        },
        {
            'name': '柑橘木虱',
            'symptoms': '成虫和若虫群集在嫩梢上吸食汁液，导致嫩梢萎缩、扭曲。更为严重的是木虱是黄龙病的传播媒介，带菌木虱在吸食汁液时将黄龙病菌传播给健康树。',
            'season': '春梢期(3-4月)和秋梢期(8-9月)为发生高峰',
            'prevention': '1.统一放梢，抹除零星嫩梢；2.新梢抽发期喷施10%吡虫啉可湿性粉剂2000倍液或25%噻虫嗪水分散粒剂3000倍液；3.冬季清园减少越冬虫源；4.种植防护林，减少木虱迁入。'
        },
        {
            'name': '柑橘疮痂病',
            'symptoms': '叶片受害初期出现油渍状小斑点，后变为蜡黄色至黄褐色，病斑隆起呈圆锥状疮痂，一面凸起另一面凹陷。果实受害后果面出现瘤状突起，果面粗糙，果实畸形。',
            'season': '春梢期(3-5月)和幼果期(4-6月)',
            'prevention': '1.春梢萌发期(芽长2-3mm)喷施0.5%波尔多液；2.花落2/3时再喷一次；3.及时剪除病枝病叶；4.加强肥水管理，增强树势。'
        },
        {
            'name': '柑橘黑斑病',
            'symptoms': '果实受害初期出现红褐色小点，后扩大为黑褐色圆形病斑，中央灰白色，散生黑色小点。严重时病斑连片，果实腐烂。叶片也可受害，症状与果实相似。',
            'season': '果实膨大期至成熟期(6-10月)',
            'prevention': '1.冬季清园，清除病果病叶；2.落花后开始喷药，每隔15天一次，连喷3-4次；3.使用80%代森锰锌可湿性粉剂600倍液或10%苯醚甲环唑水分散粒剂2000倍液；4.采后及时处理。'
        },
        {
            'name': '柑橘蚜虫',
            'symptoms': '成虫和若虫群集在嫩梢、嫩叶上吸食汁液，导致叶片卷曲、皱缩，新梢生长受阻。蚜虫分泌的蜜露诱发煤烟病，影响光合作用。还可传播柑橘衰退病毒。',
            'season': '春梢期(3-5月)和秋梢期(9-10月)',
            'prevention': '1.保护利用瓢虫、草蛉等天敌；2.新梢期喷施10%吡虫啉可湿性粉剂2000倍液或3%啶虫脒乳油2000倍液；3.黄板诱杀有翅蚜；4.合理修剪，改善通风条件。'
        },
        {
            'name': '柑橘介壳虫',
            'symptoms': '以雌成虫和若虫固定在枝干、叶片和果实上吸食汁液，造成树势衰退，枝叶枯黄。分泌蜜露诱发煤烟病，影响果实外观。常见有矢尖蚧、褐圆蚧、红蜡蚧等。',
            'season': '5-6月和7-8月为若虫孵化高峰期',
            'prevention': '1.若虫孵化期(5-6月)喷施40%速扑杀乳油1500倍液或25%噻嗪酮可湿性粉剂1000倍液；2.冬季清园喷施石硫合剂；3.保护利用寄生蜂等天敌；4.合理修剪，改善通风透光条件。'
        },
        {
            'name': '柑橘潜叶蛾',
            'symptoms': '幼虫潜入嫩叶表皮下取食叶肉，形成弯曲的白色隧道，被害叶片卷曲、硬化，严重影响光合作用。秋梢受害最重，还可诱发溃疡病。',
            'season': '夏梢期(6-7月)和秋梢期(8-9月)',
            'prevention': '1.抹除零星嫩梢，统一放梢；2.新梢萌发5mm时开始喷药，每隔7天一次，连喷2-3次；3.使用1.8%阿维菌素乳油3000倍液或5%抑太保乳油1500倍液；4.冬季清园减少越冬虫源。'
        },
        {
            'name': '柑橘树脂病',
            'symptoms': '枝干受害后出现流胶，病部皮层变褐坏死，有腥臭味。叶片受害出现砂皮症状(黑褐色硬质小点)。果实受害出现蒂腐症状，从果蒂开始腐烂。',
            'season': '春雨期(3-5月)和秋雨期(9-10月)',
            'prevention': '1.刮除病组织，涂抹50%多菌灵可湿性粉剂100倍液；2.春梢萌发期喷施0.5%波尔多液预防；3.加强栽培管理，防冻防伤；4.采后24小时内用药剂处理果蒂。'
        },
        {
            'name': '柑橘脚腐病',
            'symptoms': '主要危害根颈部，病部皮层变褐腐烂，有酒糟味，流出褐色胶液。严重时病斑环绕树干，导致全树死亡。潮湿条件下发病严重。',
            'season': '高温多雨季节(5-9月)',
            'prevention': '1.选用抗病砧木(如枳壳)；2.刮除病斑，涂抹1:1:10波尔多液或50%多菌灵可湿性粉剂100倍液；3.改善排水条件，避免根颈积水；4.嫁接口露出地面。'
        }
    ]

    count = 0
    for data in knowledge_data:
        if not PestKnowledge.query.filter_by(name=data['name']).first():
            knowledge = PestKnowledge(
                name=data['name'],
                symptoms=data['symptoms'],
                season=data['season'],
                prevention=data['prevention'],
                reference_image=f'uploads/pest_ref_{count+1}.jpg',
                status='active'
            )
            db.session.add(knowledge)
            count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条病虫害知识')


def create_products(farmers, merchants):
    """创建商品货源"""
    import os
    products_dir = os.path.join(app.config.get('UPLOAD_FOLDER', 'uploads'), 'products')
    os.makedirs(products_dir, exist_ok=True)

    # 每个商品使用独立图片，避免重复
    source_images = [
        'uploads/products/source1.jpg',
        'uploads/products/source2.jpg',
        'uploads/products/source3.jpg',
        'uploads/products/source4.jpg',
        'uploads/products/source5.jpg',
        'uploads/products/source6.jpg',
        'uploads/products/source7.jpg',
        'uploads/products/source8.jpg',
    ]
    goods_images = [
        'uploads/products/goods1.jpg',
        'uploads/products/goods2.jpg',
        'uploads/products/goods3.jpg',
        'uploads/products/goods4.jpg',
    ]

    def get_product_image(data, index):
        """根据商品类型和序号返回对应图片路径"""
        if data['type'] == 'goods':
            return goods_images[index % len(goods_images)]
        return source_images[index % len(source_images)]

    products_data = [
        {'type': 'source', 'name': '信丰脐橙一级果(果园直供)', 'price': 6.5, 'quantity': 5000, 'unit': '斤', 'grade': '优等', 'origin': '赣州信丰', 'status': 'approved'},
        {'type': 'source', 'name': '安远脐橙精选大果', 'price': 5.8, 'quantity': 3000, 'unit': '斤', 'grade': '优等', 'origin': '赣州安远', 'status': 'approved'},
        {'type': 'source', 'name': '寻乌脐橙农家自产', 'price': 4.5, 'quantity': 8000, 'unit': '斤', 'grade': '中等', 'origin': '赣州寻乌', 'status': 'approved'},
        {'type': 'source', 'name': '瑞金脐橙生态种植', 'price': 7.0, 'quantity': 2000, 'unit': '斤', 'grade': '优等', 'origin': '赣州瑞金', 'status': 'approved'},
        {'type': 'source', 'name': '宁都脐橙批量批发', 'price': 3.8, 'quantity': 15000, 'unit': '斤', 'grade': '中等', 'origin': '赣州宁都', 'status': 'approved'},
        {'type': 'source', 'name': '于都脐橙有机果', 'price': 8.5, 'quantity': 1000, 'unit': '斤', 'grade': '优等', 'origin': '赣州于都', 'status': 'approved'},
        {'type': 'source', 'name': '兴国脐橙特惠装', 'price': 3.2, 'quantity': 20000, 'unit': '斤', 'grade': '次果', 'origin': '赣州兴国', 'status': 'approved'},
        {'type': 'source', 'name': '会昌脐橙精品礼盒装', 'price': 12.0, 'quantity': 500, 'unit': '斤', 'grade': '优等', 'origin': '赣州会昌', 'status': 'approved'},
        {'type': 'goods', 'name': '赣南脐橙礼盒装(5斤)', 'price': 68, 'quantity': 200, 'unit': '盒', 'grade': '优等', 'origin': '赣州', 'status': 'approved'},
        {'type': 'goods', 'name': '赣南脐橙家庭装(10斤)', 'price': 58, 'quantity': 300, 'unit': '箱', 'grade': '中等', 'origin': '赣州', 'status': 'approved'},
        {'type': 'goods', 'name': '鲜榨脐橙汁(1L)', 'price': 25, 'quantity': 100, 'unit': '瓶', 'grade': '优等', 'origin': '赣州', 'status': 'approved'},
        {'type': 'goods', 'name': '脐橙果脯(250g)', 'price': 35, 'quantity': 150, 'unit': '袋', 'grade': '中等', 'origin': '赣州', 'status': 'approved'},
        {'type': 'source', 'name': '信丰脐橙二级果', 'price': 3.5, 'quantity': 6000, 'unit': '斤', 'grade': '中等', 'origin': '赣州信丰', 'status': 'pending'},
        {'type': 'source', 'name': '安远脐橙加工果', 'price': 2.0, 'quantity': 10000, 'unit': '斤', 'grade': '次果', 'origin': '赣州安远', 'status': 'active'},
    ]

    count = 0
    all_sellers = farmers + merchants
    for i, data in enumerate(products_data):
        if not Product.query.filter_by(name=data['name']).first():
            seller = all_sellers[i % len(all_sellers)]
            product = Product(
                user_id=seller.id,
                type=data['type'],
                name=data['name'],
                description=f'{data["name"]}，产地{data["origin"]}，品质保证，欢迎选购。',
                price=data['price'],
                quantity=data['quantity'],
                unit=data['unit'],
                grade=data['grade'],
                origin=data['origin'],
                image=get_product_image(data, i),
                status=data['status']
            )
            db.session.add(product)
            count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 个商品/货源')


def create_orders(buyers, farmers, merchants):
    """创建订单示例数据"""
    products = Product.query.filter(Product.status.in_(['approved', 'active'])).all()
    if not products:
        print('⚠️ 无可用商品，跳过订单创建')
        return

    statuses = ['pending', 'paid', 'shipped', 'completed', 'cancelled']
    status_weights = [10, 20, 15, 40, 15]

    addresses = [
        '广东省广州市天河区天河路385号',
        '上海市浦东新区张杨路500号',
        '北京市朝阳区建国路93号',
        '浙江省杭州市西湖区文三路388号',
        '福建省厦门市思明区中山路100号',
        '湖南省长沙市芙蓉区五一大道200号',
        '湖北省武汉市江汉区解放大道688号',
        '四川省成都市锦江区春熙路1号'
    ]

    count = 0
    now = datetime.now()
    for i in range(30):
        product = random.choice(products)
        buyer = random.choice(buyers)
        # 卖家为商品发布者
        seller_id = product.user_id
        quantity = random.randint(1, 50)
        total_price = round(product.price * quantity, 2)
        status = random.choices(statuses, weights=status_weights, k=1)[0]
        days_ago = random.randint(0, 30)
        created = now - timedelta(days=days_ago)

        order = Order(
            buyer_id=buyer.id,
            seller_id=seller_id,
            product_id=product.id,
            quantity=quantity,
            total_price=total_price,
            status=status,
            address=random.choice(addresses),
            note=f'订单备注{i+1}',
            created_at=created,
            updated_at=created + timedelta(days=random.randint(0, 3))
        )
        db.session.add(order)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条订单')


def create_predictions():
    """创建预测数据"""
    # 产量预测
    production_data = {
        'total_area': 490,
        'total_trees': 24500,
        'avg_yield_per_mu': 3000,
        'history': [
            {'month': '2024-01', 'yield': 1420.5},
            {'month': '2024-02', 'yield': 1380.2},
            {'month': '2024-03', 'yield': 1350.8},
            {'month': '2024-04', 'yield': 1290.3},
            {'month': '2024-05', 'yield': 1250.6},
            {'month': '2024-06', 'yield': 1310.4}
        ],
        'predictions': [
            {'month': '2024-07', 'predicted_yield': 1280.5, 'confidence': 0.9},
            {'month': '2024-08', 'predicted_yield': 1320.3, 'confidence': 0.82},
            {'month': '2024-09', 'predicted_yield': 1350.1, 'confidence': 0.74}
        ]
    }
    pred = Prediction(type='production', data=json.dumps(production_data, ensure_ascii=False), period='2024-06')
    db.session.add(pred)

    # 价格预测
    price_data = {
        'base_price': 5.5,
        'history': [
            {'month': '2024-01', 'price': 5.2},
            {'month': '2024-02', 'price': 5.8},
            {'month': '2024-03', 'price': 5.5},
            {'month': '2024-04', 'price': 5.1},
            {'month': '2024-05', 'price': 5.9},
            {'month': '2024-06', 'price': 6.2}
        ],
        'predictions': [
            {'month': '2024-07', 'predicted_price': 6.5, 'confidence': 0.85},
            {'month': '2024-08', 'predicted_price': 6.0, 'confidence': 0.77},
            {'month': '2024-09', 'predicted_price': 5.8, 'confidence': 0.69}
        ]
    }
    pred = Prediction(type='price', data=json.dumps(price_data, ensure_ascii=False), period='2024-06')
    db.session.add(pred)

    db.session.commit()
    print('✅ 创建预测数据')


def create_system_configs():
    """创建系统配置"""
    configs = [
        {'key': 'site_name', 'value': '橙智眸鉴', 'description': '系统名称'},
        {'key': 'site_description', 'value': '脐橙病虫害与品质智能检测系统', 'description': '系统描述'},
        {'key': 'upload_max_size', 'value': '16777216', 'description': '上传文件最大大小(字节)'},
        {'key': 'pest_confidence_threshold', 'value': '0.7', 'description': '病虫害检测置信度阈值'},
        {'key': 'quality_grade_threshold_excellent', 'value': '0.8', 'description': '优等果评分阈值'},
        {'key': 'quality_grade_threshold_medium', 'value': '0.6', 'description': '中等果评分阈值'},
        {'key': 'order_auto_cancel_hours', 'value': '24', 'description': '未支付订单自动取消时间(小时)'},
        {'key': 'product_review_enabled', 'value': 'true', 'description': '是否启用商品审核'},
        {'key': 'notification_enabled', 'value': 'true', 'description': '是否启用通知功能'},
        {'key': 'data_retention_days', 'value': '365', 'description': '数据保留天数'},
    ]

    count = 0
    for cfg in configs:
        if not SystemConfig.query.filter_by(key=cfg['key']).first():
            config = SystemConfig(
                key=cfg['key'],
                value=cfg['value'],
                description=cfg['description']
            )
            db.session.add(config)
            count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条系统配置')


def create_operation_logs():
    """创建操作日志"""
    users = User.query.all()
    actions = [
        ('登录', '登录系统'),
        ('病虫害检测', '上传图片进行病虫害检测'),
        ('品质检测', '上传图片进行品质检测'),
        ('发布商品', '发布新商品'),
        ('创建订单', '下单购买商品'),
        ('更新果园', '更新果园信息'),
        ('查看知识库', '浏览病虫害知识库'),
    ]

    count = 0
    now = datetime.now()
    for i in range(50):
        user = random.choice(users)
        action, detail = random.choice(actions)
        days_ago = random.randint(0, 30)
        created = now - timedelta(days=days_ago, hours=random.randint(0, 23))

        log = OperationLog(
            user_id=user.id,
            action=action,
            detail=detail,
            ip=f'192.168.{random.randint(1,255)}.{random.randint(1,255)}',
            created_at=created
        )
        db.session.add(log)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条操作日志')


def create_devices(orchards, farmers):
    """创建20个监控设备（传感器、检测终端、摄像头），绑定到不同果园"""
    device_configs = [
        ('温湿度传感器-01', 'sensor', '在线', 'TH-S200'),
        ('温湿度传感器-02', 'sensor', '在线', 'TH-S200'),
        ('温湿度传感器-03', 'sensor', '离线', 'TH-S200'),
        ('土壤检测仪-01', 'sensor', '在线', 'SOIL-500'),
        ('土壤检测仪-02', 'sensor', '故障', 'SOIL-500'),
        ('雨量传感器-01', 'sensor', '在线', 'RAIN-100'),
        ('光照传感器-01', 'sensor', '在线', 'LIGHT-300'),
        ('AI检测终端-01', 'detector', '在线', 'AI-D1000'),
        ('AI检测终端-02', 'detector', '在线', 'AI-D1000'),
        ('AI检测终端-03', 'detector', '离线', 'AI-D1000'),
        ('AI检测终端-04', 'detector', '在线', 'AI-D2000'),
        ('AI检测终端-05', 'detector', '故障', 'AI-D2000'),
        ('高清摄像头-01', 'camera', '在线', 'CAM-HD800'),
        ('高清摄像头-02', 'camera', '在线', 'CAM-HD800'),
        ('高清摄像头-03', 'camera', '在线', 'CAM-HD800'),
        ('高清摄像头-04', 'camera', '离线', 'CAM-HD800'),
        ('全景摄像头-01', 'camera', '在线', 'CAM-PAN360'),
        ('全景摄像头-02', 'camera', '在线', 'CAM-PAN360'),
        ('红外摄像头-01', 'camera', '在线', 'CAM-IR200'),
        ('红外摄像头-02', 'camera', '故障', 'CAM-IR200'),
    ]

    status_map = {'在线': 'online', '离线': 'offline', '故障': 'fault'}

    count = 0
    now = datetime.now()
    for i, (name, dtype, status_cn, model) in enumerate(device_configs):
        orchard = orchards[i % len(orchards)]
        farmer = farmers[i % len(farmers)]
        install_date = now - timedelta(days=random.randint(30, 365))

        device = Device(
            name=name,
            device_type=dtype,
            orchard_id=orchard.id,
            status=status_map[status_cn],
            location=orchard.address,
            model=model,
            install_date=install_date.date(),
            last_maintenance=now - timedelta(days=random.randint(1, 60)) if random.random() < 0.6 else None,
            created_at=install_date
        )
        db.session.add(device)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 个监控设备')

    # 同时为MonitorDevice表创建监控摄像头数据
    monitor_count = 0
    camera_names = [
        '金橙果园-主摄像头', '金橙果园-副摄像头',
        '绿源果园-主摄像头', '丰产果园-主摄像头',
        '丰产果园-副摄像头', '阳光果园-主摄像头',
        '红土地果园-主摄像头', '锦绣果园-主摄像头',
        '丰收果园-主摄像头', '丰收果园-副摄像头',
        '甜蜜果园-主摄像头', '春华果园-主摄像头',
        '秋实果园-主摄像头',
    ]
    regions = ['信丰县', '安远县', '寻乌县', '瑞金市', '宁都县', '于都县', '兴国县', '会昌县', '信丰县', '安远县', '会昌县', '信丰县', '安远县']

    for i, cam_name in enumerate(camera_names):
        orchard = orchards[i % len(orchards)]
        farmer = farmers[i % len(farmers)]
        if not MonitorDevice.query.filter_by(device_name=cam_name).first():
            device = MonitorDevice(
                orchard_id=orchard.id,
                device_name=cam_name,
                device_url=f'rtsp://192.168.1.{100+i}:554/live',
                status='online' if random.random() < 0.75 else 'offline',
                region=regions[i] if i < len(regions) else '赣州市',
                owner_name=farmer.real_name,
                created_at=now - timedelta(days=random.randint(30, 180))
            )
            db.session.add(device)
            monitor_count += 1
    db.session.commit()
    print(f'✅ 创建 {monitor_count} 个监控摄像头(MonitorDevice)')


def create_workorders(techs):
    """创建15个报修工单（不同状态）"""
    devices = Device.query.all()
    if not devices:
        print('⚠️ 无可用设备，跳过工单创建')
        return

    farmers = User.query.filter_by(role='farmer').all()
    if not farmers:
        print('⚠️ 无可用农户，跳过工单创建')
        return

    descriptions = [
        '设备无法开机，指示灯不亮',
        '传感器数据异常，温湿度读数偏差较大',
        '摄像头画面模糊，无法正常对焦',
        '检测终端响应缓慢，经常卡顿',
        '设备频繁断线，连接不稳定',
        '土壤检测数据为0，疑似探头损坏',
        '摄像头夜视功能失效',
        '设备报警功能误触发',
        '传感器外壳破损，需要更换',
        '检测终端软件版本过旧，需要升级',
        '雨量传感器积水，影响测量精度',
        '红外摄像头画面出现噪点',
        '设备电池续航严重下降',
        '光照传感器灵敏度降低',
        'AI检测终端模型加载失败',
    ]

    status_configs = [
        ('pending', None, None),
        ('pending', None, None),
        ('pending', None, None),
        ('accepted', None, None),
        ('accepted', None, None),
        ('completed', '已更换传感器探头，校准后恢复正常', None),
        ('completed', '已更新固件版本，设备运行正常', None),
        ('completed', '已更换摄像头模组，画面清晰', None),
        ('completed', '已修复连接线路，设备稳定运行', None),
        ('completed', '已更换电池组，续航恢复正常', None),
        ('closed', '已更换传感器探头，校准后恢复正常', '已验收确认'),
        ('closed', '已更新固件版本，设备运行正常', '已验收确认'),
        ('closed', '已更换摄像头模组，画面清晰', '已验收确认'),
        ('closed', '已修复连接线路，设备稳定运行', '已验收确认'),
        ('closed', '已更换电池组，续航恢复正常', '已验收确认'),
    ]

    count = 0
    now = datetime.now()
    for i in range(15):
        device = devices[i % len(devices)]
        farmer = farmers[i % len(farmers)]
        status, repair_record, handle_remark = status_configs[i]
        days_ago = random.randint(1, 30)
        created = now - timedelta(days=days_ago)

        handler_id = None
        completed_at = None
        if status in ('accepted', 'completed', 'closed'):
            handler_id = techs[i % len(techs)].id
        if status in ('completed', 'closed'):
            completed_at = created + timedelta(days=random.randint(1, 5))

        workorder = WorkOrder(
            device_id=device.id,
            reporter_id=farmer.id,
            handler_id=handler_id,
            description=descriptions[i],
            status=status,
            repair_record=repair_record,
            images='',
            created_at=created,
            completed_at=completed_at
        )
        db.session.add(workorder)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 个报修工单')


def create_inspections(techs):
    """创建20条巡检记录"""
    devices = Device.query.all()
    if not devices:
        print('⚠️ 无可用设备，跳过巡检创建')
        return

    notes_pool = [
        '设备运行正常，各项指标在正常范围内',
        '传感器读数稳定，无需调整',
        '摄像头画面清晰，存储空间充足',
        '发现设备轻微异响，已记录观察',
        '设备表面有灰尘，已清洁',
        '网络信号强度良好',
        '电池电量充足，续航正常',
        '发现线路老化，建议更换',
        '设备安装位置偏移，已调整',
        '温湿度传感器校准正常',
    ]

    count = 0
    now = datetime.now()
    for i in range(20):
        device = devices[i % len(devices)]
        tech = techs[i % len(techs)]
        days_ago = random.randint(0, 30)
        plan_date = (now - timedelta(days=days_ago)).date()
        check_time = now - timedelta(days=days_ago, hours=random.randint(0, 12))

        result = 'normal' if random.random() < 0.75 else 'abnormal'
        notes = random.choice(notes_pool)
        if result == 'abnormal':
            notes = random.choice([
                '发现设备故障指示灯亮起',
                '传感器数据异常波动',
                '摄像头画面出现花屏',
                '设备温度过高',
                '检测终端响应超时',
            ])

        record = InspectionRecord(
            device_id=device.id,
            inspector_id=tech.id,
            plan_date=plan_date,
            check_time=check_time,
            result=result,
            notes=notes,
            images='',
            created_at=check_time
        )
        db.session.add(record)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条巡检记录')


def create_alerts(orchards):
    """创建30条告警记录（病虫害/闯入/落果）"""
    devices = MonitorDevice.query.all()
    alert_configs = [
        ('disease', 'high', '检测到黄龙病疑似症状，请及时排查'),
        ('disease', 'critical', '溃疡病大面积爆发预警'),
        ('disease', 'medium', '红蜘蛛密度上升，建议防治'),
        ('disease', 'high', '炭疽病感染率超过阈值'),
        ('disease', 'low', '少量蚜虫活动，暂无大碍'),
        ('disease', 'medium', '锈壁虱危害指数上升'),
        ('disease', 'high', '疮痂病检测阳性，需隔离处理'),
        ('disease', 'medium', '黑斑病疑似症状，建议复检'),
        ('intrusion', 'medium', '检测到非授权人员进入果园区域'),
        ('intrusion', 'high', '夜间异常闯入告警'),
        ('intrusion', 'low', '果园围栏附近有动物活动'),
        ('intrusion', 'medium', '检测到车辆进入限制区域'),
        ('intrusion', 'high', '多次闯入告警，建议加强巡逻'),
        ('intrusion', 'low', '疑似野生动物出没'),
        ('fruit_drop', 'medium', '落果数量异常增加'),
        ('fruit_drop', 'high', '大量落果告警，可能受大风影响'),
        ('fruit_drop', 'medium', '落果率超过正常水平'),
        ('fruit_drop', 'low', '少量落果，属正常范围'),
        ('fruit_drop', 'high', '暴雨导致落果严重'),
        ('fruit_drop', 'medium', '落果集中在某区域，疑似病害'),
        ('device', 'high', '关键检测设备离线超过2小时'),
        ('device', 'medium', '传感器数据异常中断'),
        ('device', 'low', '设备固件需要更新'),
        ('weather', 'medium', '未来24小时有大雨预警'),
        ('weather', 'high', '高温预警，注意日灼病防护'),
        ('weather', 'low', '气温下降，注意防寒'),
        ('disease', 'medium', '柑橘木虱活动频繁，注意黄龙病传播'),
        ('disease', 'high', '脚腐病蔓延，需紧急处理'),
        ('fruit_drop', 'medium', '成熟期落果增加，建议及时采摘'),
        ('intrusion', 'medium', '检测到无人机飞越果园上空'),
    ]

    count = 0
    now = datetime.now()
    for i, (alert_type, severity, description) in enumerate(alert_configs):
        orchard = orchards[i % len(orchards)]
        device = devices[i % len(devices)] if devices else None
        days_ago = random.randint(0, 30)
        created = now - timedelta(days=days_ago, hours=random.randint(0, 23))

        handled = random.random() < 0.4
        handled_by = None
        handled_at = None
        handle_remark = None
        if handled:
            handled_by = 1  # admin
            handled_at = created + timedelta(hours=random.randint(1, 24))
            handle_remark = random.choice([
                '已安排技术人员处理',
                '已确认并采取防治措施',
                '已排查，属误报',
                '已通知农户注意防范',
                '已修复设备',
            ])

        alert = AlertRecord(
            device_id=device.id if device else None,
            orchard_id=orchard.id,
            alert_type=alert_type,
            severity=severity,
            description=description,
            handled=handled,
            handled_by=handled_by,
            handled_at=handled_at,
            handle_remark=handle_remark,
            created_at=created
        )
        db.session.add(alert)
        count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条告警记录')


def create_growth_predictions(orchards):
    """为每个果园创建长势预测数据"""
    maturity_cycles = [
        '10月中旬-11月上旬',
        '11月上旬-11月下旬',
        '11月中旬-12月上旬',
        '10月下旬-11月中旬',
    ]
    data_sources_options = [
        '卫星遥感,气象数据,土壤检测',
        '气象数据,土壤检测,田间观测',
        '卫星遥感,田间观测',
        '气象数据,田间观测,历史数据',
        '卫星遥感,气象数据,土壤检测,田间观测',
    ]

    count = 0
    now = datetime.now()
    for orchard in orchards:
        # 为每个果园创建3条预测记录（近3个月）
        for month_offset in range(3):
            pred_date = (now - timedelta(days=30 * month_offset)).date()
            # 产量与果园面积正相关
            base_yield = orchard.area * random.uniform(0.05, 0.12)
            yield_estimate = round(base_yield, 2)
            quality_rate = round(random.uniform(65.0, 95.0), 2)

            prediction = GrowthPrediction(
                orchard_id=orchard.id,
                yield_estimate=yield_estimate,
                quality_rate=quality_rate,
                maturity_cycle=random.choice(maturity_cycles),
                data_sources=random.choice(data_sources_options),
                prediction_date=pred_date,
                created_at=now - timedelta(days=30 * month_offset)
            )
            db.session.add(prediction)
            count += 1
    db.session.commit()
    print(f'✅ 创建 {count} 条长势预测记录')


def init_db():
    """初始化数据库"""
    with app.app_context():
        # 重新创建所有表（删除旧表）
        db.drop_all()
        db.create_all()
        print('✅ 数据库表重新创建完成')

        # 创建管理员
        admin = create_admin()

        # 创建用户
        farmers = create_farmers()
        buyers = create_buyers()
        merchants = create_merchants()
        techs = create_techs()

        # 创建果园
        orchards = create_orchards(farmers)

        # 创建检测记录
        create_pest_detections(farmers, orchards)
        create_quality_detections(farmers, orchards)

        # 创建知识库
        create_pest_knowledge()

        # 创建商品
        create_products(farmers, merchants)

        # 创建订单
        create_orders(buyers, farmers, merchants)

        # 创建预测数据
        create_predictions()

        # 创建系统配置
        create_system_configs()

        # 创建操作日志
        create_operation_logs()

        # 创建监控设备（运维模块）
        create_devices(orchards, farmers)

        # 创建报修工单
        create_workorders(techs)

        # 创建巡检记录
        create_inspections(techs)

        # 创建告警记录
        create_alerts(orchards)

        # 创建长势预测
        create_growth_predictions(orchards)

        print('\n🎉 数据库初始化完成！')
        print('=' * 50)
        print('管理员账号: admin / admin123')
        print('农户账号: farmer_zhang / 123456 (其他农户同理)')
        print('商户账号: buyer_wu / 123456')
        print('商家账号: merchant_he / 123456')
        print('技术运维账号: tech_wang / 123456')
        print('=' * 50)


if __name__ == '__main__':
    init_db()
