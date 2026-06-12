# -*- coding: utf-8 -*-
"""只读运维状态接口：模型、数据集、去重配置、日志和异常记录。"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from flask import Blueprint, g

import config
from models.detect import DetectionRecord
from services.history_record_utils import is_valid_history_record
from services.model_manager import ModelManager
from services.realtime_dedup_service import (
    AVG_IOU_THRESHOLD,
    CAPTURE_INTERVAL,
    CONFIDENCE_DIFF_THRESHOLD,
    HASH_DISTANCE_THRESHOLD,
    IMAGE_SIMILARITY_THRESHOLD,
    MAIN_IOU_THRESHOLD,
    MIN_SAVE_INTERVAL,
    RECENT_COMPARE_COUNT,
    SSIM_THRESHOLD,
)
from utils.response import error, success

ops_bp = Blueprint("ops", __name__, url_prefix="/api/ops")


def _require_user():
    user = getattr(g, "current_user", None)
    if not user:
        return None
    return user


def _file_meta(path_value: str) -> dict:
    path = Path(path_value) if path_value else None
    exists = bool(path and path.exists())
    stat = path.stat() if exists and path else None
    return {
        "path": str(path) if path else "",
        "exists": exists,
        "size_mb": round(stat.st_size / 1024 / 1024, 2) if stat else 0,
        "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S") if stat else "",
    }


def _model_status() -> dict:
    manager = ModelManager()
    loaded = {}
    details = []
    for task, path in config.MODEL_PATHS.items():
        is_l = manager.is_loaded(task)
        meta = _file_meta(path)
        loaded[task] = is_l
        details.append({
            "task": task,
            "loaded": is_l,
            "message": "loaded" if is_l else "not_loaded",
            **meta,
        })
    return {
        "device": str(manager.device),
        "loaded": loaded,
        "details": details,
        "orange_date_only": bool(getattr(config, "ORANGE_DATE_ONLY", False)),
    }


def _dedup_config() -> dict:
    return {
        "capture_interval": CAPTURE_INTERVAL,
        "min_save_interval": MIN_SAVE_INTERVAL,
        "recent_compare_count": RECENT_COMPARE_COUNT,
        "image_similarity": IMAGE_SIMILARITY_THRESHOLD,
        "hash_distance": HASH_DISTANCE_THRESHOLD,
        "ssim": SSIM_THRESHOLD,
        "main_iou": MAIN_IOU_THRESHOLD,
        "avg_iou": AVG_IOU_THRESHOLD,
        "confidence_diff": CONFIDENCE_DIFF_THRESHOLD,
    }


def _count_images(folder: Path) -> int:
    if not folder.exists():
        return 0
    suffixes = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif"}
    return sum(1 for path in folder.rglob("*") if path.is_file() and path.suffix.lower() in suffixes)


def _dataset_status() -> dict:
    root = Path(config.BASE_DIR) / "dataset" / "orange_date"
    groups = []
    for group_name in ("orange", "leaves"):
        group_dir = root / group_name
        classes = []
        if group_dir.exists():
            for class_dir in sorted([p for p in group_dir.iterdir() if p.is_dir()], key=lambda item: item.name.lower()):
                classes.append({
                    "name": class_dir.name,
                    "path": str(class_dir),
                    "image_count": _count_images(class_dir),
                })
        groups.append({
            "name": group_name,
            "path": str(group_dir),
            "exists": group_dir.exists(),
            "image_count": sum(item["image_count"] for item in classes),
            "classes": classes,
        })
    return {
        "root": str(root),
        "exists": root.exists(),
        "groups": groups,
        "total_images": sum(item["image_count"] for item in groups),
    }


def _latest_training() -> dict:
    train_root = Path(config.BASE_DIR) / "runs" / "train"
    if not train_root.exists():
        return {"root": str(train_root), "latest": None}
    dirs = [p for p in train_root.iterdir() if p.is_dir()]
    dirs.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    latest = dirs[0] if dirs else None
    if not latest:
        return {"root": str(train_root), "latest": None}
    return {
        "root": str(train_root),
        "latest": {
            "path": str(latest),
            "modified_at": datetime.fromtimestamp(latest.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "has_args_yaml": (latest / "args.yaml").exists(),
            "has_results_csv": (latest / "results.csv").exists(),
            "best": _file_meta(str(latest / "weights" / "best.pt")),
            "last": _file_meta(str(latest / "weights" / "last.pt")),
        },
    }


def _recent_logs(limit: int = 120) -> dict:
    candidates = [
        Path(config.BASE_DIR) / "outputs" / "backend_server.err.log",
        Path(config.BASE_DIR) / "outputs" / "backend_server.log",
        Path(config.BASE_DIR) / "outputs" / "app.log",
    ]
    existing = [path for path in candidates if path.exists()]
    if not existing:
        return {"files": [], "lines": []}
    latest = max(existing, key=lambda item: item.stat().st_mtime)
    try:
        lines = latest.read_text(encoding="utf-8", errors="ignore").splitlines()[-limit:]
    except Exception:
        lines = []
    return {
        "files": [str(path) for path in existing],
        "active_file": str(latest),
        "lines": lines,
    }


def _invalid_records(limit: int = 50) -> list:
    rows = DetectionRecord.query.order_by(DetectionRecord.created_at.desc()).limit(limit).all()
    invalid = []
    for row in rows:
        payload = row.to_dict()
        if not is_valid_history_record(payload, check_image_exists=False):
            invalid.append(payload)
    return invalid[:20]


@ops_bp.route("/status", methods=["GET"])
def ops_status():
    if not _require_user():
        return error("未登录", 401)
    return success({
        "model": _model_status(),
        "dedup": _dedup_config(),
        "dataset": _dataset_status(),
        "training": _latest_training(),
        "logs": _recent_logs(),
        "invalid_records": _invalid_records(),
        "export_endpoint": "/api/detection/export-recent",
        "history_endpoint": "/api/detection/records",
    })


@ops_bp.route("/model-status", methods=["GET"])
def model_status():
    if not _require_user():
        return error("未登录", 401)
    return success(_model_status())


@ops_bp.route("/dataset-status", methods=["GET"])
def dataset_status():
    if not _require_user():
        return error("未登录", 401)
    return success(_dataset_status())


@ops_bp.route("/logs", methods=["GET"])
def logs():
    if not _require_user():
        return error("未登录", 401)
    return success(_recent_logs())


@ops_bp.route("/invalid-records", methods=["GET"])
def invalid_records():
    if not _require_user():
        return error("未登录", 401)
    return success(_invalid_records())
