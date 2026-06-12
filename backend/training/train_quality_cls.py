# -*- coding: utf-8 -*-
"""训练品质优劣 YOLO 分类模型。"""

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


def ensure_trainable(data_dir):
    train_dir = data_dir / 'train'
    if not train_dir.exists():
        raise SystemExit(f'未找到分类训练目录: {train_dir}，请先运行 training/prepare_datasets.py')
    classes = [p.name for p in train_dir.iterdir() if p.is_dir() and any(p.iterdir())]
    if not classes:
        raise SystemExit('quality_cls/train 下没有类别图片，请先放入 fruit-quality-classification 数据集。')
    return sorted(classes)


def main():
    parser = argparse.ArgumentParser(description='Train quality classification model.')
    parser.add_argument('--data', default='datasets/processed/quality_cls')
    parser.add_argument('--model', default='yolov8n-cls.pt')
    parser.add_argument('--epochs', type=int, default=30)
    parser.add_argument('--imgsz', type=int, default=224)
    parser.add_argument('--batch', type=int, default=16)
    parser.add_argument('--name', default='quality_cls')
    parser.add_argument('--fraction', type=float, default=1.0)
    args = parser.parse_args()

    data_dir = resolve_path(args.data)
    classes = ensure_trainable(data_dir)

    try:
        from ultralytics import YOLO
    except Exception as exc:
        raise SystemExit(f'缺少 ultralytics 依赖，请先安装 requirements.txt: {exc}')

    model = YOLO(args.model)
    results = model.train(
        data=str(data_dir),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        project=str(BACKEND_DIR / 'runs' / 'quality'),
        name=args.name,
        exist_ok=True,
        fraction=args.fraction,
        workers=0,
    )

    save_dir = Path(getattr(results, 'save_dir', BACKEND_DIR / 'runs' / 'quality' / args.name))
    best_pt = save_dir / 'weights' / 'best.pt'
    target = BACKEND_DIR / 'models' / 'quality_best.pt'
    target.parent.mkdir(parents=True, exist_ok=True)
    if best_pt.exists():
        shutil.copy2(best_pt, target)

    metrics = {
        'task': 'quality',
        'model': args.model,
        'data': str(data_dir),
        'classes': classes,
        'epochs': args.epochs,
        'imgsz': args.imgsz,
        'batch': args.batch,
        'best_pt': str(target) if target.exists() else None,
        'run_dir': str(save_dir),
        'confusion_matrix': str(save_dir / 'confusion_matrix.png'),
    }
    metrics_path = BACKEND_DIR / 'outputs' / 'metrics' / 'quality_metrics.json'
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'训练完成，best.pt: {target}')
    print(f'指标摘要: {metrics_path}')


if __name__ == '__main__':
    main()
