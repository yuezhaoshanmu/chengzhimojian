# -*- coding: utf-8 -*-
"""训练病虫害 YOLO 检测模型。"""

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
        raise SystemExit(f'未找到数据配置: {data_yaml}，请先运行 training/prepare_datasets.py')
    root = data_yaml.parent
    train_images = list((root / 'images' / 'train').glob('*'))
    train_labels = list((root / 'labels' / 'train').glob('*.txt'))
    if not train_images or not train_labels:
        raise SystemExit('pest_yolo 缺少 train 图片或标签，请放入带 bbox 的 YOLO 数据集后再训练。')


def main():
    parser = argparse.ArgumentParser(description='Train pest YOLO model.')
    parser.add_argument('--data', default='datasets/processed/pest_yolo/data.yaml')
    parser.add_argument('--model', default='yolov8n.pt')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--name', default='pest_yolo')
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
        project=str(BACKEND_DIR / 'runs' / 'pest'),
        name=args.name,
        exist_ok=True,
        fraction=args.fraction,
        workers=0,
        val=False,
    )

    save_dir = Path(getattr(results, 'save_dir', BACKEND_DIR / 'runs' / 'pest' / args.name))
    best_pt = save_dir / 'weights' / 'best.pt'
    target = BACKEND_DIR / 'models' / 'pest_best.pt'
    target.parent.mkdir(parents=True, exist_ok=True)
    if best_pt.exists():
        shutil.copy2(best_pt, target)

    metrics = {
        'task': 'pest',
        'model': args.model,
        'data': str(data_yaml),
        'epochs': args.epochs,
        'imgsz': args.imgsz,
        'batch': args.batch,
        'best_pt': str(target) if target.exists() else None,
        'run_dir': str(save_dir),
    }
    metrics_path = BACKEND_DIR / 'outputs' / 'metrics' / 'pest_metrics.json'
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'训练完成，best.pt: {target}')
    print(f'指标摘要: {metrics_path}')


if __name__ == '__main__':
    main()
