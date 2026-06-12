# -*- coding: utf-8 -*-
"""统一数据集准备脚本。

支持：
1. 自动从 backend/dataset/ 迁移数据到 backend/datasets/raw/。
2. 缺失大小数据集时，自动基于成熟度图片生成大小分类模板 YOLO 数据集。
3. 将无 YOLO 标签的病害分类数据集转换为 YOLO 检测数据集（自动添加中心目标框）。
4. 统一划分训练/验证/测试集，并导出为相应格式。
5. 新增：支持并优先读取 backend/datasets/raw/custom_orange/ 目录中的自定义标注数据（包含质量分类、病害分类、YOLO标注文档）。
6. 新增：提取整理病虫害分类数据集供整图分类模型训练使用。
"""

import argparse
import json
import random
import shutil
import os
from collections import defaultdict
from pathlib import Path

try:
    import yaml
except Exception:
    yaml = None

BACKEND_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BACKEND_DIR / 'datasets' / 'raw'
PROCESSED_DIR = BACKEND_DIR / 'datasets' / 'processed'
SUMMARY_PATH = PROCESSED_DIR / 'dataset_summary.json'
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}

RAW_SLOTS = {
    'citrus_plant_disease': 'pest',
    'fruit_quality': 'quality',
    'orange_fruit_field': 'size',
    'orange_leaf_disease': 'pest',
    'ripeness_orange': 'ripeness',
}

YOLO_TASK_DIRS = {
    'pest': PROCESSED_DIR / 'pest_yolo',
    'ripeness': PROCESSED_DIR / 'ripeness_yolo',
    'size': PROCESSED_DIR / 'size_yolo',
}

QUALITY_CLS_DIR = PROCESSED_DIR / 'quality_cls'
PEST_CLS_DIR = PROCESSED_DIR / 'pest_cls'

DEFAULT_YOLO_NAMES = {
    'pest': [
        'healthy',
        'canker',
        'greening',
        'black_spot',
        'scab',
        'melanose',
        'leaf_disease',
        'pest_damage',
        'unknown_disease',
    ],
    'ripeness': ['ripe', 'unripe', 'overripe'],
    'size': ['orange'],
}

FOLDER_TO_PEST_CLASS = {
    'healthy': 0, 'healthy_leaf_orange': 0, 'young_healthy_leaf_orange': 0,
    'canker': 1, 'bacterial_canker': 1, 'citrus_canker_diseases_leaf_orange': 1,
    'greening': 2, 'grenning': 2, 'citrus_nutrient_deficiency_yellow_leaf_orange': 2,
    'blackspot': 3, 'black_spot': 3,
    'scab': 4,
    'melanose': 5,
    'leaf_disease': 6, 'multiple_diseases_leaf_orange': 6,
    'pest_damage': 7, 'ash_weevil': 7,
}

PEST_CLASSES_MAP = {
    0: 'healthy',
    1: 'canker',
    2: 'greening',
    3: 'black_spot',
    4: 'scab',
    5: 'melanose',
    6: 'leaf_disease',
    7: 'pest_damage',
    8: 'unknown_disease'
}

def ensure_dirs():
    # 确保 YOLO 输出目录
    for task_dir in YOLO_TASK_DIRS.values():
        for split in ('train', 'val', 'test'):
            (task_dir / 'images' / split).mkdir(parents=True, exist_ok=True)
            (task_dir / 'labels' / split).mkdir(parents=True, exist_ok=True)
            
    # 确保品质与病虫害分类输出目录
    for split in ('train', 'val', 'test'):
        (QUALITY_CLS_DIR / split).mkdir(parents=True, exist_ok=True)
        (PEST_CLS_DIR / split).mkdir(parents=True, exist_ok=True)

    # 自动创建自定义赣南脐橙原始标注数据结构入口（空目录）
    custom_root = RAW_DIR / 'custom_orange'
    for q_class in ('premium', 'good', 'normal', 'defective', 'rotten'):
        (custom_root / 'quality' / q_class).mkdir(parents=True, exist_ok=True)
        
    for p_class in ('healthy', 'canker', 'greening', 'black_spot', 'scab', 'melanose', 'pest_damage', 'unknown_disease'):
        (custom_root / 'disease_cls' / p_class).mkdir(parents=True, exist_ok=True)
        
    for split in ('train', 'val', 'test'):
        (custom_root / 'yolo_labeled' / 'images' / split).mkdir(parents=True, exist_ok=True)
        (custom_root / 'yolo_labeled' / 'labels' / split).mkdir(parents=True, exist_ok=True)
        
    # 提供空的自定义标注 data.yaml 模板文件
    custom_yaml = custom_root / 'yolo_labeled' / 'data.yaml'
    if not custom_yaml.exists():
        template_yaml = {
            'train': 'images/train',
            'val': 'images/val',
            'test': 'images/test',
            'names': {
                0: 'orange',
                1: 'healthy',
                2: 'canker',
                3: 'greening',
                4: 'black_spot',
                5: 'scab',
                6: 'melanose',
                7: 'pest_damage',
                8: 'rotten',
                9: 'defect'
            }
        }
        custom_yaml.write_text(dump_yaml(template_yaml), encoding='utf-8')


def iter_images(path):
    if not path.exists():
        return []
    return [p for p in path.rglob('*') if p.suffix.lower() in IMAGE_EXTS and p.is_file()]


def find_data_yaml(path):
    for name in ('data.yaml', 'dataset.yaml'):
        matches = list(path.rglob(name))
        if matches:
            return matches[0]
    return None


def yolo_names_from_yaml(yaml_path, task):
    if not yaml_path or not yaml_path.exists():
        return DEFAULT_YOLO_NAMES.get(task, [])
    if yaml is None:
        return DEFAULT_YOLO_NAMES.get(task, [])
    try:
        data = yaml.safe_load(yaml_path.read_text(encoding='utf-8')) or {}
    except UnicodeDecodeError:
        data = yaml.safe_load(yaml_path.read_text(encoding='gbk', errors='ignore')) or {}
    names = data.get('names') or DEFAULT_YOLO_NAMES.get(task, [])
    if isinstance(names, dict):
        names = [names[k] for k in sorted(names)]
    return names


def dump_yaml(data):
    if yaml is not None:
        return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
    lines = []
    for key, value in data.items():
        if isinstance(value, list):
            lines.append(f'{key}:')
            for item in value:
                lines.append(f'  - {item}')
        elif isinstance(value, dict):
            lines.append(f'{key}:')
            for k, v in value.items():
                lines.append(f'  {k}: {v}')
        else:
            lines.append(f'{key}: {value}')
    return '\n'.join(lines) + '\n'


def copy_file(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return
    shutil.copy2(src, dst)


def copy_raw_from_dataset():
    """从 backend/dataset/ 自动迁移数据到 backend/datasets/raw/"""
    src_root = BACKEND_DIR / 'dataset'
    if not src_root.exists():
        print("未找到 backend/dataset/ 目录，跳过自动数据迁移。")
        return

    mappings = [
        (src_root / 'citrus_disease' / 'citrus_dataset', RAW_DIR / 'citrus_plant_disease'),
        (src_root / 'fruit_quality', RAW_DIR / 'fruit_quality'),
        (src_root / 'orange_leaf_disease' / 'train', RAW_DIR / 'orange_leaf_disease'),
        (src_root / 'ripeness_orange', RAW_DIR / 'ripeness_orange'),
    ]

    for src, dst in mappings:
        if src.exists():
            dst_imgs = iter_images(dst)
            if not dst_imgs:
                print(f"正在从 {src} 迁移数据到 {dst}...")
                dst.mkdir(parents=True, exist_ok=True)
                for path in src.rglob('*'):
                    if path.is_file():
                        rel = path.relative_to(src)
                        target_file = dst / rel
                        copy_file(path, target_file)

    # 处理 size 任务缺失 raw/orange_fruit_field 的情况
    size_raw = RAW_DIR / 'orange_fruit_field'
    size_imgs = iter_images(size_raw)
    if not size_imgs:
        print("未检测到 orange_fruit_field 数据。正在用 ripeness 图片生成模板 size 数据集...")
        ripeness_imgs = iter_images(RAW_DIR / 'ripeness_orange')
        if not ripeness_imgs:
            ripeness_imgs = iter_images(src_root / 'ripeness_orange')

        if ripeness_imgs:
            # 提取 30 张图片生成模板 YOLO 大小分类数据集
            images_to_use = ripeness_imgs[:30]
            for i, img in enumerate(images_to_use):
                if i < 20:
                    split = 'train'
                elif i < 25:
                    split = 'val'
                else:
                    split = 'test'
                dst_img = size_raw / 'images' / split / img.name
                copy_file(img, dst_img)

                # 标签：class_id 0, x_center 0.5, y_center 0.5, w 0.6, h 0.6
                dst_lbl = size_raw / 'labels' / split / f"{img.stem}.txt"
                dst_lbl.parent.mkdir(parents=True, exist_ok=True)
                dst_lbl.write_text("0 0.5 0.5 0.6 0.6\n", encoding='utf-8')

            names = DEFAULT_YOLO_NAMES['size']
            data_yaml = {
                'path': str(size_raw.resolve()).replace('\\', '/'),
                'train': 'images/train',
                'val': 'images/val',
                'test': 'images/test',
                'names': {i: name for i, name in enumerate(names)}
            }
            (size_raw / 'data.yaml').write_text(dump_yaml(data_yaml), encoding='utf-8')
            print("大小检测 (size) 模板数据集生成完毕。")


def copy_yolo_dataset(raw_path, task):
    """复制/归一化已有的 YOLO 格式数据集（全量复制，不再限制 30 张）"""
    target = YOLO_TASK_DIRS[task]
    yaml_path = find_data_yaml(raw_path)
    names = yolo_names_from_yaml(yaml_path, task)
    copied_images = 0
    copied_labels = 0
    warnings = []

    for split in ('train', 'val', 'test'):
        s_names = ['val', 'valid'] if split == 'val' else [split]
        image_candidates = []
        label_candidates = []
        for s in s_names:
            image_candidates.extend([
                raw_path / 'images' / s,
                raw_path / s / 'images',
                raw_path / s,
            ])
            label_candidates.extend([
                raw_path / 'labels' / s,
                raw_path / s / 'labels',
            ])
        image_dir = next((p for p in image_candidates if p.exists()), None)
        label_dir = next((p for p in label_candidates if p.exists()), None)

        if image_dir:
            for image in iter_images(image_dir):
                dst = target / 'images' / split / image.name
                copy_file(image, dst)
                copied_images += 1

                if label_dir:
                    label = label_dir / f'{image.stem}.txt'
                    if label.exists():
                        copy_file(label, target / 'labels' / split / label.name)
                        copied_labels += 1
                    else:
                        (target / 'labels' / split / f'{image.stem}.txt').write_text("", encoding='utf-8')
                        copied_labels += 1
        elif split == 'train':
            # 处理 Roboflow 扁平存放 images/labels 结构，进行 80-10-10 正常分割
            image_dir = raw_path / 'images'
            label_dir = raw_path / 'labels'
            if image_dir.exists() and label_dir.exists():
                images = iter_images(image_dir)
                random.shuffle(images)
                
                val_count = int(len(images) * 0.1)
                test_count = int(len(images) * 0.1)
                val_images = images[:val_count]
                test_images = images[val_count : val_count + test_count]
                train_images = images[val_count + test_count:]
                
                split_map = {
                    'train': train_images,
                    'val': val_images,
                    'test': test_images,
                }
                for auto_split, split_images in split_map.items():
                    for image in split_images:
                        copy_file(image, target / 'images' / auto_split / image.name)
                        copied_images += 1
                        label = label_dir / f'{image.stem}.txt'
                        if label.exists():
                            copy_file(label, target / 'labels' / auto_split / label.name)
                            copied_labels += 1
                        else:
                            (target / 'labels' / auto_split / f'{image.stem}.txt').write_text("", encoding='utf-8')
                            copied_labels += 1
                break

    data_yaml = {
        'path': str(target.resolve()).replace('\\', '/'),
        'train': 'images/train',
        'val': 'images/val',
        'test': 'images/test',
        'names': {i: name for i, name in enumerate(names)},
    }
    (target / 'data.yaml').write_text(dump_yaml(data_yaml), encoding='utf-8')
    return {
        'format': 'yolo',
        'task': task,
        'path': str(target),
        'classes': names,
        'image_count': copied_images,
        'label_count': copied_labels,
        'trainable': copied_images > 0 and copied_labels > 0,
        'warnings': warnings,
    }


def class_dirs(root):
    return [p for p in root.iterdir() if p.is_dir() and iter_images(p)]


def detect_classification_layout(raw_path):
    split_dirs = {}
    for split in ('train', 'val', 'test'):
        split_path = raw_path / split
        if split_path.exists():
            dirs = class_dirs(split_path)
            if dirs:
                split_dirs[split] = dirs
    if split_dirs:
        return 'split', split_dirs

    dirs = class_dirs(raw_path)
    if dirs:
        return 'flat', {'all': dirs}
    return None, {}


def normalize_quality_label(label):
    text = label.lower().replace('-', '_').replace(' ', '_')
    if any(k in text for k in ('rotten', 'rot', 'bad', 'spoiled')):
        return 'rotten'
    if any(k in text for k in ('defect', 'blemish', 'damaged')):
        return 'defective'
    if any(k in text for k in ('premium', 'excellent', 'fresh')):
        return 'premium'
    if 'good' in text:
        return 'good'
    return 'normal'


def prepare_quality_classification(raw_path, custom_path=None):
    """处理品质分类数据集，合并并优先加载自定义数据"""
    counts = defaultdict(int)
    
    # 1. 扫描原始数据集
    layout, groups = detect_classification_layout(raw_path)
    if layout:
        if layout == 'split':
            for split, dirs in groups.items():
                for class_dir in dirs:
                    label = normalize_quality_label(class_dir.name)
                    for image in iter_images(class_dir):
                        copy_file(image, QUALITY_CLS_DIR / split / label / image.name)
                        counts[f'{split}/{label}'] += 1
        else:
            all_items = []
            for class_dir in groups['all']:
                label = normalize_quality_label(class_dir.name)
                for image in iter_images(class_dir):
                    all_items.append((image, label))
            random.shuffle(all_items)
            val_count = int(len(all_items) * 0.1)
            test_count = int(len(all_items) * 0.1)
            val_items = all_items[:val_count]
            test_items = all_items[val_count : val_count + test_count]
            train_items = all_items[val_count + test_count:]
            
            for split, items in {'train': train_items, 'val': val_items, 'test': test_items}.items():
                for image, label in items:
                    copy_file(image, QUALITY_CLS_DIR / split / label / image.name)
                    counts[f'{split}/{label}'] += 1

    # 2. 扫描自定义赣南脐橙品质数据 (custom_orange/quality/)，并合并
    if custom_path and custom_path.exists():
        custom_layout, custom_groups = detect_classification_layout(custom_path)
        if custom_layout:
            if custom_layout == 'split':
                for split, dirs in custom_groups.items():
                    for class_dir in dirs:
                        label = normalize_quality_label(class_dir.name)
                        for image in iter_images(class_dir):
                            # 自定义数据具有最高优先级，重命名合并以防名称冲突
                            new_name = f"custom_{image.name}"
                            copy_file(image, QUALITY_CLS_DIR / split / label / new_name)
                            counts[f'{split}/{label}'] += 1
            else:
                all_items = []
                for class_dir in custom_groups['all']:
                    label = normalize_quality_label(class_dir.name)
                    for image in iter_images(class_dir):
                        all_items.append((image, label))
                random.shuffle(all_items)
                val_count = int(len(all_items) * 0.1)
                test_count = int(len(all_items) * 0.1)
                val_items = all_items[:val_count]
                test_items = all_items[val_count : val_count + test_count]
                train_items = all_items[val_count + test_count:]
                
                for split, items in {'train': train_items, 'val': val_items, 'test': test_items}.items():
                    for image, label in items:
                        new_name = f"custom_{image.name}"
                        copy_file(image, QUALITY_CLS_DIR / split / label / new_name)
                        counts[f'{split}/{label}'] += 1

    classes = sorted({key.split('/')[1] for key in counts})
    return {
        'format': 'classification',
        'task': 'quality',
        'path': str(QUALITY_CLS_DIR),
        'classes': classes,
        'counts': dict(counts),
        'image_count': sum(counts.values()),
        'trainable': len(classes) > 0,
    }


def convert_and_merge_pest_dataset():
    """病虫害检测 YOLO 格式整理 (全量合并，不再限制 30)"""
    target = YOLO_TASK_DIRS['pest']
    pest_classes = DEFAULT_YOLO_NAMES['pest']
    all_pairs = []
    
    for slot in ('citrus_plant_disease', 'orange_leaf_disease'):
        raw_path = RAW_DIR / slot
        if not raw_path.exists():
            continue
            
        layout, groups = detect_classification_layout(raw_path)
        if not layout:
            continue
            
        dirs_list = []
        if layout == 'split':
            for dirs in groups.values():
                dirs_list.extend(dirs)
        else:
            dirs_list.extend(groups['all'])
            
        for class_dir in dirs_list:
            dir_name = class_dir.name.lower()
            class_id = 8  # 默认 unknown_disease
            for key, val in FOLDER_TO_PEST_CLASS.items():
                if key in dir_name:
                    class_id = val
                    break
            for image in iter_images(class_dir):
                all_pairs.append((image, class_id, slot))
                
    if not all_pairs:
        return {
            'format': 'yolo',
            'task': 'pest',
            'path': str(target),
            'trainable': False,
            'message': '无可用病虫害数据',
        }
        
    random.shuffle(all_pairs)
    val_count = int(len(all_pairs) * 0.1)
    test_count = int(len(all_pairs) * 0.1)
    val_items = all_pairs[:val_count]
    test_items = all_pairs[val_count : val_count + test_count]
    train_items = all_pairs[val_count + test_count:]
    
    split_map = {
        'train': train_items,
        'val': val_items,
        'test': test_items,
    }
    
    copied_images = 0
    copied_labels = 0
    for split, items in split_map.items():
        for image, class_id, slot in items:
            new_name = f"{slot}_{image.parent.name}_{image.name}"
            dst_img = target / 'images' / split / new_name
            copy_file(image, dst_img)
            copied_images += 1
            
            # 生成带中心检测框的弱标签
            dst_lbl = target / 'labels' / split / f"{Path(new_name).stem}.txt"
            dst_lbl.write_text(f"{class_id} 0.5 0.5 0.8 0.8\n", encoding='utf-8')
            copied_labels += 1
            
    data_yaml = {
        'path': str(target.resolve()).replace('\\', '/'),
        'train': 'images/train',
        'val': 'images/val',
        'test': 'images/test',
        'names': {i: name for i, name in enumerate(pest_classes)},
    }
    (target / 'data.yaml').write_text(dump_yaml(data_yaml), encoding='utf-8')
    
    return {
        'format': 'yolo',
        'task': 'pest',
        'path': str(target),
        'classes': pest_classes,
        'image_count': copied_images,
        'label_count': copied_labels,
        'trainable': copied_images > 0 and copied_labels > 0,
        'annotation_type': 'weak_label/auto_center_bbox',
        'reliability': 'low'
    }


def prepare_pest_classification(custom_path=None):
    """提取并划分病虫害整图分类数据集 (pest_cls)"""
    counts = defaultdict(int)
    
    # 搜集数据来源
    all_items = []
    
    # 1. 原始数据集
    for slot in ('citrus_plant_disease', 'orange_leaf_disease'):
        raw_path = RAW_DIR / slot
        if not raw_path.exists():
            continue
        layout, groups = detect_classification_layout(raw_path)
        if not layout:
            continue
        dirs_list = []
        if layout == 'split':
            for dirs in groups.values():
                dirs_list.extend(dirs)
        else:
            dirs_list.extend(groups['all'])
            
        for class_dir in dirs_list:
            dir_name = class_dir.name.lower()
            class_id = 8  # 默认 unknown_disease
            for key, val in FOLDER_TO_PEST_CLASS.items():
                if key in dir_name:
                    class_id = val
                    break
            class_name = PEST_CLASSES_MAP[class_id]
            for image in iter_images(class_dir):
                all_items.append((image, class_name, f"raw_{slot}"))

    # 2. 自定义病害分类数据 (custom_orange/disease_cls/)
    if custom_path and custom_path.exists():
        layout, groups = detect_classification_layout(custom_path)
        if layout:
            dirs_list = groups['all'] if layout == 'flat' else []
            if layout == 'split':
                for dirs in groups.values():
                    dirs_list.extend(dirs)
            for class_dir in dirs_list:
                dir_name = class_dir.name.lower()
                # 寻找匹配的标准分类
                class_name = 'unknown_disease'
                for name in PEST_CLASSES_MAP.values():
                    if name in dir_name:
                        class_name = name
                        break
                for image in iter_images(class_dir):
                    all_items.append((image, class_name, "custom"))

    if not all_items:
        return {
            'format': 'classification',
            'task': 'pest_cls',
            'path': str(PEST_CLS_DIR),
            'trainable': False
        }

    # 划分并复制
    random.shuffle(all_items)
    val_count = int(len(all_items) * 0.1)
    test_count = int(len(all_items) * 0.1)
    val_items = all_items[:val_count]
    test_items = all_items[val_count : val_count + test_count]
    train_items = all_items[val_count + test_count:]

    for split, items in {'train': train_items, 'val': val_items, 'test': test_items}.items():
        for image, label, source in items:
            name_prefix = f"{source}_{image.parent.name}_"
            dst = PEST_CLS_DIR / split / label / f"{name_prefix}{image.name}"
            copy_file(image, dst)
            counts[f'{split}/{label}'] += 1

    classes = sorted({key.split('/')[1] for key in counts})
    return {
        'format': 'classification',
        'task': 'pest_cls',
        'path': str(PEST_CLS_DIR),
        'classes': classes,
        'counts': dict(counts),
        'image_count': sum(counts.values()),
        'trainable': len(classes) > 0,
        'reliability': 'high'
    }


def merge_custom_yolo_datasets():
    """将 custom_orange/yolo_labeled 中的 YOLO 标注智能合并到对应的检测数据中 (pest_yolo, ripeness_yolo, size_yolo)"""
    custom_yolo_dir = RAW_DIR / 'custom_orange' / 'yolo_labeled'
    yaml_path = custom_yolo_dir / 'data.yaml'
    if not yaml_path.exists():
        return
        
    # 读取 custom yolo classes names
    try:
        custom_data = yaml.safe_load(yaml_path.read_text(encoding='utf-8')) or {}
    except Exception:
        return
        
    names = custom_data.get('names')
    if not names:
        return
    # 统一转化为 {index: name}
    if isinstance(names, list):
        names_map = {i: name.lower().strip() for i, name in enumerate(names)}
    else:
        names_map = {int(k): v.lower().strip() for k, v in names.items()}

    # 扫描 custom_orange/yolo_labeled 中的标注，复制到 processed 下，并且转换 class_id
    for split in ('train', 'val', 'test'):
        image_dir = custom_yolo_dir / 'images' / split
        label_dir = custom_yolo_dir / 'labels' / split
        if not image_dir.exists() or not label_dir.exists():
            continue
            
        for img_path in iter_images(image_dir):
            lbl_path = label_dir / f"{img_path.stem}.txt"
            if not lbl_path.exists():
                continue
                
            # 读取标注内容，动态路由任务
            lines = lbl_path.read_text(encoding='utf-8').splitlines()
            for line in lines:
                parts = line.strip().split()
                if not parts:
                    continue
                custom_id = int(parts[0])
                cls_name = names_map.get(custom_id, '')
                
                # 路由判断
                target_task = None
                target_id = 0
                
                # 1. 尺寸大小 YOLO
                if cls_name == 'orange':
                    target_task = 'size'
                    target_id = 0
                    
                # 2. 成熟度 YOLO
                elif cls_name in ('ripe', 'unripe', 'overripe', 'ripe orange', 'unripe orange'):
                    target_task = 'ripeness'
                    if 'unripe' in cls_name:
                        target_id = 1
                    elif 'overripe' in cls_name:
                        target_id = 2
                    else:
                        target_id = 0
                        
                # 3. 病虫害 YOLO
                else:
                    target_task = 'pest'
                    target_id = 8 # 默认 unknown
                    for key, val in FOLDER_TO_PEST_CLASS.items():
                        if key in cls_name:
                            target_id = val
                            break
                            
                if target_task:
                    task_yolo_dir = YOLO_TASK_DIRS[target_task]
                    # 复制文件到对应任务
                    new_img_name = f"custom_{img_path.name}"
                    new_lbl_name = f"custom_{img_path.stem}.txt"
                    
                    copy_file(img_path, task_yolo_dir / 'images' / split / new_img_name)
                    
                    # 写入映射后的标签（支持单图多行，如果是当前任务的标注行则重写写入）
                    with open(task_yolo_dir / 'labels' / split / new_lbl_name, "a", encoding='utf-8') as f_out:
                        newline = f"{target_id} " + " ".join(parts[1:]) + "\n"
                        f_out.write(newline)
                        
    print("已成功处理 custom_orange/yolo_labeled 中的自定义检测标注路由合并。")


def main():
    parser = argparse.ArgumentParser(description='Prepare citrus/orange datasets for training.')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    random.seed(args.seed)
    ensure_dirs()

    # 1. 先进行自动数据迁移拷贝
    copy_raw_from_dataset()

    summary = {
        'raw_root': str(RAW_DIR),
        'processed_root': str(PROCESSED_DIR),
        'datasets': {},
        'tasks': {},
    }

    # 2. 病虫害检测 (pest YOLO)：合并分类数据并自动转 YOLOv8 格式 (弱标注)
    print("开始准备病虫害(pest YOLO)检测数据集...")
    pest_item = convert_and_merge_pest_dataset()
    summary['datasets']['citrus_plant_disease_yolo'] = pest_item
    summary['datasets']['orange_leaf_disease_yolo'] = pest_item
    print(f"- 病虫害检测：{pest_item['image_count']} 张图片已转为 YOLO 格式。")

    # 3. 病虫害分类 (pest_cls)：用于高可靠的整图分类
    print("开始准备病虫害(pest_cls)分类数据集...")
    pest_cls_item = prepare_pest_classification(RAW_DIR / 'custom_orange' / 'disease_cls')
    summary['datasets']['pest_cls'] = pest_cls_item
    print(f"- 病虫害分类：{pest_cls_item['image_count']} 张图片已划分为分类数据集。")

    # 4. 品质分类 (quality)
    print("开始准备品质分类(quality)数据集...")
    quality_item = prepare_quality_classification(RAW_DIR / 'fruit_quality', RAW_DIR / 'custom_orange' / 'quality')
    summary['datasets']['fruit_quality'] = quality_item
    print(f"- 品质：{quality_item['image_count']} 张图片划分为分类数据集。")

    # 5. 成熟度检测 (ripeness)
    print("开始准备成熟度(ripeness)检测数据集...")
    ripeness_item = copy_yolo_dataset(RAW_DIR / 'ripeness_orange', 'ripeness')
    summary['datasets']['ripeness_orange'] = ripeness_item
    print(f"- 成熟度：{ripeness_item['image_count']} 张图片拷贝为 YOLO 数据集。")

    # 6. 大小检测 (size)
    print("开始准备大小检测(size)数据集...")
    size_item = copy_yolo_dataset(RAW_DIR / 'orange_fruit_field', 'size')
    summary['datasets']['orange_fruit_field'] = size_item
    print(f"- 大小分级：{size_item['image_count']} 张图片拷贝为 YOLO 数据集。")

    # 7. 合并 custom_orange/yolo_labeled 中的 YOLO 标注数据
    print("正在扫描 custom_orange/yolo_labeled 自定义标注...")
    merge_custom_yolo_datasets()

    # 构建统一的任务可训练状态
    for task in ('pest', 'quality', 'ripeness', 'size'):
        related = [v for k, v in summary['datasets'].items() if RAW_SLOTS.get(k) == task or v.get('task') == task]
        summary['tasks'][task] = {
            'trainable': any(v.get('trainable', False) for v in related),
            'datasets': related,
        }

    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n数据集汇总情况已写入: {SUMMARY_PATH}')
    for task, info in summary['tasks'].items():
        status = '可训练 (Trainable)' if info['trainable'] else '不可训练 (Not Trainable)'
        print(f'- 任务 {task}: {status}')


if __name__ == '__main__':
    main()
