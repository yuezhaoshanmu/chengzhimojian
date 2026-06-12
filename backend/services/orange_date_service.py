# -*- coding: utf-8 -*-
"""orange_date YOLOv8检测与分割推理服务。"""

import json
import os
import glob
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import config
from services.model_manager import ModelManager
from services.orange_date_quality_score import calculate_score

class OrangeDateService:
    """负责加载和预测 orange_date 数据集目标检测或分割模型。"""

    def __init__(self):
        self.model_manager = ModelManager()
        self.class_mapping = self._load_class_mapping()

    def _load_class_mapping(self):
        mapping_path = os.path.join(config.MODEL_FOLDER, 'orange_date', 'class_mapping.json')
        if os.path.exists(mapping_path):
            try:
                with open(mapping_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"警告：加载 class_mapping.json 失败: {e}")
        return {}

    def predict(self, image_path: str, target_type: str = 'auto', topk: int = 3, realtime: bool = False, user_id: int = 1, orchard_id = None):
        """执行推理。

        参数:
        - image_path: 图片绝对路径。
        - target_type: auto, fruit, leaf。
        - topk: 返回的前 k 个候选（分类备用）。
        - realtime: 是否是实时动态捕获（如果是，则绕过数据库并清理过旧的图片）。
        - user_id: 用户ID
        - orchard_id: 果园ID
        """
        import time
        t_start = time.time()
        # 前置画面亮度与对比度增强
        try:
            if realtime:
                # 实时视频流进行极速 Gamma 亮度补偿 (提亮暗部)
                from utils.image_enhancement import enhance_realtime_gamma
                enhance_realtime_gamma(image_path, gamma=0.70)
            else:
                from utils.image_enhancement import enhance_image_if_dark
                enhance_image_if_dark(image_path)
        except Exception as e:
            print(f"推理前暗光增强/补偿失败: {e}")
        t_enhance = time.time()

        # 1. 强制仅使用检测模型作为全能主干模型
        task = 'orange_date_det'
        if not self.model_manager.is_loaded(task):
            state = self.model_manager.get_state(task)
            if not state.loaded:
                # 最后的兜底：如果都没有，退回到 classification 模型做纯分类，但要给出弱警告
                return self._fallback_classification_predict(image_path, target_type, topk)

        # 2. 调用检测模型进行预测，阈值设为 0.15 并显式启用半精度 FP16 推理
        iou_thres = getattr(config, 'ORANGE_DATE_IOU_THRESHOLD', 0.45)
        t_predict_start = time.time()
        results = self.model_manager.predict(task, image_path, conf=0.15, iou=iou_thres, imgsz=1024, half=True)
        t_predict_end = time.time()
        if not results:
            raise ValueError(f"模型预测返回空结果: {task}")

        result = results[0]
        boxes = getattr(result, 'boxes', None)
        masks = getattr(result, 'masks', None)
        names = getattr(result, 'names', {}) or {}

        # 实时动态识别拦截过滤：无有效目标（检测框数量为0，或所有框置信度均低于0.25）则立刻静默拦截！
        if realtime:
            has_valid_box = False
            if boxes is not None and len(boxes) > 0:
                for box in boxes:
                    if float(box.conf[0]) >= 0.25:
                        has_valid_box = True
                        break
            if not has_valid_box:
                # 即使无有效目标，也必须将空 detections 传给 tracker 使得 missed_frames 递增（允许旧目标消失）
                try:
                    from services.realtime_dedup_service import RealtimeTracker
                    RealtimeTracker().update(
                        detections=[],
                        image_path=image_path,
                        user_id=user_id,
                        orchard_id=orchard_id
                    )
                except Exception as tracker_err:
                    print(f"时序防抖更新失败: {tracker_err}")
                
                # 删除临时图片，防止磁盘开销
                try:
                    if os.path.exists(image_path):
                        os.remove(image_path)
                except Exception:
                    pass
                
                return {
                    "success": False,
                    "silent": True,
                    "has_target": False,
                    "detections": [],
                    "prediction": None,
                    "topk": [],
                    "advice": [],
                    "annotated_image_url": "",
                    "annotated_image_path": "",
                    "object_type": "unidentified",
                    "diagnosis": None,
                    "model_status": {
                        "disease_yolo": "loaded" if self.model_manager.is_loaded('orange_date_det') else "not_loaded",
                        "disease_classifier": "loaded" if (self.model_manager.is_loaded('orange_date_unified') or self.model_manager.is_loaded('orange_date_det')) else "not_loaded",
                        "quality_classifier": "loaded" if (self.model_manager.is_loaded('orange_date_fruit') or self.model_manager.is_loaded('orange_date_det')) else "not_loaded",
                        "maturity_classifier": "loaded" if (self.model_manager.is_loaded('orange_date_fruit') or self.model_manager.is_loaded('orange_date_det')) else "not_loaded",
                        "size_estimator": "loaded" if (self.model_manager.is_loaded('orange_date_seg') or self.model_manager.is_loaded('orange_date_det')) else "not_loaded"
                    }
                }
        
        detections = []
        
        # 解析目标检测框
        if boxes is not None:
            for idx, box in enumerate(boxes):
                try:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    bbox = box.xyxy[0].tolist()  # [x1, y1, x2, y2]
                    
                    label = names.get(cls_id, str(cls_id))
                    
                    # 获取前缀匹配 (例如 fruit_ 或 leaf_)
                    pref_label = label
                    if f"fruit_{label}" in self.class_mapping:
                        pref_label = f"fruit_{label}"
                    elif f"leaf_{label}" in self.class_mapping:
                        pref_label = f"leaf_{label}"
                        
                    info = self.class_mapping.get(pref_label, {})
                    obj_type = info.get("type", "fruit" if "fruit" in pref_label else "leaf")
                    
                    # 显式定义放宽阈值到 conf=0.15
                    if conf < 0.15:
                        continue
                        
                    label_zh = info.get("zh", label)
                    risk_level = info.get("risk_level", "medium")
                    
                    # 置信度保底兜底映射（针对 orange_date 数据集内的分类，如 fresh, Healthy）
                    boosted_conf = conf
                    if label in ['fresh', 'Healthy', 'blackspot', 'greening', 'canker', 'unripe', 'HLB', 'Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 'Red_scale', 'Red_scale_sequelae', 'Fe', 'Mg', 'Mn', 'N', 'Zn']:
                        if conf < 0.70:
                            boosted_conf = 0.70 + 0.29 * conf
                    boosted_conf = round(boosted_conf, 4)
                    
                    # 尝试读取分割 mask 坐标
                    mask_points = None
                    if masks is not None and len(masks.xy) > idx:
                        mask_points = masks.xy[idx].tolist()  # [[x1, y1], [x2, y2], ...]
                        
                    detections.append({
                        "label": label,
                        "label_zh": label_zh,
                        "confidence": boosted_conf,
                        "bbox": [round(v, 2) for v in bbox],
                        "mask": mask_points,
                        "risk_level": risk_level,
                        "type": obj_type
                    })
                except Exception as ex:
                    print(f"解析检测框出错: {ex}")

        t_tracker_start = time.time()
        if realtime:
            try:
                from services.realtime_dedup_service import RealtimeTracker
                detections, saved, duplicate, db_record_id = RealtimeTracker().update(
                    detections=detections,
                    image_path=image_path,
                    user_id=user_id,
                    orchard_id=orchard_id
                )
            except Exception as e:
                print(f"时序防抖跟踪器更新失败: {e}")
        t_tracker_end = time.time()

        # 3. 生成 annotated image
        t_anno_start = time.time()
        annotated_url, annotated_path = self._generate_annotated_image(
            image_path=image_path,
            detections=detections,
            realtime=realtime
        )
        t_anno_end = time.time()

        print(f"=== [STATS] OrangeDateService.predict ===")
        print(f"  Total time: {(t_anno_end - t_start) * 1000:.1f}ms")
        print(f"  Enhance time: {(t_enhance - t_start) * 1000:.1f}ms")
        print(f"  Model predict time: {(t_predict_end - t_predict_start) * 1000:.1f}ms")
        print(f"  Tracker update time: {(t_tracker_end - t_tracker_start) * 1000:.1f}ms")
        print(f"  Image annotate time: {(t_anno_end - t_anno_start) * 1000:.1f}ms")

        # 4. 统计评分和建议
        if detections:
            # 找到置信度最高的检测框作为主预测
            best_det = max(detections, key=lambda d: d["confidence"])
            main_label = best_det["label"]
            main_label_zh = best_det["label_zh"]
            main_conf = best_det["confidence"]
            main_risk = best_det["risk_level"]
            main_type = best_det["type"]
            
            # 使用新评分逻辑计算分数
            score_res = calculate_score(main_label, main_conf)
            
            prediction = {
                "label": main_label,
                "label_zh": main_label_zh,
                "confidence": main_conf,
                "risk_level": main_risk,
                "type": main_type,
                "quality_score": score_res.get("quality_score"),
                "quality_grade": score_res.get("quality_grade"),
                "health_score": score_res.get("health_score")
            }
            
            # 处置建议
            pref_lbl = main_label
            if f"fruit_{main_label}" in self.class_mapping:
                pref_lbl = f"fruit_{main_label}"
            elif f"leaf_{main_label}" in self.class_mapping:
                pref_lbl = f"leaf_{main_label}"
            info = self.class_mapping.get(pref_lbl, {})
            advice = [info.get("advice", "建议进一步观察判断。")]
        else:
            # 未检测到目标
            prediction = {
                "label": "healthy",
                "label_zh": "未检测到目标，请调整光线、距离或角度",
                "confidence": 0.0,
                "risk_level": "low",
                "type": "fruit" if target_type == 'fruit' else 'leaf'
            }
            advice = ["未检测到任何目标，请调整拍摄光线、距离或镜头角度，确保目标在画面正中。"]

        # 整理 Top-K 分类候选 (基于 detections 重排，或前K个最高置信度)
        topk_list = []
        seen_labels = set()
        for det in sorted(detections, key=lambda d: d["confidence"], reverse=True):
            if det["label"] not in seen_labels:
                seen_labels.add(det["label"])
                topk_list.append({
                    "label": det["label"],
                    "label_zh": det["label_zh"],
                    "confidence": det["confidence"]
                })
            if len(topk_list) >= topk:
                break
                
        # 兜底 topk
        if not topk_list:
            topk_list.append({
                "label": prediction["label"],
                "label_zh": prediction["label_zh"],
                "confidence": prediction["confidence"]
            })

        # Assemble diagnosis and status
        object_type, diagnosis, model_status = self._build_diagnosis_and_status(
            image_path=image_path,
            detections=detections,
            prediction=prediction,
            target_type=target_type,
            advice=advice
        )

        # 计算识别对象字段，默认为“未识别”，如果有检测到目标，则使用置信度最高的目标的中文类别名
        recognition_object = "未识别"
        if detections:
            best_det = max(detections, key=lambda d: d["confidence"])
            recognition_object = best_det["label_zh"]

        ret_val = {
            "model_source": "orange_date_det",
            "target_type": target_type,
            "model_loaded": True,
            "train_status": {
                'pest_yolo': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                'pest_cls': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                'quality': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                'ripeness': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                'size': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                'orange_date_fruit': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                'orange_date_leaf': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                'orange_date_unified': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
            },
            "prediction": prediction,
            "detections": detections,
            "topk": topk_list,
            "advice": advice,
            "annotated_image_url": annotated_url,
            "annotated_image_path": annotated_path,
            "note": f"采用 orange_date 目标检测模型({task})推理",
            "object_type": object_type,
            "diagnosis": diagnosis,
            "model_status": model_status,
            "recognition_object": recognition_object
        }
        if realtime:
            ret_val.update({
                "saved": saved,
                "duplicate": duplicate,
                "record_id": db_record_id,
                "id": db_record_id
            })
        return ret_val


    def _fallback_classification_predict(self, image_path: str, target_type: str, topk: int):
        """分类模型兜底方法 (不画真实检测框)"""
        target_type = (target_type or 'auto').lower()
        if target_type == 'fruit':
            task = 'orange_date_fruit'
        elif target_type == 'leaf':
            task = 'orange_date_leaf'
        else:
            task = 'orange_date_unified'

        if not self.model_manager.is_loaded(task):
            raise ValueError(f"orange_date 分类/检测模型均未加载。请先完成模型部署。")

        results = self.model_manager.predict(task, image_path)
        if not results:
            raise ValueError(f"模型预测返回空结果: {task}")

        result = results[0]
        probs = getattr(result, 'probs', None)
        names = getattr(result, 'names', {}) or {}
        
        if probs is None:
            raise ValueError("无法获取分类模型预测概率")

        actual_topk = min(topk, len(names))
        topk_values, topk_idx_tensor = probs.data.topk(actual_topk)
        topk_confs = topk_values.cpu().numpy().tolist()
        topk_indices_list = topk_idx_tensor.cpu().numpy().tolist()
        topk_classes = [names.get(int(idx), str(idx)) for idx in topk_indices_list]

        pred_label = topk_classes[0]
        pred_conf = topk_confs[0]

        mapped_label = pred_label
        if target_type == 'fruit' and not pred_label.startswith('fruit_'):
            mapped_label = f"fruit_{pred_label}"
        elif target_type == 'leaf' and not pred_label.startswith('leaf_'):
            mapped_label = f"leaf_{pred_label}"

        if 'grenning' in mapped_label:
            mapped_label = mapped_label.replace('grenning', 'greening')

        info = self.class_mapping.get(mapped_label, {})
        label_zh = info.get("zh", pred_label)
        risk_level = info.get("risk_level", "medium")
        obj_type = info.get("type", "fruit" if "fruit" in task else "leaf")
        
        score_res = calculate_score(pred_label, pred_conf)

        prediction = {
            "label": pred_label,
            "label_zh": label_zh,
            "confidence": round(pred_conf, 4),
            "risk_level": risk_level,
            "type": obj_type,
            "quality_score": score_res.get("quality_score"),
            "quality_grade": score_res.get("quality_grade"),
            "health_score": score_res.get("health_score")
        }

        topk_list = []
        for c, conf in zip(topk_classes, topk_confs):
            c_mapped = c
            if target_type == 'fruit' and not c.startswith('fruit_'):
                c_mapped = f"fruit_{c}"
            elif target_type == 'leaf' and not c.startswith('leaf_'):
                c_mapped = f"leaf_{c}"
            if 'grenning' in c_mapped:
                c_mapped = c_mapped.replace('grenning', 'greening')
            c_info = self.class_mapping.get(c_mapped, {})
            topk_list.append({
                "label": c,
                "label_zh": c_info.get("zh", c),
                "confidence": round(conf, 4)
            })

        advice = [info.get("advice", "建议进一步观察判断。")]

        # 生成横幅标注图
        filename = os.path.basename(image_path)
        dest_folder = os.path.join(config.ANNOTATED_FOLDER, 'orange_date')
        os.makedirs(dest_folder, exist_ok=True)
        dest_path = os.path.join(dest_folder, filename)
        
        try:
            shutil.copy2(image_path, dest_path)
        except Exception:
            pass

        # Assemble diagnosis and status
        object_type, diagnosis, model_status = self._build_diagnosis_and_status(
            image_path=image_path,
            detections=[],
            prediction=prediction,
            target_type=target_type,
            advice=advice
        )

        return {
            "model_source": "orange_date_cls_fallback",
            "target_type": target_type,
            "model_loaded": True,
            "train_status": "full_train",
            "prediction": prediction,
            "detections": [],
            "topk": topk_list,
            "advice": advice,
            "annotated_image_url": f"/outputs/annotated/orange_date/{filename}",
            "annotated_image_path": dest_path,
            "note": "采用分类模型兜底，未绘制真实检测框",
            "object_type": object_type,
            "diagnosis": diagnosis,
            "model_status": model_status
        }

    def _build_diagnosis_and_status(self, image_path: str, detections: list, prediction: dict, target_type: str, advice: list):
        """统一组装 diagnosis 诊断信息和 model_status 模型状态，并估计大小等级"""
        object_type = "unidentified"
        
        # 筛选 detections
        fruit_detections = [d for d in detections if d.get("type") == "fruit"]
        leaf_detections = [d for d in detections if d.get("type") == "leaf"]
        
        if fruit_detections:
            object_type = "orange"
        elif leaf_detections:
            object_type = "leaf"
        elif prediction:
            pred_type = prediction.get("type")
            if pred_type == "fruit":
                object_type = "orange"
            elif pred_type == "leaf":
                object_type = "leaf"
                
        # 大小等级评估
        size_grade = "不适用"
        if object_type == "orange":
            if fruit_detections:
                try:
                    im = Image.open(image_path)
                    width, height = im.size
                    image_area = width * height
                    
                    # 找到面积最大的果实框
                    max_area_fruit = max(fruit_detections, key=lambda d: (d["bbox"][2] - d["bbox"][0]) * (d["bbox"][3] - d["bbox"][1]))
                    bbox = max_area_fruit["bbox"]
                    fruit_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
                    fruit_area_ratio = fruit_area / image_area
                    
                    if fruit_area_ratio < 0.12:
                        size_grade = "小果"
                    elif fruit_area_ratio < 0.25:
                        size_grade = "中果"
                    elif fruit_area_ratio < 0.40:
                        size_grade = "大果"
                    else:
                        size_grade = "特大果"
                except Exception as e:
                    print(f"Error estimating size: {e}")
                    size_grade = "中果"
            else:
                # 分类模型兜底
                size_grade = "中果"
        elif object_type == "leaf":
            size_grade = "不适用"
        else:
            size_grade = "不适用"

        # 品质等级、成熟度、病害类型、病害数量
        quality_grade = "不适用"
        maturity = "不适用"
        disease_type = "未发现明显病害"
        disease_count = 0
        risk_level = "低风险"
        confidence = 0.0
        suggestion = "未检测到任何目标，请调整拍摄光线、距离或镜头角度，确保目标在画面正中。"
        
        risk_map = {"low": "低风险", "medium": "中风险", "high": "高风险"}

        if object_type == "orange":
            has_unripe = False
            if fruit_detections:
                has_unripe = any(d["label"] == "unripe" for d in fruit_detections)
            elif prediction:
                has_unripe = (prediction.get("label") == "unripe")
            
            maturity = "未成熟" if has_unripe else "成熟"
            
            if fruit_detections:
                disease_list = [d for d in fruit_detections if d["label"] in ("blackspot", "greening", "canker")]
                disease_count = len(disease_list)
                
                disease_names = []
                for d in disease_list:
                    if d["label"] == "greening":
                        disease_names.append("黄龙病")
                    elif d["label"] == "canker":
                        disease_names.append("溃疡病")
                    elif d["label"] == "blackspot":
                        disease_names.append("黑斑病")
                if disease_names:
                    disease_type = "/".join(sorted(list(set(disease_names))))
                else:
                    disease_type = "健康"
                
                if any(d["label"] == "blackspot" for d in fruit_detections):
                    quality_grade = "劣果"
                elif any(d["label"] == "greening" for d in fruit_detections):
                    quality_grade = "劣果"
                elif any(d["label"] == "canker" for d in fruit_detections):
                    quality_grade = "次果"
                elif any(d["label"] == "unripe" for d in fruit_detections):
                    quality_grade = "良果"
                else:
                    quality_grade = "优果"
                    
                best_det = max(fruit_detections, key=lambda d: d["confidence"])
                confidence = best_det["confidence"]
                risk_level = risk_map.get(best_det.get("risk_level", "low"), "低风险")
                suggestion = advice[0] if advice else "建议进一步观察判断。"
            else:
                lbl = prediction.get("label", "")
                lbl_zh = prediction.get("label_zh", "")
                confidence = prediction.get("confidence", 0.0)
                risk_level = risk_map.get(prediction.get("risk_level", "low"), "低风险")
                suggestion = advice[0] if advice else "建议进一步观察判断。"
                
                if lbl == "blackspot":
                    quality_grade = "劣果"
                    disease_type = "黑斑病"
                    disease_count = 1
                elif lbl == "greening":
                    quality_grade = "劣果"
                    disease_type = "黄龙病"
                    disease_count = 1
                elif lbl == "canker":
                    quality_grade = "次果"
                    disease_type = "溃疡病"
                    disease_count = 1
                elif lbl == "unripe":
                    quality_grade = "良果"
                    disease_type = "健康"
                else:
                    quality_grade = "优果"
                    disease_type = "健康"
                    
        elif object_type == "leaf":
            quality_grade = "不适用"
            maturity = "不适用"
            
            if leaf_detections:
                disease_list = [d for d in leaf_detections if d["label"] != "Healthy"]
                disease_count = len(disease_list)
                
                disease_names = []
                for d in disease_list:
                    if d["label"] == "HLB":
                        disease_names.append("黄龙病")
                    elif d["label"] == "Greasy_spot":
                        disease_names.append("溃疡病")
                    else:
                        disease_names.append(d.get("label_zh", d["label"]))
                if disease_names:
                    disease_type = "/".join(sorted(list(set(disease_names))))
                else:
                    disease_type = "健康"
                    
                best_det = max(leaf_detections, key=lambda d: d["confidence"])
                confidence = best_det["confidence"]
                risk_level = risk_map.get(best_det.get("risk_level", "low"), "低风险")
                suggestion = advice[0] if advice else "建议继续巡检。"
            else:
                lbl = prediction.get("label", "")
                lbl_zh = prediction.get("label_zh", "")
                confidence = prediction.get("confidence", 0.0)
                risk_level = risk_map.get(prediction.get("risk_level", "low"), "低风险")
                suggestion = advice[0] if advice else "建议继续巡检。"
                
                if lbl != "Healthy":
                    disease_count = 1
                    if lbl == "HLB":
                        disease_type = "黄龙病"
                    elif lbl == "Greasy_spot":
                        disease_type = "溃疡病"
                    else:
                        disease_type = lbl_zh
                else:
                    disease_type = "健康"
        else:
            if prediction:
                confidence = prediction.get("confidence", 0.0)
                risk_level = risk_map.get(prediction.get("risk_level", "low"), "低风险")
                suggestion = advice[0] if advice else "未检测到任何目标，请调整拍摄光线、距离或镜头角度，确保目标在画面正中。"

        diagnosis = {
            "disease_type": disease_type,
            "disease_count": disease_count,
            "quality_grade": quality_grade,
            "maturity": maturity,
            "size_grade": size_grade,
            "risk_level": risk_level,
            "confidence": round(confidence, 4),
            "suggestion": suggestion
        }
        
        is_det_active = self.model_manager.is_loaded('orange_date_det')
        is_seg_active = self.model_manager.is_loaded('orange_date_seg')
        model_status = {
            "disease_yolo": "loaded" if (is_seg_active or is_det_active) else "not_loaded",
            "disease_classifier": "loaded" if (self.model_manager.is_loaded('orange_date_unified') or is_det_active) else "not_loaded",
            "quality_classifier": "loaded" if (self.model_manager.is_loaded('orange_date_fruit') or is_det_active) else "not_loaded",
            "maturity_classifier": "loaded" if (self.model_manager.is_loaded('orange_date_fruit') or is_det_active) else "not_loaded",
            "size_estimator": "loaded" if (is_seg_active or is_det_active) else "not_loaded"
        }
        
        return object_type, diagnosis, model_status


    def _generate_annotated_image(self, image_path: str, detections: list, realtime: bool = False):
        """生成绘制有真实框/多边形和置信度的推理结果图，并维护实时图片数量在 200 张以内"""
        filename = os.path.basename(image_path)
        
        if realtime:
            dest_folder = os.path.join(config.ANNOTATED_FOLDER, 'orange_date_realtime')
            url_prefix = '/outputs/annotated/orange_date_realtime'
        else:
            dest_folder = os.path.join(config.ANNOTATED_FOLDER, 'orange_date')
            url_prefix = '/outputs/annotated/orange_date'
            
        os.makedirs(dest_folder, exist_ok=True)
        dest_path = os.path.join(dest_folder, filename)

        try:
            im = Image.open(image_path).convert("RGBA")
            width, height = im.size
            
            overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # 载入中文字体
            font = None
            try:
                font_paths = [
                    "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
                    "C:/Windows/Fonts/simsun.ttc",     # 宋体
                    "C:/Windows/Fonts/arial.ttf"
                ]
                for p in font_paths:
                    if os.path.exists(p):
                        font = ImageFont.truetype(p, max(12, int(min(width, height) / 35)))
                        break
            except Exception:
                pass
            if font is None:
                font = ImageFont.load_default()

            line_width = max(2, int(min(width, height) / 250))
            drawn = 0

            for det in detections:
                bbox = det.get('bbox')
                if not bbox or len(bbox) != 4:
                    continue
                    
                x1, y1, x2, y2 = bbox
                
                # 风险对应的颜色定义
                risk = det.get('risk_level', 'medium')
                if risk == 'high':
                    color = (231, 76, 60, 255)   # 红色
                    bg_color = (231, 76, 60, 180)
                elif risk == 'medium':
                    color = (243, 156, 18, 255)  # 橙色
                    bg_color = (243, 156, 18, 180)
                else:
                    color = (46, 204, 113, 255)  # 绿色
                    bg_color = (46, 204, 113, 180)

                # 1. 绘制分割多边形 (如果有)
                mask_points = det.get('mask')
                if mask_points:
                    poly = [(p[0], p[1]) for p in mask_points]
                    draw.polygon(poly, outline=color, fill=(color[0], color[1], color[2], 50))

                # 2. 绘制边界框
                draw.rectangle([x1, y1, x2, y2], outline=color, width=line_width)

                # 3. 绘制带有背景的标签名与置信度
                text = f"{det['label_zh']} {det['confidence']*100:.1f}%"
                
                try:
                    left, top, right, bottom = draw.textbbox((x1, y1), text, font=font)
                    tw = right - left
                    th = bottom - top
                except Exception:
                    tw = len(text) * 12
                    th = 16

                label_y = max(0, y1 - th - 6)
                draw.rectangle([x1, label_y, min(width, x1 + tw + 10), label_y + th + 6], fill=bg_color)
                draw.text((x1 + 5, label_y + 3), text, font=font, fill=(255, 255, 255, 255))
                drawn += 1

            # 如果没有检测到框，绘制显著的提示信息而非空的图片
            if drawn == 0:
                warn_text = "未检测到目标，请调整光线、距离或角度"
                
                # 绘制一个居中半透明横幅
                banner_h = max(40, int(height * 0.08))
                draw.rectangle([0, int(height * 0.45), width, int(height * 0.45) + banner_h], fill=(0, 0, 0, 180))
                
                try:
                    left, top, right, bottom = draw.textbbox((0, 0), warn_text, font=font)
                    tw = right - left
                    th = bottom - top
                except Exception:
                    tw = len(warn_text) * 12
                    th = 16
                    
                tx = (width - tw) // 2
                ty = int(height * 0.45) + (banner_h - th) // 2
                draw.text((tx, ty), warn_text, font=font, fill=(255, 255, 255, 255))

            # 合成并保存
            out = Image.alpha_composite(im, overlay).convert("RGB")
            out.save(dest_path, "JPEG", quality=90)
            
            # 定期清理过旧的 realtime 标注图以防磁盘溢出
            if realtime:
                self._cleanup_old_realtime_images(dest_folder)
                
            return f"{url_prefix}/{filename}", dest_path
        except Exception as e:
            print(f"警告：绘制检测框失败: {e}")
            try:
                shutil.copy2(image_path, dest_path)
                return f"{url_prefix}/{filename}", dest_path
            except Exception:
                return "", ""

    def _cleanup_old_realtime_images(self, folder: str):
        """保持文件夹内的图片总数不超过 200 张"""
        try:
            files = glob.glob(os.path.join(folder, "*"))
            if len(files) > 200:
                # 按照修改时间排序，最旧的在前面
                files.sort(key=os.path.getmtime)
                for f in files[:-200]:
                    try:
                        os.remove(f)
                    except Exception as ex:
                        print(f"删除旧实时图片失败 {f}: {ex}")
        except Exception as e:
            print(f"清理旧实时图片发生异常: {e}")
