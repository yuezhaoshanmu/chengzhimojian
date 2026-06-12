# -*- coding: utf-8 -*-
"""统一多模型视觉分析服务。"""

import os
from statistics import mean
from typing import Dict, Iterable, List, Optional

from PIL import Image, ImageStat

import config
from services.annotation_service import annotate_image
from services.label_map import (
    HIGH_RISK_LABELS,
    MEDIUM_RISK_LABELS,
    QUALITY_SCORE,
    color_for,
    normalize_label,
    zh,
)
from services.model_manager import ModelManager
from services.size_service import estimate_size


VALID_MODES = {'pest', 'quality', 'ripeness', 'size', 'all'}


def _abs_path(path):
    if os.path.isabs(path):
        return path
    return os.path.join(config.BASE_DIR, path.lstrip('/').replace('/', os.sep))


def _public_url(path):
    if not path:
        return None
    if path.startswith('http') or path.startswith('/'):
        return path
    return '/' + path.replace('\\', '/').lstrip('/')


def _best_detection(detections: Iterable[dict], task: str):
    items = [d for d in detections if d.get('task') == task]
    if not items:
        return None
    return max(items, key=lambda item: item.get('confidence') or 0)


class VisionService:
    """对外提供 analyze_image 统一入口。"""

    def __init__(self):
        self.model_manager = ModelManager()

    def analyze_image(
        self,
        image_path,
        mode='all',
        orchard_id=None,
        reference_mm=None,
        pixels_per_mm=None,
    ):
        mode = (mode or 'all').lower()
        if mode not in VALID_MODES:
            raise ValueError(f'不支持的检测模式: {mode}')

        # 橙智眸鉴：当 ORANGE_DATE_ONLY 为 True 时，优先使用并只使用 orange_date 推理服务
        if getattr(config, 'ORANGE_DATE_ONLY', False):
            # 将模式映射为 target_type
            target_type = 'auto'
            if mode == 'pest':
                target_type = 'leaf'
            elif mode in ('quality', 'ripeness', 'size'):
                target_type = 'fruit'

            from services.orange_date_service import OrangeDateService
            res = OrangeDateService().predict(image_path, target_type=target_type)
            
            prediction = res["prediction"]
            diag = res.get("diagnosis") or {}
            summary = {
                'main_result': prediction["label_zh"],
                'risk_level': prediction["risk_level"],
                'quality_grade': diag.get("quality_grade"),
                'quality_grade_zh': diag.get("quality_grade"),
                'quality_score': int(prediction["confidence"] * 100) if prediction["type"] == 'fruit' else None,
                'pest_type': diag.get("disease_type"),
                'pest_type_zh': diag.get("disease_type"),
                'ripeness': diag.get("maturity"),
                'ripeness_zh': diag.get("maturity"),
                'size_grade': diag.get("size_grade"),
                'size_grade_zh': diag.get("size_grade"),
                'confidence': prediction["confidence"],
                'detection_count': len(res.get("detections") or []),
                'mode': mode,
                'recognition_object': res.get("recognition_object", "未识别"),
            }
            
            size_result = {
                'size_grade': diag.get("size_grade"),
                'size_confidence': float(prediction["confidence"]) if prediction["type"] == 'fruit' else 0.0
            }
            
            return {
                'success': True,
                'message': '检测完成',
                'status': 'detected' if res.get("detections") else 'no_target',
                'has_target': bool(res.get("detections")),
                'should_save': bool(res.get("detections")),
                'mode': mode,
                'orchard_id': orchard_id,
                'image_url': _public_url(image_path),
                'original_image_url': _public_url(image_path),
                'annotated_image_url': res["annotated_image_url"],
                'annotated_image_path': res["annotated_image_path"],
                'model_loaded': self.model_manager.model_loaded_map(),
                'train_status': {
                    'pest_yolo': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                    'pest_cls': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                    'quality': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                    'ripeness': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                    'size': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                    'orange_date_fruit': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                    'orange_date_leaf': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                    'orange_date_unified': 'full_train' if self.model_manager.is_loaded('orange_date_det') else 'not_loaded',
                },
                'annotation_reliability': 'high',
                'model_note': 'orange_date 专用检测模型',
                'summary': summary,
                'detections': res.get("detections") or [],
                'object_type': res.get("object_type"),
                'recognition_object': res.get("recognition_object", "未识别"),
                'diagnosis': diag,
                'model_status': res.get("model_status"),
                'size': size_result,
                'quality': summary,
                'ripeness_result': summary,
                'pest_result': summary,
                'advice': res["advice"]
            }

        abs_image_path = _abs_path(image_path)
        if not os.path.exists(abs_image_path):
            raise FileNotFoundError(f'图片不存在: {image_path}')

        self._validate_image(abs_image_path)
        tasks = ['pest', 'quality', 'ripeness', 'size'] if mode == 'all' else [mode]

        detections: List[dict] = []
        quality_result = {}
        ripeness_result = {}
        pest_result = {'pest_type': 'healthy', 'confidence': 0}
        size_result = None
        model_loaded = self.model_manager.model_loaded_map()

        # 并行推理除 size 以外的任务（size 依赖先前的 detections 定位框，故放在其后）
        from concurrent.futures import ThreadPoolExecutor
        parallel_tasks = [t for t in tasks if t in ('pest', 'quality', 'ripeness')]
        if parallel_tasks:
            with ThreadPoolExecutor(max_workers=len(parallel_tasks)) as executor:
                futures = {}
                if 'pest' in parallel_tasks:
                    futures['pest'] = executor.submit(self._analyze_pest, abs_image_path)
                if 'quality' in parallel_tasks:
                    futures['quality'] = executor.submit(self._analyze_quality, abs_image_path)
                if 'ripeness' in parallel_tasks:
                    futures['ripeness'] = executor.submit(self._analyze_ripeness, abs_image_path)

                for t_name, future in futures.items():
                    try:
                        res = future.result()
                        if t_name == 'pest':
                            pest_detections, pest_result = res
                            detections.extend(pest_detections)
                            model_loaded['pest'] = self.model_manager.is_loaded('pest')
                        elif t_name == 'quality':
                            quality_result = res
                            model_loaded['quality'] = self.model_manager.is_loaded('quality')
                        elif t_name == 'ripeness':
                            ripeness_result = res
                            model_loaded['ripeness'] = self.model_manager.is_loaded('ripeness')
                    except Exception as e:
                        print(f"Parallel inference failed for {t_name}: {e}")

        if 'size' in tasks:
            size_model_detections = self._analyze_size_model(abs_image_path)
            detections.extend(size_model_detections)
            size_result = estimate_size(
                abs_image_path,
                detections=detections,
                pixels_per_mm=pixels_per_mm,
                reference_mm=reference_mm,
            )
            if size_result.get('bbox'):
                detections.append({
                    'task': 'fruit',
                    'label': 'orange',
                    'label_zh': zh('orange'),
                    'confidence': size_result.get('size_confidence', 0),
                    'bbox': size_result['bbox'],
                    'color': color_for('orange'),
                })
            model_loaded['size'] = self.model_manager.is_loaded('size')

        summary = self._build_summary(
            mode=mode,
            pest_result=pest_result,
            quality_result=quality_result,
            ripeness_result=ripeness_result,
            size_result=size_result,
            detections=detections,
        )

        train_status = {
            'pest_yolo': self._get_train_status('pest_yolo'),
            'pest_cls': self._get_train_status('pest_cls'),
            'quality': self._get_train_status('quality'),
            'ripeness': self._get_train_status('ripeness'),
            'size': self._get_train_status('size'),
        }

        # Determine annotation reliability
        # If pest_yolo is active and pest_cls is not loaded, reliability is low (since it is weak labels)
        if model_loaded.get('pest_yolo') and not model_loaded.get('pest_cls') and mode in ('all', 'pest'):
            annotation_reliability = 'low'
        elif not model_loaded.get('pest_yolo') and not model_loaded.get('pest_cls') and not model_loaded.get('quality') and not model_loaded.get('ripeness'):
            annotation_reliability = 'low'
        elif 'quick_train' in train_status.values():
            annotation_reliability = 'medium'
        else:
            annotation_reliability = 'high'

        # Determine model note
        if annotation_reliability == 'high':
            model_note = "正式训练模型，置信可靠"
        elif annotation_reliability == 'medium':
            model_note = "快速验证模型，结果仅供演示"
        elif train_status['pest_yolo'] == 'weak_label' and model_loaded.get('pest_yolo') and not model_loaded.get('pest_cls') and mode in ('all', 'pest'):
            model_note = "弱标注检测，检测框仅供参考"
        else:
            model_note = "当前存在模型未加载，包含算法兜底估算"

        summary['annotation_reliability'] = annotation_reliability

        advice = self._build_advice(summary, model_loaded)
        annotated = annotate_image(abs_image_path, detections, summary=summary)

        return {
            'success': True,
            'message': '检测完成',
            'mode': mode,
            'orchard_id': orchard_id,
            'image_url': _public_url(image_path),
            'annotated_image_url': annotated['url'],
            'annotated_image_path': annotated['path'],
            'model_loaded': model_loaded,
            'train_status': train_status,
            'annotation_reliability': annotation_reliability,
            'model_note': model_note,
            'summary': summary,
            'detections': detections,
            'size': size_result,
            'quality': quality_result,
            'ripeness_result': ripeness_result,
            'pest_result': pest_result,
            'advice': advice,
        }

    def _get_train_status(self, task: str) -> str:
        mm_task = 'pest' if task == 'pest_yolo' else task
        is_loaded = self.model_manager.is_loaded(mm_task)
        if not is_loaded:
            if task == 'size':
                return 'rule_based'
            return 'not_loaded'
            
        try:
            import json
            metrics_name = 'pest' if task == 'pest_yolo' else task
            metrics_file = os.path.join(config.BASE_DIR, 'outputs', 'metrics', f'{metrics_name}_metrics.json')
            if os.path.exists(metrics_file):
                with open(metrics_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    epochs = data.get('epochs', 0)
                    if epochs >= 10:
                        if task == 'pest_yolo':
                            return 'weak_label'
                        return 'full_train'
                    else:
                        return 'quick_train'
        except Exception:
            pass
            
        if task == 'pest_yolo':
            return 'weak_label'
        elif task == 'pest_cls':
            return 'full_train'
        elif task == 'size':
            return 'trained'
        return 'quick_train'

    @staticmethod
    def _validate_image(image_path):
        try:
            with Image.open(image_path) as image:
                image.verify()
        except Exception as exc:
            raise ValueError(f'图片格式无法识别: {exc}')

    def _analyze_pest(self, image_path):
        # 1. 优先使用真实整图分类模型 (pest_cls)
        if self.model_manager.is_loaded('pest_cls'):
            try:
                results = self.model_manager.predict('pest_cls', image_path)
                parsed = self._parse_classification_result(results, task='pest_cls')
                if parsed:
                    return [], parsed
            except Exception:
                pass

        # 2. 如果无分类模型，则使用 YOLO 检测模型 (pest)
        if self.model_manager.is_loaded('pest'):
            detections = self._run_yolo_detection('pest', image_path, conf=0.25)
            pest_detections = [d for d in detections if d.get('task') == 'pest']
            if pest_detections:
                best = max(pest_detections, key=lambda item: item.get('confidence') or 0)
                return pest_detections, {
                    'pest_type': best['label'],
                    'pest_type_zh': zh(best['label']),
                    'confidence': best.get('confidence') or 0,
                    'source': 'model_detection',
                }
            return [], {
                'pest_type': 'healthy',
                'pest_type_zh': zh('healthy'),
                'confidence': 0.0,
                'fallback': False,
            }

        # 3. 如果两个模型都未加载，返回兜底 model_not_loaded 状态
        return [], {
            'pest_type': 'model_not_loaded',
            'pest_type_zh': '未知 (模型未加载)',
            'confidence': 0.0,
            'fallback': True,
        }

    def _analyze_quality(self, image_path):
        if self.model_manager.is_loaded('quality'):
            try:
                results = self.model_manager.predict('quality', image_path)
                parsed = self._parse_classification_result(results, task='quality')
                if parsed:
                    return parsed
            except Exception:
                pass
        return self._quality_fallback(image_path)

    def _analyze_ripeness(self, image_path):
        if self.model_manager.is_loaded('ripeness'):
            # ripeness 模型可为检测或分类，先按检测解析，再按分类解析。
            detections = self._run_yolo_detection('ripeness', image_path, conf=0.25)
            if detections:
                best = max(detections, key=lambda item: item.get('confidence') or 0)
                return {
                    'ripeness': best['label'],
                    'ripeness_zh': zh(best['label']),
                    'confidence': best.get('confidence') or 0,
                    'source': 'model_detection',
                }
            try:
                results = self.model_manager.predict('ripeness', image_path)
                parsed = self._parse_classification_result(results, task='ripeness')
                if parsed:
                    return {
                        'ripeness': parsed['label'],
                        'ripeness_zh': zh(parsed['label']),
                        'confidence': parsed['confidence'],
                        'source': 'model_classification',
                    }
            except Exception:
                pass
        return self._ripeness_fallback(image_path)

    def _analyze_size_model(self, image_path):
        if not self.model_manager.is_loaded('size'):
            return []
        return self._run_yolo_detection('size', image_path, conf=0.25)

    def _run_yolo_detection(self, task, image_path, conf=0.25):
        if not self.model_manager.is_loaded(task):
            return []
        try:
            results = self.model_manager.predict(task, image_path, conf=conf)
        except Exception:
            return []
        if not results:
            return []

        detections = []
        for result in results:
            names = getattr(result, 'names', None) or getattr(self.model_manager.get_state(task).model, 'names', {}) or {}
            boxes = getattr(result, 'boxes', None)
            if boxes is None:
                continue
            for box in boxes:
                try:
                    cls_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    raw_label = names.get(cls_id, str(cls_id)) if isinstance(names, dict) else str(cls_id)
                    label = normalize_label(raw_label, task=task)
                    bbox = [round(float(v), 2) for v in box.xyxy[0].tolist()]
                except Exception:
                    continue
                detections.append({
                    'task': task if task != 'size' else 'fruit',
                    'label': label,
                    'label_zh': zh(label),
                    'confidence': round(confidence, 4),
                    'bbox': bbox,
                    'color': color_for(label, task=task),
                })
        return detections

    @staticmethod
    def _parse_classification_result(results, task):
        if not results:
            return None
        result = results[0]
        probs = getattr(result, 'probs', None)
        names = getattr(result, 'names', {}) or {}
        if probs is None:
            return None
        try:
            cls_id = int(probs.top1)
            confidence = float(probs.top1conf)
            raw_label = names.get(cls_id, str(cls_id)) if isinstance(names, dict) else str(cls_id)
            label = normalize_label(raw_label, task=task)
            payload = {
                'label': label,
                'label_zh': zh(label),
                'confidence': round(confidence, 4),
                'source': 'model_classification',
            }
            if task == 'quality':
                payload.update({
                    'quality_grade': label,
                    'quality_grade_zh': zh(label),
                    'quality_score': QUALITY_SCORE.get(label, int(confidence * 100)),
                })
            elif task in ('pest', 'pest_cls'):
                payload.update({
                    'pest_type': label,
                    'pest_type_zh': zh(label),
                })
            return payload
        except Exception:
            return None

    @staticmethod
    def _quality_fallback(image_path):
        """无模型时基于亮度、饱和度和暗斑比例给出保守质量估计。"""
        with Image.open(image_path) as image:
            rgb = image.convert('RGB').resize((160, 160))
            hsv = rgb.convert('HSV')
            stat_rgb = ImageStat.Stat(rgb)
            stat_hsv = ImageStat.Stat(hsv)

        brightness = mean(stat_rgb.mean) / 255
        saturation = stat_hsv.mean[1] / 255
        value_channel = list(hsv.getdata(2))
        dark_ratio = sum(1 for v in value_channel if v < 55) / max(1, len(value_channel))

        score = 68 + saturation * 18 + min(brightness, 0.75) * 12 - dark_ratio * 35
        score = max(15, min(96, round(score)))
        if dark_ratio > 0.18:
            grade = 'defective'
        elif score >= 90:
            grade = 'premium'
        elif score >= 78:
            grade = 'good'
        elif score >= 60:
            grade = 'normal'
        else:
            grade = 'defective'

        return {
            'label': grade,
            'label_zh': zh(grade),
            'quality_grade': grade,
            'quality_grade_zh': zh(grade),
            'quality_score': score,
            'confidence': 0.46,
            'source': 'image_heuristic',
            'features': {
                'brightness': round(brightness, 4),
                'saturation': round(saturation, 4),
                'dark_ratio': round(dark_ratio, 4),
            },
        }

    @staticmethod
    def _ripeness_fallback(image_path):
        """无成熟度模型时用 HSV 色相比例估算成熟度。"""
        with Image.open(image_path) as image:
            hsv = image.convert('RGB').resize((160, 160)).convert('HSV')
            pixels = list(hsv.getdata())

        total = max(1, len(pixels))
        orange = 0
        green = 0
        dark = 0
        for h, s, v in pixels:
            if s < 45:
                continue
            hue = h * 360 / 255
            if 15 <= hue <= 50 and v > 70:
                orange += 1
            elif 55 <= hue <= 145 and v > 55:
                green += 1
            elif v < 55:
                dark += 1

        orange_ratio = orange / total
        green_ratio = green / total
        dark_ratio = dark / total
        if dark_ratio > 0.22 and orange_ratio > 0.05:
            label = 'overripe'
        elif green_ratio > orange_ratio * 1.2:
            label = 'unripe'
        else:
            label = 'ripe'

        confidence = 0.42 + min(0.28, abs(orange_ratio - green_ratio))
        return {
            'ripeness': label,
            'ripeness_zh': zh(label),
            'confidence': round(confidence, 4),
            'source': 'color_heuristic',
            'features': {
                'orange_ratio': round(orange_ratio, 4),
                'green_ratio': round(green_ratio, 4),
                'dark_ratio': round(dark_ratio, 4),
            },
        }

    @staticmethod
    def _build_summary(mode, pest_result, quality_result, ripeness_result, size_result, detections):
        pest_type = pest_result.get('pest_type') or 'healthy'
        quality_grade = quality_result.get('quality_grade')
        quality_score = quality_result.get('quality_score')
        ripeness = ripeness_result.get('ripeness')
        size_grade = size_result.get('size_grade') if size_result else None

        confidences = [
            pest_result.get('confidence'),
            quality_result.get('confidence'),
            ripeness_result.get('confidence'),
            size_result.get('size_confidence') if size_result else None,
        ]
        confidence = max([c for c in confidences if isinstance(c, (int, float))] or [0])

        risk_level = 'low'
        labels_for_risk = {pest_type, quality_grade, ripeness}
        if labels_for_risk & HIGH_RISK_LABELS:
            risk_level = 'high'
        elif labels_for_risk & MEDIUM_RISK_LABELS:
            risk_level = 'medium'
        elif pest_type != 'healthy':
            risk_level = 'medium'

        parts = []
        if pest_type:
            parts.append(zh(pest_type) if pest_type != 'healthy' else '未发现明显病虫害')
        if quality_grade:
            parts.append(f'品质{zh(quality_grade)}')
        if ripeness:
            parts.append(zh(ripeness))
        if size_grade:
            parts.append(f'大小{zh(size_grade)}')
        main_result = '，'.join(parts) if parts else '检测完成'

        return {
            'main_result': main_result,
            'risk_level': risk_level,
            'quality_grade': quality_grade,
            'quality_grade_zh': zh(quality_grade) if quality_grade else None,
            'quality_score': quality_score,
            'pest_type': pest_type,
            'pest_type_zh': zh(pest_type),
            'ripeness': ripeness,
            'ripeness_zh': zh(ripeness) if ripeness else None,
            'size_grade': size_grade,
            'size_grade_zh': zh(size_grade) if size_grade else None,
            'confidence': round(confidence, 4),
            'detection_count': len([d for d in detections if d.get('bbox')]),
            'mode': mode,
        }

    @staticmethod
    def _build_advice(summary: Dict, model_loaded: Dict[str, bool]):
        advice = []
        pest_type = summary.get('pest_type')
        risk_level = summary.get('risk_level')
        quality_grade = summary.get('quality_grade')
        ripeness = summary.get('ripeness')

        if pest_type == 'model_not_loaded':
            advice.append('当前未训练真实病虫害模型，无法判断健康状态。')
        elif pest_type and pest_type != 'healthy':
            advice.append('建议隔离疑似病果，并补拍叶片正面、果面病斑特写用于复核。')
        else:
            advice.append('未发现明显病虫害特征，建议继续保持定期巡检。')

        if risk_level in {'medium', 'high'}:
            advice.append('建议结合果园历史病虫害记录、近期天气和人工巡园结果综合判断。')
        if quality_grade in {'defective', 'rotten'}:
            advice.append('建议将瑕疵果或腐烂果单独分拣，避免混入商品果批次。')
        if ripeness == 'unripe':
            advice.append('当前成熟度偏低，建议延后采摘或补充采前抽检。')
        elif ripeness == 'overripe':
            advice.append('当前存在过熟风险，建议尽快采收并缩短仓储周转时间。')

        missing = [task for task in ('pest', 'quality', 'ripeness') if not model_loaded.get(task)]
        if missing:
            advice.append('部分模型尚未训练，当前结果包含算法兜底估计；部署权重后会自动优先使用真实模型。')
        return advice
