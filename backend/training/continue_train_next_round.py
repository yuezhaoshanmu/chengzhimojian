# -*- coding: utf-8 -*-
"""Continue orange_date YOLO detection training from the latest trained weight.

This script intentionally uses only images under:
  backend/dataset/orange_date/orange
  backend/dataset/orange_date/leaves

It writes split files and generated YOLO sidecar labels inside
backend/dataset/orange_date, but every image path used by train/val remains
inside the two source folders above.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from PIL import Image
from ultralytics import YOLO

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import config  # noqa: E402
from services.model_manager import ModelManager  # noqa: E402
from training.prepare_orange_date_detection_dataset import CLASSES, CLASSES_ZH, map_label  # noqa: E402

OFFICIAL_INITIAL_WEIGHTS = {
    "yolov8n.pt",
    "yolov8s.pt",
    "yolov8m.pt",
    "yolov8l.pt",
    "yolov8x.pt",
    "yolov8n-cls.pt",
    "yolov8s-cls.pt",
    "yolov8m-cls.pt",
    "yolov8l-cls.pt",
    "yolov8x-cls.pt",
    "yolov8n-seg.pt",
    "yolov8s-seg.pt",
    "yolov8m-seg.pt",
    "yolov8l-seg.pt",
    "yolov8x-seg.pt",
    "yolo11n.pt",
    "yolo11s.pt",
    "yolo11m.pt",
    "yolo11l.pt",
    "yolo11x.pt",
    "yolo11n-cls.pt",
    "yolo11s-cls.pt",
    "yolo11m-cls.pt",
    "yolo11l-cls.pt",
    "yolo11x-cls.pt",
}

RUN_NAME = "continue_train_next_round"
DATASET_ROOT = BACKEND_DIR / "dataset" / "orange_date"
ALLOWED_IMAGE_ROOTS = [DATASET_ROOT / "orange", DATASET_ROOT / "leaves"]
FIXED_VAL_DIRS = [DATASET_ROOT / "orange" / "fresh", DATASET_ROOT / "leaves" / "Healthy"]
SPLIT_DIR = DATASET_ROOT / "splits" / RUN_NAME
TRAIN_YAML = SPLIT_DIR / "data.yaml"
SUMMARY_JSON = SPLIT_DIR / "split_summary.json"
CANDIDATES_JSON = BACKEND_DIR / "outputs" / "metrics" / "latest_weight_candidates.json"
DEPLOYED_MODEL = BACKEND_DIR / "models" / "orange_date" / "orange_date_det_best.pt"


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _as_posix(path: Path) -> str:
    return path.resolve().as_posix()


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _current_backend_model_paths() -> set[Path]:
    paths = set()
    for value in getattr(config, "MODEL_PATHS", {}).values():
        if value and str(value).lower().endswith(".pt"):
            paths.add(Path(value).resolve())
    return paths


def _run_dir_for_weight(path: Path) -> Optional[Path]:
    path = path.resolve()
    if path.parent.name.lower() != "weights":
        return None
    return path.parent.parent


def _is_complete_training_weight(path: Path) -> bool:
    run_dir = _run_dir_for_weight(path)
    if not run_dir:
        return False
    return (
        (run_dir / "args.yaml").is_file()
        and (run_dir / "results.csv").is_file()
        and (run_dir / "weights" / "best.pt").is_file()
        and (run_dir / "weights" / "last.pt").is_file()
    )


def _is_interrupted_training_weight(path: Path) -> bool:
    run_dir = _run_dir_for_weight(path)
    if not run_dir:
        return False
    has_args = (run_dir / "args.yaml").is_file()
    has_results = (run_dir / "results.csv").is_file()
    has_best = (run_dir / "weights" / "best.pt").is_file()
    has_last = (run_dir / "weights" / "last.pt").is_file()
    return has_args and (not has_results or not has_best or not has_last)


def _load_weight_info(path: Path) -> Dict[str, Any]:
    if path.suffix.lower() != ".pt":
        return {"loadable": False, "task": "", "names": {}, "load_error": "not_a_pytorch_yolo_pt"}
    try:
        model = YOLO(str(path))
        names = getattr(model, "names", {}) or {}
        return {
            "loadable": True,
            "task": str(getattr(model, "task", "") or ""),
            "names": {str(k): v for k, v in names.items()} if isinstance(names, dict) else {},
            "load_error": "",
        }
    except Exception as exc:
        return {"loadable": False, "task": "", "names": {}, "load_error": f"{type(exc).__name__}: {exc}"}


def _matches_orange_date_classes(load_info: Dict[str, Any]) -> bool:
    names = load_info.get("names") or {}
    if not names:
        return False
    return set(str(value) for value in names.values()) == set(CLASSES)


def find_weight_candidates(backend_dir: str | Path, validate_load: bool = True) -> List[Dict[str, Any]]:
    """Return all discovered model-like weights under backend_dir."""
    backend_dir = Path(backend_dir)
    current_model_paths = _current_backend_model_paths()
    patterns = ["**/best.pt", "**/last.pt", "**/*.pt", "**/*.pth", "**/*.onnx"]
    seen: set[Path] = set()
    candidates: List[Dict[str, Any]] = []

    for pattern in patterns:
        for path in backend_dir.glob(pattern):
            if not path.is_file():
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            if any(part.lower() == ".venv" for part in resolved.parts):
                continue

            name = path.name.lower()
            size = path.stat().st_size
            size_mb = size / 1024 / 1024
            priority = 1
            reason = "other_weight"
            if name == "best.pt":
                priority = 4
                reason = "latest_best_pt"
            elif name == "last.pt":
                priority = 3
                reason = "latest_last_pt"
            elif resolved in current_model_paths:
                priority = 2
                reason = "current_backend_model"

            official_like = name in OFFICIAL_INITIAL_WEIGHTS
            too_small = size_mb < 1
            complete_training_weight = _is_complete_training_weight(path)
            interrupted_training_weight = _is_interrupted_training_weight(path)
            load_info = _load_weight_info(path) if validate_load else {"loadable": path.suffix.lower() == ".pt", "task": "", "names": {}, "load_error": ""}
            exclude_reasons = []
            if official_like:
                exclude_reasons.append("official_initial_weight")
            if too_small:
                exclude_reasons.append("file_too_small")
            if path.suffix.lower() != ".pt":
                exclude_reasons.append("not_pt_weight")
            if not load_info["loadable"]:
                exclude_reasons.append("load_failed")
            if load_info["loadable"] and load_info["task"] and load_info["task"] != "detect":
                exclude_reasons.append("task_mismatch_not_detect")
            if load_info["loadable"] and load_info["task"] == "detect" and not _matches_orange_date_classes(load_info):
                exclude_reasons.append("class_names_mismatch_not_orange_date")
            if interrupted_training_weight:
                exclude_reasons.append("interrupted_or_incomplete_run")
            selectable = (
                path.suffix.lower() == ".pt"
                and not official_like
                and not too_small
                and load_info["loadable"]
                and (not load_info["task"] or load_info["task"] == "detect")
                and _matches_orange_date_classes(load_info)
                and not interrupted_training_weight
            )
            candidates.append(
                {
                    "path": str(resolved),
                    "name": path.name,
                    "size": size,
                    "size_mb": round(size_mb, 3),
                    "mtime": _mtime(path),
                    "last_write_time": datetime.fromtimestamp(_mtime(path)).strftime("%Y-%m-%d %H:%M:%S"),
                    "priority": priority,
                    "reason": reason,
                    "official_initial_weight": official_like,
                    "complete_training_output": complete_training_weight,
                    "interrupted_or_incomplete_run": interrupted_training_weight,
                    "loadable": load_info["loadable"],
                    "task": load_info["task"],
                    "names": load_info["names"],
                    "load_error": load_info["load_error"],
                    "exclude_reasons": exclude_reasons,
                    "selectable": selectable,
                }
            )

    candidates.sort(
        key=lambda item: (
            item["selectable"],
            item["priority"],
            item["complete_training_output"],
            item["mtime"],
        ),
        reverse=True,
    )
    return candidates


def find_latest_trained_weight(backend_dir: str | Path) -> Optional[Path]:
    """Pick the latest trained .pt weight according to the requested priority."""
    candidates = [item for item in find_weight_candidates(backend_dir) if item["selectable"]]
    if not candidates:
        return None
    return Path(candidates[0]["path"])


def _image_files(root: Path) -> Iterable[Path]:
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in exts and "labels" not in {p.lower() for p in path.parts}:
            yield path


def _read_yolo_label(label_path: Path, image_size: Tuple[int, int]) -> Tuple[List[str], Counter, List[str]]:
    lines: List[str] = []
    counts: Counter = Counter()
    warnings: List[str] = []
    if not label_path.exists():
        return lines, counts, warnings

    width, height = image_size
    try:
        for raw in label_path.read_text(encoding="utf-8").splitlines():
            parts = raw.strip().split()
            if len(parts) < 5:
                warnings.append(f"标签格式不完整: {label_path} -> {raw}")
                continue
            class_id = int(float(parts[0]))
            if not 0 <= class_id < len(CLASSES):
                warnings.append(f"类别索引越界: {label_path} -> {class_id}")
                continue
            nums = [float(v) for v in parts[1:5]]
            if not all(0 <= v <= 1 for v in nums):
                warnings.append(f"YOLO坐标越界: {label_path} -> {raw}")
                continue
            if nums[2] <= 0 or nums[3] <= 0 or width <= 0 or height <= 0:
                warnings.append(f"无效检测框: {label_path} -> {raw}")
                continue
            lines.append(f"{class_id} {nums[0]:.6f} {nums[1]:.6f} {nums[2]:.6f} {nums[3]:.6f}")
            counts[CLASSES[class_id]] += 1
    except Exception as exc:
        warnings.append(f"读取YOLO标签失败: {label_path}: {exc}")
    return lines, counts, warnings


def _labelme_to_yolo(image_path: Path, image_size: Tuple[int, int]) -> Tuple[List[str], Counter, List[str]]:
    json_path = image_path.with_suffix(".json")
    parent_folder = image_path.parent.name
    lines: List[str] = []
    counts: Counter = Counter()
    warnings: List[str] = []

    if not json_path.exists():
        return lines, counts, warnings

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [], counts, [f"解析JSON失败: {json_path}: {exc}"]

    img_w = float(data.get("imageWidth") or image_size[0])
    img_h = float(data.get("imageHeight") or image_size[1])
    if img_w <= 0 or img_h <= 0:
        return [], counts, [f"图片尺寸无效: {json_path}"]

    for shape in data.get("shapes", []):
        points = shape.get("points") or []
        if len(points) < 2:
            warnings.append(f"标注点不足: {json_path}")
            continue
        raw_label = shape.get("label", "")
        mapped_label = map_label(raw_label, parent_folder)
        if mapped_label not in CLASSES:
            warnings.append(f"标签无法映射: {raw_label} ({json_path})")
            continue

        xs = [float(p[0]) for p in points]
        ys = [float(p[1]) for p in points]
        x1 = max(0.0, min(xs))
        y1 = max(0.0, min(ys))
        x2 = min(img_w, max(xs))
        y2 = min(img_h, max(ys))
        box_w = x2 - x1
        box_h = y2 - y1
        if box_w <= 1 or box_h <= 1:
            warnings.append(f"检测框过小: {json_path}")
            continue

        class_id = CLASSES.index(mapped_label)
        x_center = (x1 + x2) / 2.0 / img_w
        y_center = (y1 + y2) / 2.0 / img_h
        w_norm = box_w / img_w
        h_norm = box_h / img_h
        lines.append(f"{class_id} {x_center:.6f} {y_center:.6f} {w_norm:.6f} {h_norm:.6f}")
        counts[mapped_label] += 1

    return lines, counts, warnings


def _label_sources(image_path: Path) -> List[Path]:
    return [
        image_path.with_suffix(".json"),
        image_path.with_suffix(".txt"),
        image_path.parent / "labels" / f"{image_path.stem}.txt",
    ]


def _build_label_file(image_path: Path) -> Tuple[Optional[Path], Counter, List[str]]:
    warnings: List[str] = []
    try:
        with Image.open(image_path) as image:
            image.verify()
        with Image.open(image_path) as image:
            image_size = image.size
    except Exception as exc:
        return None, Counter(), [f"图片损坏或无法读取: {image_path}: {exc}"]

    lines, counts, json_warnings = _labelme_to_yolo(image_path, image_size)
    warnings.extend(json_warnings)
    if not lines:
        for candidate in _label_sources(image_path)[1:]:
            lines, counts, txt_warnings = _read_yolo_label(candidate, image_size)
            warnings.extend(txt_warnings)
            if lines:
                break

    if not lines:
        warnings.append(f"标签缺失或无有效检测框: {image_path}")
        return None, counts, warnings

    sidecar_label = image_path.with_suffix(".txt")
    sidecar_label.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sidecar_label, counts, warnings


def _split_for_image(image_path: Path) -> str:
    resolved = image_path.resolve()
    if any(_is_relative_to(resolved, fixed_dir) for fixed_dir in FIXED_VAL_DIRS):
        return "val"
    return "train"


def prepare_strict_orange_date_detection_dataset() -> Dict[str, Any]:
    """Create YOLO train/val text files using only orange_date/orange and leaves images."""
    SPLIT_DIR.mkdir(parents=True, exist_ok=True)

    records: Dict[str, List[Path]] = {"train": [], "val": [], "test": []}
    class_counts: Dict[str, Counter] = {"train": Counter(), "val": Counter(), "test": Counter()}
    warnings: List[str] = []
    seen: set[Path] = set()

    for root in ALLOWED_IMAGE_ROOTS:
        for image_path in _image_files(root):
            resolved = image_path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)

            label_path, counts, label_warnings = _build_label_file(image_path)
            warnings.extend(label_warnings)
            if not label_path:
                continue

            split_name = _split_for_image(image_path)
            records[split_name].append(resolved)
            class_counts[split_name].update(counts)

    for split_name, paths in records.items():
        split_file = SPLIT_DIR / f"{split_name}.txt"
        split_file.write_text("\n".join(_as_posix(p) for p in sorted(paths, key=lambda p: str(p))) + "\n", encoding="utf-8")

    leakage = []
    for path in records["train"]:
        if any(_is_relative_to(path, fixed_dir) for fixed_dir in FIXED_VAL_DIRS):
            leakage.append(str(path))

    if leakage:
        warnings.append("训练集包含固定验证目录图片: " + "; ".join(leakage[:20]))

    healthy_train_count = class_counts["train"].get("Healthy", 0)
    if healthy_train_count == 0:
        warnings.append("Healthy 叶片全部固定在验证集，训练集中没有 Healthy 样本；这可能影响健康叶片召回。")

    yaml_lines = [
        f"path: {_as_posix(DATASET_ROOT)}",
        f"train: {_as_posix(SPLIT_DIR / 'train.txt')}",
        f"val: {_as_posix(SPLIT_DIR / 'val.txt')}",
        f"test: {_as_posix(SPLIT_DIR / 'test.txt')}",
        "",
        "names:",
    ]
    yaml_lines.extend(f"  {idx}: {name}" for idx, name in enumerate(CLASSES))
    TRAIN_YAML.write_text("\n".join(yaml_lines) + "\n", encoding="utf-8")

    other_dataset_dirs = []
    for name in ["dataset", "datasets", "data", "uploads", "runs", "outputs"]:
        base = BACKEND_DIR / name
        if base.exists():
            for child in base.iterdir():
                if child.is_dir() and child.resolve() not in {DATASET_ROOT.resolve(), *[p.resolve() for p in ALLOWED_IMAGE_ROOTS]}:
                    other_dataset_dirs.append(str(child.resolve()))

    summary = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dataset_root": str(DATASET_ROOT.resolve()),
        "allowed_image_roots": [str(p.resolve()) for p in ALLOWED_IMAGE_ROOTS],
        "fixed_val_dirs": [str(p.resolve()) for p in FIXED_VAL_DIRS],
        "train_file": str((SPLIT_DIR / "train.txt").resolve()),
        "val_file": str((SPLIT_DIR / "val.txt").resolve()),
        "test_file": str((SPLIT_DIR / "test.txt").resolve()),
        "data_yaml": str(TRAIN_YAML.resolve()),
        "train_count": len(records["train"]),
        "val_count": len(records["val"]),
        "test_count": len(records["test"]),
        "class_counts": {split: dict(counts) for split, counts in class_counts.items()},
        "healthy_train_count": healthy_train_count,
        "fixed_val_leakage_in_train": leakage,
        "warnings": warnings,
        "other_dataset_dirs_found_but_not_used": sorted(set(other_dataset_dirs)),
        "class_names": CLASSES,
        "class_names_zh": {name: CLASSES_ZH[name] for name in CLASSES},
    }
    SUMMARY_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def _unique_run_name(project_dir: Path, base_name: str) -> str:
    target = project_dir / base_name
    if not target.exists():
        return base_name
    return f"{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def _copy_deployed_model(run_dir: Path, previous_weight: Path) -> Dict[str, str]:
    weights_dir = run_dir / "weights"
    best_pt = weights_dir / "best.pt"
    last_pt = weights_dir / "last.pt"
    if not best_pt.exists():
        raise FileNotFoundError(f"本轮训练未生成 best.pt: {best_pt}")

    DEPLOYED_MODEL.parent.mkdir(parents=True, exist_ok=True)
    backup_path = ""
    if DEPLOYED_MODEL.exists():
        backup = DEPLOYED_MODEL.with_name(f"{DEPLOYED_MODEL.stem}_prev_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pt")
        shutil.copy2(DEPLOYED_MODEL, backup)
        backup_path = str(backup.resolve())

    shutil.copy2(best_pt, DEPLOYED_MODEL)

    meta = {
        "deployed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "previous_weight": str(previous_weight.resolve()),
        "new_best_pt": str(best_pt.resolve()),
        "new_last_pt": str(last_pt.resolve()) if last_pt.exists() else "",
        "deployed_model": str(DEPLOYED_MODEL.resolve()),
        "backup_previous_deployed_model": backup_path,
        "data_yaml": str(TRAIN_YAML.resolve()),
        "split_summary": str(SUMMARY_JSON.resolve()),
    }
    DEPLOYED_MODEL.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    ModelManager().reset()
    return meta


def train_next_round(args: argparse.Namespace) -> Dict[str, Any]:
    candidates = find_weight_candidates(BACKEND_DIR)
    CANDIDATES_JSON.parent.mkdir(parents=True, exist_ok=True)
    CANDIDATES_JSON.write_text(json.dumps(candidates, ensure_ascii=False, indent=2), encoding="utf-8")

    previous_weight = find_latest_trained_weight(BACKEND_DIR)
    if not previous_weight:
        raise FileNotFoundError(
            "未找到可续训的上一轮 .pt 权重。请将 best.pt 或 last.pt 放到 "
            f"{BACKEND_DIR / 'runs' / 'detect' / '<run_name>' / 'weights'} 或 {BACKEND_DIR / 'models' / 'orange_date'}"
        )

    split_summary = prepare_strict_orange_date_detection_dataset()
    if split_summary["fixed_val_leakage_in_train"]:
        raise RuntimeError("固定验证集目录泄漏到了训练集，已停止训练。")

    project_dir = BACKEND_DIR / "runs" / "train"
    run_name = _unique_run_name(project_dir, RUN_NAME)
    model = YOLO(str(previous_weight))

    train_kwargs = {
        "data": str(TRAIN_YAML),
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "lr0": args.lr0,
        "patience": args.patience,
        "workers": args.workers,
        "cache": args.cache,
        "project": str(project_dir),
        "name": run_name,
        "exist_ok": False,
        "val": True,
        "verbose": True,
        "hsv_h": 0.015,
        "hsv_s": 0.65,
        "hsv_v": 0.35,
        "degrees": 12.0,
        "translate": 0.08,
        "scale": 0.45,
        "fliplr": 0.5,
        "flipud": 0.25,
        "mosaic": 0.35,
        "mixup": 0.0,
        "close_mosaic": 15,
    }
    if args.device:
        train_kwargs["device"] = args.device

    results = model.train(**train_kwargs)
    run_dir = Path(getattr(results, "save_dir", project_dir / run_name))

    shutil.copy2(TRAIN_YAML, run_dir / "orange_date_strict_data.yaml")
    shutil.copy2(SUMMARY_JSON, run_dir / "orange_date_split_summary.json")
    shutil.copy2(CANDIDATES_JSON, run_dir / "latest_weight_candidates.json")
    deploy_meta = _copy_deployed_model(run_dir, previous_weight)

    final_summary = {
        "previous_weight": str(previous_weight.resolve()),
        "run_dir": str(run_dir.resolve()),
        "data_yaml": str(TRAIN_YAML.resolve()),
        "split_summary": split_summary,
        "deploy": deploy_meta,
        "candidates_json": str(CANDIDATES_JSON.resolve()),
    }
    (run_dir / "continue_train_next_round_summary.json").write_text(
        json.dumps(final_summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return final_summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=120)
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--batch", type=int, default=-1)
    parser.add_argument("--lr0", type=float, default=0.001)
    parser.add_argument("--patience", type=int, default=25)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--cache", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--device", type=str, default="")
    return parser.parse_args()


if __name__ == "__main__":
    summary = train_next_round(parse_args())
    print(json.dumps(summary, ensure_ascii=False, indent=2))
