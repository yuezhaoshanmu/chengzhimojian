# -*- coding: utf-8 -*-
"""检测路由 - 病虫害检测、品质检测、检测记录"""
import os
import uuid
from flask import Blueprint, request, g, send_file
from werkzeug.utils import secure_filename
from services.detection_service import detect_pest, detect_quality, get_detection_records, get_detection_record, flag_anomalous
from services.auth_service import create_operation_log
from utils.response import success, error
import config

detection_bp = Blueprint('detection', __name__, url_prefix='/api/detection')


def _allowed_file(filename):
    """检查文件扩展名"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS


def _save_uploaded_file(file_obj):
    """保存上传文件"""
    if not file_obj:
        return None
    filename = secure_filename(file_obj.filename)
    if not filename:
        return None
    # 添加时间戳和随机后缀避免重名
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
    name, ext = os.path.splitext(filename)
    filename = f"{name}_{timestamp}_{uuid.uuid4().hex[:8]}{ext}"
    filepath = os.path.join(config.UPLOAD_FOLDER, filename)
    file_obj.save(filepath)
    return f"uploads/{filename}"


@detection_bp.route('/pest', methods=['POST'])
def pest_detection():
    """病虫害检测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    if 'image' not in request.files:
        return error('请上传图片')

    file = request.files['image']
    if file.filename == '':
        return error('未选择文件')

    if not _allowed_file(file.filename):
        return error('不支持的文件格式')

    image_path = _save_uploaded_file(file)
    if not image_path:
        return error('文件保存失败')

    orchard_id = request.form.get('orchard_id', type=int)

    result = detect_pest(image_path, user.id, orchard_id)
    create_operation_log(user.id, '病虫害检测', f'检测图片 {image_path}', request.remote_addr)
    return success(result)


@detection_bp.route('/quality', methods=['POST'])
def quality_detection():
    """品质检测"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    if 'image' not in request.files:
        return error('请上传图片')

    file = request.files['image']
    if file.filename == '':
        return error('未选择文件')

    if not _allowed_file(file.filename):
        return error('不支持的文件格式')

    image_path = _save_uploaded_file(file)
    if not image_path:
        return error('文件保存失败')

    orchard_id = request.form.get('orchard_id', type=int)

    result = detect_quality(image_path, user.id, orchard_id)
    create_operation_log(user.id, '品质检测', f'检测图片 {image_path}', request.remote_addr)
    return success(result)


@detection_bp.route('/analyze', methods=['POST'])
def analyze_detection():
    """统一图片分析接口：pest/quality/ripeness/size/all。"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    if 'image' not in request.files:
        return error('请上传图片')

    file = request.files['image']
    if file.filename == '':
        return error('未选择文件')

    if not _allowed_file(file.filename):
        return error('不支持的文件格式')

    image_path = _save_uploaded_file(file)
    if not image_path:
        return error('文件保存失败')

    mode = request.form.get('mode', 'all')
    orchard_id = request.form.get('orchard_id', type=int)
    reference_mm = request.form.get('reference_mm', type=float)
    pixels_per_mm = request.form.get('pixels_per_mm', type=float)

    try:
        from services.detection_service import _save_unified_record
        from services.vision_service import VisionService

        result = VisionService().analyze_image(
            image_path,
            mode=mode,
            orchard_id=orchard_id,
            reference_mm=reference_mm,
            pixels_per_mm=pixels_per_mm,
        )
        from services.history_record_utils import is_valid_analysis_result

        if not is_valid_analysis_result(result, check_image_exists=False):
            result.update({
                'success': False,
                'status': 'no_target',
                'has_target': False,
                'should_save': False,
                'saved': False,
                'message': '未检测到目标，请调整光线、距离或角度',
                'original_image_url': result.get('original_image_url') or result.get('image_url'),
            })
            return success(result, '未检测到目标')

        result.update({
            'success': True,
            'status': 'detected',
            'has_target': True,
            'should_save': True,
        })
        record = _save_unified_record(result, user.id, orchard_id, source='admin')
        if record:
            result['id'] = record.id
            result['record_id'] = record.id
            result['saved'] = True
        create_operation_log(user.id, '综合图片检测', f'检测图片 {image_path}，模式 {mode}', request.remote_addr)
        return success(result, '检测完成')
    except ValueError as exc:
        return error(str(exc))
    except Exception as exc:
        return error(f'检测失败: {exc}')


@detection_bp.route('/records', methods=['GET'])
def records():
    """检测记录列表"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    query_type = request.args.get('type', 'pest')
    user_id = request.args.get('user_id', type=int)
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))

    # 普通用户只能看自己的记录，管理员可看所有
    if user.role != 'admin':
        user_id = user.id

    result = get_detection_records(query_type, user_id, page, page_size)
    return success(result)


@detection_bp.route('/valid-records', methods=['GET'])
def valid_records():
    """最近有效检测记录列表，供商品上架关联 AI 质检依据。"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    limit = int(request.args.get('limit', 50))
    user_id = request.args.get('user_id', type=int)
    if user.role != 'admin':
        user_id = user.id

    try:
        from models.detect import DetectionRecord
        from services.history_record_utils import apply_valid_record_sql_filters, filter_valid_records

        query = DetectionRecord.query.filter_by(type='image')
        if user_id:
            query = query.filter_by(user_id=user_id)
        rows = apply_valid_record_sql_filters(query, DetectionRecord).order_by(DetectionRecord.created_at.desc()).limit(limit * 3).all()
        records = [row.to_dict() for row in filter_valid_records(rows, check_image_exists=True)[:limit]]
        return success({'records': records, 'total': len(records)})
    except Exception as exc:
        return error(f'获取有效检测记录失败: {exc}', 500)


@detection_bp.route('/export-recent', methods=['GET'])
def export_recent_records():
    """导出最近 20 条有效检测记录为 Excel，图片以对象形式嵌入。"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    export_user_id = None if user.role == 'admin' else user.id
    try:
        from services.report_export_service import export_recent_valid_records_excel

        output_path = export_recent_valid_records_excel(user_id=export_user_id, limit=20)
        return send_file(
            output_path,
            as_attachment=True,
            download_name=os.path.basename(output_path),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
    except Exception as exc:
        return error(f'导出报告失败: {exc}', 500)


@detection_bp.route('/records/<int:record_id>', methods=['GET'])
def record_detail(record_id):
    """检测记录详情"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)

    query_type = request.args.get('type', 'pest')
    result = get_detection_record(record_id, query_type)
    if not result:
        return error('记录不存在')

    # 普通用户只能看自己的记录
    if user.role != 'admin' and result.get('user_id') != user.id:
        return error('无权访问', 403)

    return success(result)


@detection_bp.route('/records/<int:record_id>/flag', methods=['PUT'])
def flag_record(record_id):
    """标记异常(管理员)"""
    user = getattr(g, 'current_user', None)
    if not user:
        return error('未登录', 401)
# 新增 orange_date 专用路由蓝图
def compute_image_similarity(img1_path, img2_path):
    """计算两张图片的灰度余弦相似度 (32x32)"""
    try:
        import cv2
        import numpy as np
        img1 = cv2.imread(img1_path, cv2.IMREAD_GRAYSCALE)
        img2 = cv2.imread(img2_path, cv2.IMREAD_GRAYSCALE)
        if img1 is None or img2 is None:
            return 0.0
        # Resize to 32x32
        img1_res = cv2.resize(img1, (32, 32))
        img2_res = cv2.resize(img2, (32, 32))
        # Flatten
        v1 = img1_res.flatten().astype(np.float32)
        v2 = img2_res.flatten().astype(np.float32)
        # Cosine similarity
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0.0 or norm2 == 0.0:
            return 0.0
        similarity = np.dot(v1, v2) / (norm1 * norm2)
        return float(similarity)
    except Exception as e:
        print(f"Error calculating image similarity: {e}")
        return 0.0

def calculate_iou(boxA, boxB):
    """计算两个 bounding box 的 Intersection over Union (IoU)"""
    try:
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])
        
        interArea = max(0, xB - xA) * max(0, yB - yA)
        
        boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
        boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
        
        unionArea = float(boxAArea + boxBArea - interArea)
        if unionArea == 0.0:
            return 0.0
        return interArea / unionArea
    except Exception:
        return 0.0

def is_detection_duplicate(prev_boxes, curr_boxes):
    """对比检测框是否相似：类别一致、IoU >= 0.85、置信度差 <= 0.10"""
    if not prev_boxes and not curr_boxes:
        return True
    if not prev_boxes or not curr_boxes:
        return False
    if len(prev_boxes) != len(curr_boxes):
        return False
        
    # 按坐标位置排序以便一一对应
    sorted_prev = sorted(prev_boxes, key=lambda b: (b.get('bbox', [0])[0], b.get('bbox', [0])[1]) if b.get('bbox') else (0, 0))
    sorted_curr = sorted(curr_boxes, key=lambda b: (b.get('bbox', [0])[0], b.get('bbox', [0])[1]) if b.get('bbox') else (0, 0))
    
    for i in range(len(sorted_curr)):
        p = sorted_prev[i]
        c = sorted_curr[i]
        
        p_label = p.get('label') or p.get('class_name')
        c_label = c.get('label') or c.get('class_name')
        if p_label != c_label:
            return False
            
        p_bbox = p.get('bbox')
        c_bbox = c.get('bbox')
        if not p_bbox or not c_bbox or len(p_bbox) != 4 or len(c_bbox) != 4:
            return False
            
        iou = calculate_iou(p_bbox, c_bbox)
        if iou < 0.85:
            return False
            
        p_conf = p.get('confidence', 0.0)
        c_conf = c.get('confidence', 0.0)
        if abs(p_conf - c_conf) > 0.10:
            return False
            
    return True

# 新增 orange_date 专用路由蓝图
orange_date_bp = Blueprint('orange_date', __name__, url_prefix='/api/orange-date')

@orange_date_bp.route('/analyze', methods=['POST'])
def orange_date_analyze():
    """orange_date 推理分析接口"""
    user = getattr(g, 'current_user', None)

    if 'image' not in request.files:
        return error('请上传图片')

    file = request.files['image']
    if file.filename == '':
        return error('未选择文件')

    if not _allowed_file(file.filename):
        return error('不支持的文件格式')

    image_path = _save_uploaded_file(file)
    if not image_path:
        return error('文件保存失败')

    target_type = request.form.get('target_type', 'auto')
    topk = request.form.get('topk', type=int, default=3)
    realtime = request.form.get('realtime', 'false').lower() == 'true'
    orchard_id = request.form.get('orchard_id', type=int)

    try:
        from services.orange_date_service import OrangeDateService
        from models.detect import DetectionRecord
        from services.detection_service import _save_unified_record
        from services.history_record_utils import apply_valid_record_sql_filters, filter_valid_records, is_valid_analysis_result
        from services.realtime_dedup_service import RECENT_COMPARE_COUNT, compare_with_recent_saved

        user_id = user.id if user else 1
        res = OrangeDateService().predict(
            image_path=image_path,
            target_type=target_type,
            topk=topk,
            realtime=realtime,
            user_id=user_id,
            orchard_id=orchard_id
        )
        if res.get("silent"):
            return success(None, '无有效目标，静默拦截')
            
        res.update({
            "mode": target_type,
            "image_url": f"uploads/{os.path.basename(image_path)}",
            "original_image_url": f"/uploads/{os.path.basename(image_path)}",
        })
        
        prediction = res.get("prediction") or {}
        diagnosis = res.get("diagnosis")
        detections = res.get("detections") or []
        summary = {
            'main_result': prediction.get("label_zh"),
            'risk_level': prediction.get("risk_level"),
            'quality_grade': diagnosis.get("quality_grade") if diagnosis else None,
            'quality_grade_zh': diagnosis.get("quality_grade") if diagnosis else None,
            'quality_score': (prediction.get("quality_score") or int(prediction.get("confidence", 0) * 100)) if prediction.get("type") == 'fruit' else 0,
            'pest_type': prediction.get("label") if prediction.get("type") == 'leaf' else None,
            'pest_type_zh': diagnosis.get("disease_type") if diagnosis else None,
            'ripeness': prediction.get("label") if prediction.get("type") == 'fruit' else None,
            'ripeness_zh': diagnosis.get("maturity") if diagnosis else None,
            'size_grade': diagnosis.get("size_grade") if diagnosis else None,
            'size_grade_zh': diagnosis.get("size_grade") if diagnosis else None,
            'confidence': prediction.get("confidence", 0.0),
            'detection_count': diagnosis.get("disease_count", len(detections)) if diagnosis else len(detections),
            'mode': target_type,
        }

        save_payload = {
            **res,
            'success': True,
            'status': 'detected',
            'has_target': True,
            'should_save': True,
            'summary': summary,
            'detections': detections,
            'diagnosis': diagnosis,
            'object_type': res.get("object_type"),
            'size': {
                'size_grade': diagnosis.get("size_grade") if diagnosis else None,
                'size_confidence': prediction.get("confidence", 0.0)
            },
            'quality': summary,
            'ripeness_result': summary,
            'pest_result': summary,
            'advice': res.get("advice") or [],
        }

        if not is_valid_analysis_result(save_payload, check_image_exists=False):
            # 未检测到目标，返回标准响应结构并不保存数据库
            no_target_res = {
                "success": False,
                "status": "no_target",
                "has_target": False,
                "message": "未检测到目标，请调整光线、距离或角度",
                "detections": [],
                "diagnosis": None,
                "should_save": False,
                "prediction": {
                    "label": "healthy",
                    "label_zh": "未检测到目标，请调整光线、距离或角度",
                    "confidence": 0.0,
                    "risk_level": "low",
                    "type": "fruit" if target_type == 'fruit' else 'leaf'
                },
                "topk": [{
                    "label": "healthy",
                    "label_zh": "未检测到目标，请调整光线、距离或角度",
                    "confidence": 0.0
                }],
                "advice": ["未检测到任何目标，请调整拍摄光线、距离或镜头角度，确保目标在画面正中。"],
                "original_image_url": f"/uploads/{os.path.basename(image_path)}",
                "annotated_image_url": res.get("annotated_image_url") or f"/uploads/{os.path.basename(image_path)}",
                "object_type": "unidentified"
            }
            return success(no_target_res, '未检测到目标')

        if realtime:
            res["success"] = True
            res["status"] = "detected"
            res["has_target"] = len(detections) > 0
            res["should_save"] = res.get("saved", False)
            res["original_image_url"] = f"/uploads/{os.path.basename(image_path)}"
            res["summary"] = summary
            res["dedup_compare"] = {
                "duplicate": res.get("duplicate", False),
                "reason": "realtime_tracker",
                "matched_record_id": res.get("record_id")
            }
            return success(res, '分析完成')

        query = DetectionRecord.query.filter_by(type='image')
        if user:
            query = query.filter_by(user_id=user.id)
        recent_raw = apply_valid_record_sql_filters(query, DetectionRecord).order_by(DetectionRecord.created_at.desc()).limit(RECENT_COMPARE_COUNT * 3).all()
        recent_records = filter_valid_records(recent_raw, check_image_exists=True)[:RECENT_COMPARE_COUNT]
        dedup = compare_with_recent_saved(image_path, save_payload, recent_records)
        duplicate = bool(dedup.get("duplicate"))
        saved = False

        save_payload["image_fingerprint"] = dedup.get("image_fingerprint")
        save_payload["dedup_compare"] = dedup

        db_user_id = user.id if user else 1  # 兜底为 ID 1
        if not duplicate:
            record = _save_unified_record(save_payload, db_user_id, orchard_id, source='admin')
            if record:
                res['id'] = record.id
                res['record_id'] = record.id
                saved = True
        
        res["duplicate"] = duplicate
        res["saved"] = saved
        res["success"] = True
        res["status"] = "detected"
        res["has_target"] = True
        res["should_save"] = saved
        res["dedup_compare"] = dedup
        res["original_image_url"] = f"/uploads/{os.path.basename(image_path)}"
        res["summary"] = summary
        
        return success(res, '分析完成')
    except ValueError as val_err:
        return error(str(val_err), 400)
    except Exception as exc:
        return error(f'分析失败: {exc}', 500)

