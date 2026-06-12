# -*- coding: utf-8 -*-
"""训练成熟度 YOLO 检测模型。"""

import argparse
import json
import shutil
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]


def resolve_path(value):
    path = Path(value)
    if path.is_absolute():
        return path
    for candidate in (Path.cwd() / path, BACKEND_DIR / path, BACKEND_DIR.parent / path):
        if candidate.exists():
            return candidate
    return BACKEND_DIR / path


def ensure_trainable(data_yaml):
    if not data_yaml.exists():
        raise SystemExit('未找到 ripeness_yolo/data.yaml。若当前只有分类数据，请先转换为 YOLO bbox 标签后再训练检测模型。')
    root = data_yaml.parent
    train_images = list((root / 'images' / 'train').glob('*'))
    train_labels = list((root / 'labels' / 'train').glob('*.txt'))
    if not train_images or not train_labels:
        raise SystemExit('ripeness_yolo 缺少 train 图片或标签，暂不能训练成熟度检测模型。')


def main():
    parser = argparse.ArgumentParser(description='Train ripeness YOLO model.')
    parser.add_argument('--data', default='datasets/processed/ripeness_yolo/data.yaml')
    parser.add_argument('--model', default='yolov8n.pt')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--name', default='ripeness_yolo')
    parser.add_argument('--fraction', type=float, default=1.0)
    args = parser.parse_args()

    data_yaml = resolve_path(args.data)
    ensure_trainable(data_yaml)

    try:
        from ultralytics import YOLO
    except Exception as exc:
        raise SystemExit(f'缺少 ultralytics 依赖，请先安装 requirements.txt: {exc}')

    model = YOLO(args.model)
    results = model.train(
        data=str(data_yaml),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        project=str(BACKEND_DIR / 'runs' / 'ripeness'),
        name=args.name,
        exist_ok=True,
        fraction=args.fraction,
        workers=0,
    )

    save_dir = Path(getattr(results, 'save_dir', BACKEND_DIR / 'runs' / 'ripeness' / args.name))
    best_pt = save_dir / 'weights' / 'best.pt'
    target = BACKEND_DIR / 'models' / 'ripeness_best.pt'
    target.parent.mkdir(parents=True, exist_ok=True)
    if best_pt.exists():
        shutil.copy2(best_pt, target)

    metrics = {
        'task': 'ripeness',
        'model': args.model,
        'data': str(data_yaml),
        'epochs': args.epochs,
        'imgsz': args.imgsz,
        'batch': args.batch,
        'best_pt': str(target) if target.exists() else None,
        'run_dir': str(save_dir),
    }
    metrics_path = BACKEND_DIR / 'outputs' / 'metrics' / 'ripeness_metrics.json'
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'训练完成，best.pt: {target}')


if __name__ == '__main__':
    main()
