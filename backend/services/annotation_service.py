# -*- coding: utf-8 -*-
"""推理标注图生成服务。"""

import os
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Optional

from PIL import Image, ImageDraw, ImageFont

import config


def _ensure_dir():
    os.makedirs(config.ANNOTATED_FOLDER, exist_ok=True)


def _clamp_bbox(bbox, width, height):
    if not bbox or len(bbox) != 4:
        return None
    x1, y1, x2, y2 = [float(v) for v in bbox]

    # 兼容旧模拟结果或部分标注工具的 0-1 归一化坐标。
    if max(abs(x1), abs(y1), abs(x2), abs(y2)) <= 1.5:
        x1, x2 = x1 * width, x2 * width
        y1, y2 = y1 * height, y2 * height

    x1 = max(0, min(width - 1, x1))
    y1 = max(0, min(height - 1, y1))
    x2 = max(0, min(width - 1, x2))
    y2 = max(0, min(height - 1, y2))
    if x2 <= x1 or y2 <= y1:
        return None
    return [int(x1), int(y1), int(x2), int(y2)]


def _public_url(rel_path):
    return '/' + rel_path.replace('\\', '/').lstrip('/')


def annotate_image(image_path: str, detections: Iterable[dict], summary: Optional[dict] = None):
    """在原图上绘制 bbox、类别、置信度，返回相对路径和访问 URL。"""
    _ensure_dir()
    detections = list(detections or [])

    with Image.open(image_path) as src:
        image = src.convert('RGB')

    width, height = image.size
    draw = ImageDraw.Draw(image)
    
    font = None
    for font_path in ('C:\\Windows\\Fonts\\msyh.ttc', 'C:\\Windows\\Fonts\\simsun.ttc', 'arial.ttf'):
        if os.path.exists(font_path):
            try:
                font = ImageFont.truetype(font_path, size=max(12, int(min(width, height) / 35)))
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()
        
    line_width = max(2, int(min(width, height) / 300))

    drawn = 0
    for det in detections:
        bbox = _clamp_bbox(det.get('bbox'), width, height)
        if not bbox:
            continue
        color = det.get('color') or '#22c55e'
        label = det.get('label') or 'unknown'
        confidence = det.get('confidence')
        text = f'{label} {confidence:.2f}' if isinstance(confidence, (int, float)) else label
        x1, y1, x2, y2 = bbox

        draw.rectangle((x1, y1, x2, y2), outline=color, width=line_width)
        text_box = draw.textbbox((x1, y1), text, font=font)
        tw = text_box[2] - text_box[0]
        th = text_box[3] - text_box[1]
        label_y = max(0, y1 - th - 6)
        draw.rectangle((x1, label_y, min(width, x1 + tw + 8), label_y + th + 6), fill=color)
        draw.text((x1 + 4, label_y + 3), text, fill='white', font=font)
        drawn += 1

    if drawn == 0:
        text = 'No obvious abnormality'
        if summary and summary.get('main_result'):
            text = 'No bbox detected'
        pad = 12
        text_box = draw.textbbox((pad, pad), text, font=font)
        draw.rectangle(
            (pad - 4, pad - 4, text_box[2] + 8, text_box[3] + 8),
            fill='#0f172a',
            outline='#22c55e',
            width=2,
        )
        draw.text((pad, pad), text, fill='#ffffff', font=font)

    if summary and summary.get('annotation_reliability') == 'low':
        warn_text = "弱标注检测框，仅供参考 (Weak labels for reference only)"
        tw = 400
        th = 24
        try:
            text_box = draw.textbbox((0, 0), warn_text, font=font)
            tw = text_box[2] - text_box[0]
            th = text_box[3] - text_box[1]
        except Exception:
            pass
        x = max(10, (width - tw) // 2)
        y = height - th - 20
        draw.rectangle((x - 10, y - 6, x + tw + 10, y + th + 6), fill='#ef4444')
        draw.text((x, y - 2), warn_text, fill='#ffffff', font=font)

    src_path = Path(image_path)
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
    filename = f'annotated_{src_path.stem}_{timestamp}.jpg'
    output_path = os.path.join(config.ANNOTATED_FOLDER, filename)
    image.save(output_path, quality=92)

    rel_path = os.path.relpath(output_path, config.BASE_DIR)
    return {
        'path': rel_path.replace('\\', '/'),
        'url': _public_url(rel_path),
    }
