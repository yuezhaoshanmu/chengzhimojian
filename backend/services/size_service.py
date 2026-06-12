# -*- coding: utf-8 -*-
"""算法式果径估算与大小分级。"""

import math
from typing import Iterable, Optional

from PIL import Image


FRUIT_LABELS = {'orange', 'fruit', 'citrus', 'orange_fruit'}


def _image_size(image_path):
    with Image.open(image_path) as image:
        return image.size


def _bbox_area(bbox):
    if not bbox or len(bbox) != 4:
        return 0
    x1, y1, x2, y2 = [float(v) for v in bbox]
    return max(0, x2 - x1) * max(0, y2 - y1)


def _normalize_bbox(bbox, width, height):
    if not bbox or len(bbox) != 4:
        return None
    x1, y1, x2, y2 = [float(v) for v in bbox]
    if max(abs(x1), abs(y1), abs(x2), abs(y2)) <= 1.5:
        x1, x2 = x1 * width, x2 * width
        y1, y2 = y1 * height, y2 * height
    x1 = max(0, min(width - 1, x1))
    y1 = max(0, min(height - 1, y1))
    x2 = max(0, min(width - 1, x2))
    y2 = max(0, min(height - 1, y2))
    if x2 <= x1 or y2 <= y1:
        return None
    return [x1, y1, x2, y2]


def _select_fruit_bbox(detections: Iterable[dict], width, height):
    fruit_boxes = []
    fallback_boxes = []
    for det in detections or []:
        bbox = _normalize_bbox(det.get('bbox'), width, height)
        if not bbox:
            continue
        label = (det.get('label') or '').lower()
        task = det.get('task')
        if label in FRUIT_LABELS or task in {'fruit', 'size'}:
            fruit_boxes.append(bbox)
        else:
            fallback_boxes.append(bbox)

    candidates = fruit_boxes or fallback_boxes
    if not candidates:
        return None
    return max(candidates, key=_bbox_area)


def _detect_orange_contour_bbox(image_path):
    """没有检测框时，用颜色轮廓估算果实区域。OpenCV 不可用时返回 None。"""
    try:
        import cv2
        import numpy as np

        image = cv2.imread(image_path)
        if image is None:
            return None
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # 橙色/黄色成熟果和偏绿色未成熟果都纳入候选，避免成熟度影响大小估计。
        orange_mask = cv2.inRange(hsv, np.array([5, 45, 45]), np.array([35, 255, 255]))
        green_mask = cv2.inRange(hsv, np.array([35, 35, 35]), np.array([90, 255, 255]))
        mask = cv2.bitwise_or(orange_mask, green_mask)
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        height, width = image.shape[:2]
        min_area = width * height * 0.005
        contour = max(contours, key=cv2.contourArea)
        if cv2.contourArea(contour) < min_area:
            return None
        x, y, w, h = cv2.boundingRect(contour)
        return [float(x), float(y), float(x + w), float(y + h)]
    except Exception:
        return None


def _grade_by_mm(diameter_mm):
    if diameter_mm < 60:
        return 'small'
    if diameter_mm <= 75:
        return 'medium'
    return 'large'


def _grade_by_relative(diameter_px, area, width, height):
    ratio = diameter_px / max(1, min(width, height))
    area_ratio = area / max(1, width * height)
    if ratio < 0.28 and area_ratio < 0.08:
        return 'small'
    if ratio > 0.52 or area_ratio > 0.22:
        return 'large'
    return 'medium'


def estimate_size(image_path, detections=None, pixels_per_mm: Optional[float] = None, reference_mm: Optional[float] = None):
    """估算果径，优先使用果实 bbox，没有 bbox 时使用颜色轮廓兜底。"""
    width, height = _image_size(image_path)
    detections = list(detections or [])

    bbox = _select_fruit_bbox(detections, width, height)
    method = 'bbox_equivalent_diameter'
    size_confidence = 0.78 if bbox else 0.0

    if bbox is None:
        bbox = _detect_orange_contour_bbox(image_path)
        method = 'color_contour_equivalent_diameter'
        size_confidence = 0.58 if bbox else 0.0

    if bbox is None:
        # 无法定位果实时保守给出相对中等，明确标记低置信度。
        estimated_diameter_px = round(min(width, height) * 0.35, 2)
        area = math.pi * (estimated_diameter_px / 2) ** 2
        method = 'fallback_without_fruit_bbox'
        size_confidence = 0.25
    else:
        x1, y1, x2, y2 = bbox
        bbox_width = x2 - x1
        bbox_height = y2 - y1
        estimated_diameter_px = round((bbox_width + bbox_height) / 2, 2)
        area = bbox_width * bbox_height

    estimated_diameter_mm = None
    if pixels_per_mm:
        try:
            pixels_per_mm = float(pixels_per_mm)
            if pixels_per_mm > 0:
                estimated_diameter_mm = round(estimated_diameter_px / pixels_per_mm, 2)
        except (TypeError, ValueError):
            estimated_diameter_mm = None

    # reference_mm 预留给后续带参考物标定流程；当前没有参考物像素框时不强行换算。
    calibration = {
        'pixels_per_mm': pixels_per_mm,
        'reference_mm': reference_mm,
        'calibrated': estimated_diameter_mm is not None,
    }

    if estimated_diameter_mm is not None:
        size_grade = _grade_by_mm(estimated_diameter_mm)
    else:
        size_grade = _grade_by_relative(estimated_diameter_px, area, width, height)

    return {
        'size_grade': size_grade,
        'estimated_diameter_px': estimated_diameter_px,
        'estimated_diameter_mm': estimated_diameter_mm,
        'size_confidence': round(size_confidence, 4),
        'method': method,
        'bbox': [round(v, 2) for v in bbox] if bbox else None,
        'image_width': width,
        'image_height': height,
        'calibration': calibration,
    }
