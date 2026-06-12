# -*- coding: utf-8 -*-
"""Shared validity rules for history, dashboard, and Excel exports."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import config

INVALID_MESSAGE_KEYWORDS = ("未检测到目标", "请调整光线", "请调整距离", "请调整角度", "请调整")
INVALID_OBJECT_TYPES = {"unknown", "unidentified", ""}


def json_loads(value: Any, fallback: Any = None) -> Any:
    if value is None or value == "":
        return fallback
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def to_relative_path(path: Any) -> str:
    if not path:
        return ""
    path_str = str(path).replace("\\", "/")
    if path_str.startswith("http"):
        return path_str
    if "outputs/" in path_str:
        return "outputs/" + path_str.split("outputs/")[-1]
    if "uploads/" in path_str:
        return "uploads/" + path_str.split("uploads/")[-1]
    return path_str.lstrip("/")


def public_url(path: Any) -> str:
    if not path:
        return ""
    path_str = str(path).replace("\\", "/")
    if path_str.startswith(("http://", "https://", "/")):
        return path_str
    return "/" + path_str.lstrip("/")


def abs_path_from_url_or_path(path: Any) -> str:
    if not path:
        return ""
    path_str = str(path).strip()
    if path_str.startswith(("http://", "https://")):
        return ""
    rel = to_relative_path(path_str)
    return str((Path(config.BASE_DIR) / rel).resolve())


def preferred_image_value(payload: Dict[str, Any]) -> str:
    raw = payload.get("raw_result") or payload.get("raw_result_json") or {}
    if isinstance(raw, str):
        raw = json_loads(raw, {})
    values = [
        payload.get("annotated_image_url"),
        payload.get("result_image_url"),
        payload.get("output_image_url"),
        payload.get("original_image_url"),
        payload.get("image_url"),
        payload.get("image"),
        payload.get("result_path"),
        payload.get("file_path"),
        raw.get("annotated_image_url") if isinstance(raw, dict) else "",
        raw.get("result_image_url") if isinstance(raw, dict) else "",
        raw.get("output_image_url") if isinstance(raw, dict) else "",
        raw.get("original_image_url") if isinstance(raw, dict) else "",
        raw.get("image_url") if isinstance(raw, dict) else "",
    ]
    return next((str(v) for v in values if v), "")


def record_to_payload(record: Any) -> Dict[str, Any]:
    if record is None:
        return {}
    if isinstance(record, dict):
        payload = dict(record)
    elif hasattr(record, "to_dict"):
        payload = record.to_dict()
    else:
        payload = {}

    raw = payload.get("raw_result") or payload.get("raw_result_json")
    raw = json_loads(raw, raw if isinstance(raw, dict) else {})
    if isinstance(raw, dict):
        payload.setdefault("raw_result", raw)
        payload.setdefault("success", raw.get("success"))
        payload.setdefault("status", raw.get("status"))
        payload.setdefault("has_target", raw.get("has_target"))
        payload.setdefault("should_save", raw.get("should_save"))
        payload.setdefault("detections", raw.get("detections"))
        payload.setdefault("object_type", raw.get("object_type"))
        payload.setdefault("diagnosis", raw.get("diagnosis"))
        payload.setdefault("message", raw.get("message"))
        payload.setdefault("annotated_image_url", raw.get("annotated_image_url") or payload.get("annotated_image_url"))
        payload.setdefault("image_url", raw.get("image_url") or payload.get("image_url"))

    bbox = payload.get("bbox") or payload.get("bbox_json")
    if payload.get("detections") is None:
        payload["detections"] = json_loads(bbox, [])

    if payload.get("diagnosis") is None and isinstance(raw, dict):
        payload["diagnosis"] = raw.get("diagnosis")

    if payload.get("object_type") is None and isinstance(raw, dict):
        payload["object_type"] = raw.get("object_type")

    return payload


def is_valid_history_record(record: Any, check_image_exists: bool = True) -> bool:
    payload = record_to_payload(record)
    if not payload:
        return False
    if payload.get("success") is False:
        return False
    if payload.get("status") == "no_target":
        return False
    if payload.get("has_target") is False:
        return False
    if payload.get("should_save") is False:
        return False

    detections = payload.get("detections") or []
    if isinstance(detections, str):
        detections = json_loads(detections, [])
    if not detections:
        return False

    object_type = str(payload.get("object_type") or "").strip()
    if object_type in INVALID_OBJECT_TYPES:
        return False

    diagnosis = payload.get("diagnosis")
    if isinstance(diagnosis, str):
        diagnosis = json_loads(diagnosis, None)
    if not diagnosis:
        return False

    msg = str(payload.get("message") or "")
    disease_type = ""
    if isinstance(diagnosis, dict):
        disease_type = str(diagnosis.get("disease_type") or "")
    if any(keyword in msg or keyword in disease_type for keyword in INVALID_MESSAGE_KEYWORDS):
        return False

    image_value = preferred_image_value(payload)
    if not image_value:
        return False

    if check_image_exists:
        abs_path = abs_path_from_url_or_path(image_value)
        if not abs_path or not os.path.isfile(abs_path):
            return False

    return True


def is_valid_analysis_result(analysis: Dict[str, Any], check_image_exists: bool = False) -> bool:
    return is_valid_history_record(analysis, check_image_exists=check_image_exists)


def apply_valid_record_sql_filters(query: Any, model_cls: Any) -> Any:
    """Cheap SQL filters before the exact Python validity check."""
    return query.filter(
        model_cls.file_path.isnot(None),
        model_cls.file_path != "",
        model_cls.result_path.isnot(None),
        model_cls.result_path != "",
        model_cls.disease_type.isnot(None),
        model_cls.disease_type != "",
        ~model_cls.disease_type.like("%未检测到%"),
        ~model_cls.disease_type.like("%请调整%"),
        model_cls.bbox_json.isnot(None),
        model_cls.bbox_json != "",
        model_cls.bbox_json != "[]",
    )


def filter_valid_records(records: Iterable[Any], check_image_exists: bool = True) -> list[Any]:
    return [record for record in records if is_valid_history_record(record, check_image_exists=check_image_exists)]


def diagnosis_signature(payload_or_record: Any) -> Dict[str, str]:
    payload = record_to_payload(payload_or_record)
    diagnosis = payload.get("diagnosis") or {}
    if isinstance(diagnosis, str):
        diagnosis = json_loads(diagnosis, {})
    prediction = payload.get("prediction") or (payload.get("raw_result") or {}).get("prediction") or {}
    if isinstance(prediction, str):
        prediction = json_loads(prediction, {})
    detections = payload.get("detections") or []
    if isinstance(detections, str):
        detections = json_loads(detections, [])
    best_label = ""
    if detections:
        best = max(detections, key=lambda item: item.get("confidence") or 0)
        best_label = str(best.get("label") or best.get("label_zh") or "")
    return {
        "object_type": str(payload.get("object_type") or ""),
        "disease_type": str(diagnosis.get("disease_type") or ""),
        "risk_level": str(diagnosis.get("risk_level") or prediction.get("risk_level") or ""),
        "main_label": str(prediction.get("label") or best_label),
    }
