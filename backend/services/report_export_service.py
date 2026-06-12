# -*- coding: utf-8 -*-
"""Excel report export for recent valid AI detection records."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import config
from models import db
from models.detect import DetectionRecord
from services.history_record_utils import (
    abs_path_from_url_or_path,
    apply_valid_record_sql_filters,
    filter_valid_records,
    preferred_image_value,
    public_url,
    record_to_payload,
)


def _safe_text(value: Any, default: str = "-") -> str:
    if value is None or value == "":
        return default
    return str(value)


def _pick_image_path(payload: Dict[str, Any]) -> str:
    image_value = preferred_image_value(payload)
    return abs_path_from_url_or_path(image_value)


def _record_row(record: DetectionRecord, seq: int) -> Dict[str, Any]:
    payload = record_to_payload(record)
    raw = payload.get("raw_result") or {}
    diagnosis = payload.get("diagnosis") or raw.get("diagnosis") or {}
    summary = raw.get("summary") or payload.get("summary") or {}
    advice = raw.get("advice") or payload.get("advice") or []
    if isinstance(advice, list):
        suggestion = diagnosis.get("suggestion") or "；".join(str(item) for item in advice if item)
    else:
        suggestion = diagnosis.get("suggestion") or str(advice)

    object_type = payload.get("object_type") or raw.get("object_type") or ""
    object_text = {"orange": "赣南脐橙", "leaf": "叶片"}.get(object_type, _safe_text(object_type, "未识别"))

    return {
        "seq": seq,
        "created_at": payload.get("created_at") or "",
        "object_type": object_text,
        "disease_type": diagnosis.get("disease_type") or payload.get("disease_type") or payload.get("pest_type") or "-",
        "quality_grade": diagnosis.get("quality_grade") or payload.get("quality_grade") or summary.get("quality_grade_zh") or summary.get("quality_grade") or "-",
        "maturity": diagnosis.get("maturity") or payload.get("ripeness") or summary.get("ripeness_zh") or summary.get("ripeness") or "-",
        "size_grade": diagnosis.get("size_grade") or payload.get("size_grade") or summary.get("size_grade_zh") or summary.get("size_grade") or "-",
        "risk_level": diagnosis.get("risk_level") or summary.get("risk_level") or "-",
        "confidence": diagnosis.get("confidence") if diagnosis.get("confidence") is not None else payload.get("confidence") or summary.get("confidence") or 0,
        "detection_count": diagnosis.get("disease_count") if diagnosis.get("disease_count") is not None else len(payload.get("detections") or []),
        "suggestion": suggestion or "-",
        "image_path": _pick_image_path(payload),
        "image_url": public_url(preferred_image_value(payload)),
    }


def recent_valid_records(user_id: Optional[int] = None, limit: int = 20) -> List[DetectionRecord]:
    query = DetectionRecord.query.filter_by(type="image")
    if user_id:
        query = query.filter_by(user_id=user_id)
    query = apply_valid_record_sql_filters(query, DetectionRecord).order_by(db.desc(DetectionRecord.created_at))

    records: List[DetectionRecord] = []
    page_size = max(limit * 4, 40)
    offset = 0
    while len(records) < limit:
        batch = query.offset(offset).limit(page_size).all()
        if not batch:
            break
        records.extend(filter_valid_records(batch, check_image_exists=True))
        offset += page_size
    return records[:limit]


def export_recent_valid_records_excel(user_id: Optional[int] = None, limit: int = 20) -> str:
    try:
        from openpyxl import Workbook
        from openpyxl.drawing.image import Image as ExcelImage
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except Exception as exc:  # pragma: no cover - surfaced as API error
        raise RuntimeError("缺少 openpyxl，无法导出 Excel，请先安装 requirements.txt 中的 openpyxl。") from exc

    records = recent_valid_records(user_id=user_id, limit=limit)
    rows = [_record_row(record, idx + 1) for idx, record in enumerate(records)]

    output_dir = Path(config.REPORT_FOLDER)
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"橙智眸鉴_最近20次检测报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    output_path = output_dir / filename

    wb = Workbook()
    ws = wb.active
    ws.title = "最近20次有效检测"
    headers = [
        "序号",
        "检测时间",
        "识别对象",
        "病虫害诊断类型",
        "品质等级",
        "成熟度",
        "大小等级",
        "风险等级",
        "综合置信度",
        "检测数量",
        "综合建议",
        "AI 检测标注图片",
    ]
    ws.append(headers)

    header_fill = PatternFill("solid", fgColor="1F7A4D")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    widths = [8, 20, 14, 22, 14, 14, 14, 14, 14, 12, 44, 28]
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width

    for row_idx, row in enumerate(rows, start=2):
        values = [
            row["seq"],
            row["created_at"],
            row["object_type"],
            row["disease_type"],
            row["quality_grade"],
            row["maturity"],
            row["size_grade"],
            row["risk_level"],
            float(row["confidence"] or 0),
            row["detection_count"],
            row["suggestion"],
            "",
        ]
        ws.append(values)
        ws.cell(row_idx, 9).number_format = "0.00%"
        for col_idx in range(1, len(headers) + 1):
            ws.cell(row_idx, col_idx).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.cell(row_idx, 11).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.row_dimensions[row_idx].height = 92

        image_path = row["image_path"]
        if image_path and os.path.isfile(image_path):
            try:
                img = ExcelImage(image_path)
                max_w, max_h = 180, 110
                ratio = min(max_w / max(1, img.width), max_h / max(1, img.height), 1.0)
                img.width = int(img.width * ratio)
                img.height = int(img.height * ratio)
                ws.add_image(img, f"L{row_idx}")
            except Exception:
                ws.cell(row_idx, 12).value = row["image_url"] or "图片嵌入失败"
        else:
            ws.cell(row_idx, 12).value = "图片缺失"

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:L{max(1, len(rows) + 1)}"
    wb.save(output_path)
    return str(output_path.resolve())
