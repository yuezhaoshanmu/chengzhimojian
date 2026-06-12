# -*- coding: utf-8 -*-
"""导出模型为 ONNX 等部署格式。"""

import argparse
import shutil
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BACKEND_DIR / 'models'
EXPORT_DIR = MODEL_DIR / 'exported'


def main():
    parser = argparse.ArgumentParser(description='Export trained pt models.')
    parser.add_argument('--format', default='onnx', choices=['onnx', 'torchscript'])
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--models', nargs='*', default=['pest_best.pt', 'quality_best.pt', 'ripeness_best.pt', 'size_best.pt'])
    args = parser.parse_args()

    try:
        from ultralytics import YOLO
    except Exception as exc:
        raise SystemExit(f'缺少 ultralytics 依赖，请先安装 requirements.txt: {exc}')

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for name in args.models:
        pt_path = MODEL_DIR / name
        if not pt_path.exists():
            print(f'跳过，模型未训练: {pt_path}')
            continue

        model = YOLO(str(pt_path))
        exported = model.export(format=args.format, imgsz=args.imgsz)
        exported_path = Path(exported)
        target = EXPORT_DIR / exported_path.name
        if exported_path.exists() and exported_path.resolve() != target.resolve():
            shutil.copy2(exported_path, target)
        print(f'导出完成: {target if target.exists() else exported_path}')


if __name__ == '__main__':
    main()
