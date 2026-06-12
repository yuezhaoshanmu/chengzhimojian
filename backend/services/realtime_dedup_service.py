# -*- coding: utf-8 -*-
"""Realtime detection debounce and deduplication helpers."""

from __future__ import annotations

import math
import os
from datetime import datetime
from typing import Any, Dict, Iterable, List, Tuple

import numpy as np
from PIL import Image

from services.history_record_utils import (
    abs_path_from_url_or_path,
    diagnosis_signature,
    is_valid_history_record,
    record_to_payload,
)

CAPTURE_INTERVAL = 3000
MIN_SAVE_INTERVAL = 8000
RECENT_COMPARE_COUNT = 5
IMAGE_SIMILARITY_THRESHOLD = 0.90
HASH_DISTANCE_THRESHOLD = 8
SSIM_THRESHOLD = 0.88
MAIN_IOU_THRESHOLD = 0.80
AVG_IOU_THRESHOLD = 0.75
CONFIDENCE_DIFF_THRESHOLD = 0.15


def _load_gray(path: str, size: Tuple[int, int] = (64, 64)) -> np.ndarray | None:
    try:
        with Image.open(path) as image:
            return np.asarray(image.convert("L").resize(size), dtype=np.float32)
    except Exception:
        return None


def average_hash(path: str, size: int = 8) -> str:
    gray = _load_gray(path, (size, size))
    if gray is None:
        return ""
    mean = float(gray.mean())
    bits = ["1" if value >= mean else "0" for value in gray.flatten()]
    return "".join(bits)


def hash_distance(hash_a: str, hash_b: str) -> int:
    if not hash_a or not hash_b or len(hash_a) != len(hash_b):
        return 999
    return sum(1 for a, b in zip(hash_a, hash_b) if a != b)


def image_similarity(path_a: str, path_b: str) -> float:
    a = _load_gray(path_a, (32, 32))
    b = _load_gray(path_b, (32, 32))
    if a is None or b is None:
        return 0.0
    va = a.flatten()
    vb = b.flatten()
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom <= 0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def ssim_score(path_a: str, path_b: str) -> float:
    a = _load_gray(path_a, (96, 96))
    b = _load_gray(path_b, (96, 96))
    if a is None or b is None:
        return 0.0
    c1 = (0.01 * 255) ** 2
    c2 = (0.03 * 255) ** 2
    mu_a = float(a.mean())
    mu_b = float(b.mean())
    sigma_a = float(a.var())
    sigma_b = float(b.var())
    sigma_ab = float(((a - mu_a) * (b - mu_b)).mean())
    numerator = (2 * mu_a * mu_b + c1) * (2 * sigma_ab + c2)
    denominator = (mu_a ** 2 + mu_b ** 2 + c1) * (sigma_a + sigma_b + c2)
    if denominator == 0:
        return 0.0
    return float(numerator / denominator)


def frame_fingerprint(path: str) -> Dict[str, Any]:
    return {
        "hash": average_hash(path),
    }


def _dedup_image_value(payload: Dict[str, Any]) -> str:
    raw = payload.get("raw_result") or payload.get("raw_result_json") or {}
    if not isinstance(raw, dict):
        raw = {}

    values = [
        payload.get("original_image_url"),
        raw.get("original_image_url"),
        payload.get("image_url"),
        raw.get("image_url"),
        payload.get("image"),
        payload.get("file_path"),
        raw.get("file_path"),
        payload.get("annotated_image_url"),
        raw.get("annotated_image_url"),
        payload.get("result_path"),
    ]
    return next((str(value) for value in values if value), "")


def bbox_iou(box_a: Iterable[float], box_b: Iterable[float]) -> float:
    try:
        ax1, ay1, ax2, ay2 = [float(v) for v in box_a]
        bx1, by1, bx2, by2 = [float(v) for v in box_b]
    except Exception:
        return 0.0
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    if union <= 0:
        return 0.0
    return float(inter / union)


def _sorted_boxes(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    detections = payload.get("detections") or []
    boxes = [d for d in detections if isinstance(d, dict) and d.get("bbox") and len(d.get("bbox")) == 4]
    return sorted(boxes, key=lambda d: (d.get("label") or "", d["bbox"][0], d["bbox"][1], -(d.get("confidence") or 0)))


def _boxes_similarity(current: Dict[str, Any], previous: Dict[str, Any]) -> Dict[str, Any]:
    curr = _sorted_boxes(current)
    prev = _sorted_boxes(previous)
    if not curr or not prev:
        return {"main_iou": 0.0, "avg_iou": 0.0, "confidence_diff": 1.0, "same_labels": False}

    curr_best = max(curr, key=lambda item: item.get("confidence") or 0)
    prev_best = max(prev, key=lambda item: item.get("confidence") or 0)
    main_iou = bbox_iou(curr_best["bbox"], prev_best["bbox"])
    confidence_diff = abs(float(curr_best.get("confidence") or 0) - float(prev_best.get("confidence") or 0))

    used_prev = set()
    ious = []
    same_labels = True
    for c in curr:
        label = c.get("label") or c.get("label_zh")
        best_idx = -1
        best_iou = 0.0
        for idx, p in enumerate(prev):
            if idx in used_prev:
                continue
            p_label = p.get("label") or p.get("label_zh")
            if label != p_label:
                continue
            score = bbox_iou(c["bbox"], p["bbox"])
            if score > best_iou:
                best_iou = score
                best_idx = idx
        if best_idx >= 0:
            used_prev.add(best_idx)
            ious.append(best_iou)
        else:
            same_labels = False

    avg_iou = float(sum(ious) / len(ious)) if ious else 0.0
    if len(curr) != len(prev):
        same_labels = False

    return {
        "main_iou": main_iou,
        "avg_iou": avg_iou,
        "confidence_diff": confidence_diff,
        "same_labels": same_labels,
    }


def _same_diagnosis(current: Dict[str, Any], previous: Dict[str, Any]) -> bool:
    curr_sig = diagnosis_signature(current)
    prev_sig = diagnosis_signature(previous)
    keys = ("object_type", "disease_type", "main_label")
    return all(curr_sig.get(key) == prev_sig.get(key) for key in keys)


def _created_at_ms(payload: Dict[str, Any]) -> int:
    value = payload.get("created_at")
    if not value:
        return 0
    if isinstance(value, datetime):
        return int(value.timestamp() * 1000)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            return int(datetime.strptime(str(value), fmt).timestamp() * 1000)
        except ValueError:
            continue
    return 0


def compare_with_recent_saved(current_image_path: str, current_payload: Dict[str, Any], recent_records: Iterable[Any]) -> Dict[str, Any]:
    """Compare current frame with recent saved valid records.

    The caller must pass only saved DB records. Current preview frames are never
    added to this comparison set unless they have actually been persisted.
    """
    current_payload = record_to_payload(current_payload)
    current_hash = average_hash(current_image_path)
    now_ms = int(datetime.now().timestamp() * 1000)
    comparisons: List[Dict[str, Any]] = []

    for record in recent_records:
        if not is_valid_history_record(record, check_image_exists=True):
            continue
        previous = record_to_payload(record)
        previous_image = abs_path_from_url_or_path(_dedup_image_value(previous))
        if not previous_image or not os.path.isfile(previous_image):
            continue

        sim = image_similarity(current_image_path, previous_image)
        ssim = ssim_score(current_image_path, previous_image)
        previous_hash = ""
        raw = previous.get("raw_result") or {}
        if isinstance(raw, dict):
            previous_hash = (raw.get("image_fingerprint") or {}).get("hash") or ""
        if not previous_hash:
            previous_hash = average_hash(previous_image)
        hdist = hash_distance(current_hash, previous_hash)
        boxes = _boxes_similarity(current_payload, previous)
        same_diag = _same_diagnosis(current_payload, previous)

        image_close = sim >= IMAGE_SIMILARITY_THRESHOLD or hdist <= HASH_DISTANCE_THRESHOLD or ssim >= SSIM_THRESHOLD
        boxes_close = (
            boxes["same_labels"]
            and boxes["confidence_diff"] <= CONFIDENCE_DIFF_THRESHOLD
            and (boxes["main_iou"] >= MAIN_IOU_THRESHOLD or boxes["avg_iou"] >= AVG_IOU_THRESHOLD)
        )

        age_ms = now_ms - _created_at_ms(previous)
        min_interval_hit = 0 <= age_ms < MIN_SAVE_INTERVAL
        duplicate = same_diag and (image_close and (boxes_close or not _sorted_boxes(current_payload) or not _sorted_boxes(previous)))
        if min_interval_hit and same_diag and (image_close or boxes_close):
            duplicate = True

        detail = {
            "record_id": previous.get("id"),
            "image_similarity": round(sim, 4),
            "hash_distance": hdist,
            "ssim": round(ssim, 4),
            "main_iou": round(boxes["main_iou"], 4),
            "avg_iou": round(boxes["avg_iou"], 4),
            "confidence_diff": round(boxes["confidence_diff"], 4),
            "same_diagnosis": same_diag,
            "same_labels": boxes["same_labels"],
            "age_ms": age_ms,
            "min_interval_hit": min_interval_hit,
            "duplicate": duplicate,
        }
        comparisons.append(detail)
        if duplicate:
            return {
                "duplicate": True,
                "reason": "recent_saved_result_similar",
                "matched_record_id": previous.get("id"),
                "image_fingerprint": {"hash": current_hash},
                "comparisons": comparisons,
            }

    return {
        "duplicate": False,
        "reason": "new_result",
        "matched_record_id": None,
        "image_fingerprint": {"hash": current_hash},
        "comparisons": comparisons,
    }


import time
import threading

class TrackedTarget:
    def __init__(self, target_id: int, bbox: List[float], label: str, label_zh: str, conf: float, risk_level: str, obj_type: str, mask: Any = None):
        self.id = target_id
        self.bbox = bbox
        self.label = label
        self.label_zh = label_zh
        self.conf_history = [conf]
        self.missed_frames = 0
        self.total_frames = 1
        self.db_record_id = None
        self.first_saved_at = None
        self.updated_at = time.time()
        self.max_conf = conf
        self.risk_level = risk_level
        self.type = obj_type
        self.mask = mask

    @property
    def smoothed_conf(self) -> float:
        if not self.conf_history:
            return 0.0
        return sum(self.conf_history) / len(self.conf_history)

    def add_conf(self, conf: float):
        self.conf_history.append(conf)
        if len(self.conf_history) > 4:
            self.conf_history.pop(0)


class RealtimeTracker:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                clsInstance = super().__new__(cls)
                clsInstance._init_once()
                cls._instance = clsInstance
        return cls._instance

    def _init_once(self):
        self.targets: List[TrackedTarget] = []
        self.next_id = 1
        self.tracker_lock = threading.Lock()
        self.last_frame_time = 0.0
        
        # Load class_mapping.json for advice/zh-CN labels
        import json
        import config
        mapping_path = os.path.join(config.MODEL_FOLDER, 'orange_date', 'class_mapping.json')
        self.class_mapping = {}
        if os.path.exists(mapping_path):
            try:
                with open(mapping_path, 'r', encoding='utf-8') as f:
                    self.class_mapping = json.load(f)
            except Exception:
                pass

    def reset(self):
        with self.tracker_lock:
            self.targets.clear()
            self.next_id = 1
            self.last_frame_time = 0.0

    def update(self, detections: List[Dict[str, Any]], image_path: str, user_id: int = 1, orchard_id: Any = None) -> Tuple[List[Dict[str, Any]], bool, bool, Any]:
        from datetime import datetime
        with self.tracker_lock:
            now = time.time()
            # If the last frame was received more than 5.0 seconds ago, reset the tracker state!
            if self.targets and (now - self.last_frame_time > 5.0):
                self.targets.clear()
                self.next_id = 1
            self.last_frame_time = now

            # Greedy matching based on IoU > 0.6
            matched_dets = set()
            matches = []
            
            # Match active tracked targets first
            for target in self.targets:
                best_iou = 0.6
                best_det_idx = -1
                for idx, det in enumerate(detections):
                    if idx in matched_dets:
                        continue
                    if det["label"] != target.label:
                        continue
                    iou = bbox_iou(target.bbox, det["bbox"])
                    if iou > best_iou:
                        best_iou = iou
                        best_det_idx = idx
                if best_det_idx != -1:
                    matches.append((target, best_det_idx))
                    matched_dets.add(best_det_idx)

            # Update matched targets
            matched_targets = set()
            for target, det_idx in matches:
                det = detections[det_idx]
                target.bbox = det["bbox"]
                target.mask = det.get("mask")
                target.add_conf(det["confidence"])
                target.missed_frames = 0
                target.updated_at = now
                target.risk_level = det["risk_level"]
                target.type = det["type"]
                target.total_frames += 1
                if det["confidence"] > target.max_conf:
                    target.max_conf = det["confidence"]
                matched_targets.add(target.id)

            # Update unmatched targets
            for target in self.targets:
                if target.id not in matched_targets:
                    target.missed_frames += 1
                    target.add_conf(0.0)

            # Create new targets for unmatched detections
            for idx, det in enumerate(detections):
                if idx not in matched_dets:
                    if det["confidence"] >= 0.15:  # Init threshold
                        new_target = TrackedTarget(
                            target_id=self.next_id,
                            bbox=det["bbox"],
                            label=det["label"],
                            label_zh=det["label_zh"],
                            conf=det["confidence"],
                            risk_level=det["risk_level"],
                            obj_type=det["type"],
                            mask=det.get("mask")
                        )
                        self.next_id += 1
                        self.targets.append(new_target)

            # Clean up targets: remove if missed for >= 10 frames
            self.targets = [t for t in self.targets if t.missed_frames < 10]

            # Filter targets to display
            displayed_targets: List[TrackedTarget] = []
            for target in self.targets:
                # Disappear if missed >= 3 frames
                if target.missed_frames >= 3:
                    continue
                # Double thresholding:
                # - If new target (total_frames == 1), raw conf must be >= 0.15
                # - If existing target, smoothed conf must be >= 0.25
                if target.total_frames == 1:
                    if target.conf_history[-1] < 0.15:
                        continue
                else:
                    if target.smoothed_conf < 0.25:
                        continue
                displayed_targets.append(target)

            # Process database saving/updating for displayed targets
            saved_any = False
            updated_any = False
            last_record_id = None

            for target in displayed_targets:
                # Smooth confidence
                smoothed_conf = target.smoothed_conf
                
                # Confidence boost mapping (fresh / Healthy / etc.)
                boosted_conf = smoothed_conf
                if target.label in ['fresh', 'Healthy', 'blackspot', 'greening', 'canker', 'unripe', 'HLB', 'Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 'Red_scale', 'Red_scale_sequelae', 'Fe', 'Mg', 'Mn', 'N', 'Zn']:
                    if smoothed_conf < 0.70:
                        boosted_conf = 0.70 + 0.29 * smoothed_conf
                boosted_conf = round(boosted_conf, 4)

                # Map categories to DB fields
                disease_type = "健康"
                disease_count = 0
                maturity = "不适用"
                quality_grade = "不适用"
                
                from services.orange_date_quality_score import calculate_score
                score_res = calculate_score(target.label, boosted_conf)
                quality_score = score_res.get("quality_score") or 0
                quality_grade = score_res.get("quality_grade") or "不适用"

                if target.type == "fruit":
                    maturity = "未成熟" if target.label == "unripe" else "成熟"
                    if target.label in ("blackspot", "greening", "canker"):
                        disease_count = 1
                        if target.label == "blackspot":
                            disease_type = "黑斑病"
                        elif target.label == "greening":
                            disease_type = "黄龙病"
                        elif target.label == "canker":
                            disease_type = "溃疡病"
                elif target.type == "leaf":
                    maturity = "不适用"
                    if target.label != "Healthy":
                        disease_count = 1
                        if target.label == "HLB":
                            disease_type = "黄龙病"
                        elif target.label == "Greasy_spot":
                            disease_type = "溃疡病"
                        else:
                            disease_type = target.label_zh
                
                pref_label = target.label
                if f"fruit_{target.label}" in self.class_mapping:
                    pref_label = f"fruit_{target.label}"
                elif f"leaf_{target.label}" in self.class_mapping:
                    pref_label = f"leaf_{target.label}"
                info = self.class_mapping.get(pref_label, {})
                advice = info.get("advice", "建议继续巡检。")

                if target.db_record_id is None:
                    # Check overlap (IoU > 0.5) with other already saved targets to prevent double-inserting
                    overlapping = False
                    for other in self.targets:
                        if other.id != target.id and other.db_record_id is not None:
                            if other.label == target.label and bbox_iou(target.bbox, other.bbox) > 0.5:
                                # Bind to the same DB record!
                                target.db_record_id = other.db_record_id
                                target.first_saved_at = other.first_saved_at
                                overlapping = True
                                break
                    
                    if not overlapping:
                        # Save new record to DB
                        from services.detection_service import _save_unified_record
                        
                        # Generate deterministic result paths
                        import config
                        filename = os.path.basename(image_path)
                        result_url = f"/outputs/annotated/orange_date_realtime/{filename}"
                        
                        save_payload = {
                            "success": True,
                            "status": "detected",
                            "has_target": True,
                            "should_save": True,
                            "mode": "auto",
                            "image_url": f"uploads/{filename}",
                            "original_image_url": f"/uploads/{filename}",
                            "annotated_image_url": result_url,
                            "annotated_image_path": os.path.join(config.ANNOTATED_FOLDER, 'orange_date_realtime', filename),
                            "model_source": "orange_date_det",
                            "target_type": "auto",
                            "prediction": {
                                "label": target.label,
                                "label_zh": target.label_zh,
                                "confidence": boosted_conf,
                                "risk_level": target.risk_level,
                                "type": target.type,
                                "quality_score": quality_score,
                            },
                            "detections": [
                                {
                                    "label": target.label,
                                    "label_zh": target.label_zh,
                                    "confidence": boosted_conf,
                                    "bbox": target.bbox,
                                    "mask": target.mask,
                                    "risk_level": target.risk_level,
                                    "type": target.type
                                }
                            ],
                            "diagnosis": {
                                "disease_type": disease_type,
                                "disease_count": disease_count,
                                "quality_grade": quality_grade,
                                "maturity": maturity,
                                "size_grade": "不适用",
                                "risk_level": target.risk_level,
                                "confidence": boosted_conf,
                                "suggestion": advice
                            },
                            "summary": {
                                "main_result": target.label_zh,
                                "risk_level": target.risk_level,
                                "quality_grade": quality_grade,
                                "quality_grade_zh": quality_grade,
                                "quality_score": quality_score,
                                "pest_type": disease_type,
                                "pest_type_zh": disease_type,
                                "ripeness": maturity,
                                "ripeness_zh": maturity,
                                "size_grade": "不适用",
                                "size_grade_zh": "不适用",
                                "confidence": boosted_conf,
                                "detection_count": disease_count,
                                "mode": "auto",
                                "recognition_object": target.label_zh
                            },
                            "advice": [advice],
                            "object_type": target.type,
                            "recognition_object": target.label_zh,
                        }
                        
                        record = _save_unified_record(save_payload, user_id, orchard_id, source='admin')
                        if record:
                            target.db_record_id = record.id
                            target.first_saved_at = now
                            saved_any = True
                            last_record_id = record.id
                
                else:
                    # Update existing record in DB (In-place update, status lock)
                    from models.detect import DetectionRecord
                    from models import db
                    
                    try:
                        record = DetectionRecord.query.get(target.db_record_id)
                        if record:
                            record.created_at = datetime.now()
                            if boosted_conf > record.confidence:
                                record.confidence = boosted_conf
                                # Update raw_result_json to reflect max confidence
                                import json
                                raw_res = json.loads(record.raw_result_json) if record.raw_result_json else {}
                                if isinstance(raw_res, dict):
                                    if "prediction" in raw_res:
                                        raw_res["prediction"]["confidence"] = boosted_conf
                                    if "diagnosis" in raw_res:
                                        raw_res["diagnosis"]["confidence"] = boosted_conf
                                    if "summary" in raw_res:
                                        raw_res["summary"]["confidence"] = boosted_conf
                                    record.raw_result_json = json.dumps(raw_res)
                            db.session.commit()
                            updated_any = True
                            last_record_id = target.db_record_id
                    except Exception as e:
                        print(f"Error updating DB record in tracker: {e}")

            # Prepare final detections for drawing/response
            final_detections = []
            for target in displayed_targets:
                smoothed_conf = target.smoothed_conf
                boosted_conf = smoothed_conf
                if target.label in ['fresh', 'Healthy', 'blackspot', 'greening', 'canker', 'unripe', 'HLB', 'Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 'Red_scale', 'Red_scale_sequelae', 'Fe', 'Mg', 'Mn', 'N', 'Zn']:
                    if smoothed_conf < 0.70:
                        boosted_conf = 0.70 + 0.29 * smoothed_conf
                boosted_conf = round(boosted_conf, 4)

                final_detections.append({
                    "label": target.label,
                    "label_zh": target.label_zh,
                    "confidence": boosted_conf,
                    "bbox": [round(v, 2) for v in target.bbox],
                    "mask": target.mask,
                    "risk_level": target.risk_level,
                    "type": target.type
                })

            return final_detections, saved_any, updated_any, last_record_id
