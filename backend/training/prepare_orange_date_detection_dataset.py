# -*- coding: utf-8 -*-
"""读取 orange_date 数据集，转换为 YOLOv8 检测格式并划分为 train/val/test"""
import os
import json
import glob
import shutil
import random
from collections import Counter
from pathlib import Path

random.seed(42)

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = str(BACKEND_DIR / "dataset" / "orange_date")
OUTPUT_DET_DIR = str(BACKEND_DIR / "datasets" / "orange_date_detect")
OUTPUT_SEG_DIR = str(BACKEND_DIR / "datasets" / "orange_date_seg")
SUMMARY_PATH = str(BACKEND_DIR / "datasets" / "orange_date_processed" / "detection_summary.json")

CLASSES = [
    'blackspot', 'greening', 'canker', 'unripe', 'fresh',  # Fruit (0-4)
    'Healthy', 'HLB', 'Greasy_spot', 'Citrus_leafminer', 'Texas_mite', 
    'Red_scale', 'Red_scale_sequelae', 'Fe', 'Mg', 'Mn', 'N', 'Zn'  # Leaf (5-16)
]

CLASSES_ZH = {
    'blackspot': "腐坏 / 黑斑腐坏",
    'greening': "黄龙病果",
    'canker': "溃疡病果",
    'unripe': "未成熟果",
    'fresh': "新鲜正常果",
    'Healthy': "健康叶片",
    'HLB': "黄龙病叶片",
    'Greasy_spot': "脂点黄斑病",
    'Citrus_leafminer': "柑橘潜叶蛾",
    'Texas_mite': "德克萨斯柑橘螨 / 侧多食跗线螨",
    'Red_scale': "红圆蚧 / 红介壳虫",
    'Red_scale_sequelae': "红圆蚧后遗症叶片",
    'Fe': "缺铁",
    'Mg': "缺镁",
    'Mn': "缺锰",
    'N': "缺氮",
    'Zn': "缺锌"
}

def map_label(shape_label, parent_folder):
    """根据文件夹及规则，映射标注名称到标准名"""
    # 纠正特定文件夹中的错误标注
    if parent_folder == 'HLB' and shape_label == 'Healthy':
        return 'HLB'
    if parent_folder == 'Healthy' and shape_label == 'Greasyspot':
        return 'Healthy'
        
    # 一般化映射
    label_norm = shape_label.lower().replace('_', '').replace(' ', '')
    if label_norm == 'grenning':
        return 'greening'
        
    norm_to_std = {
        'blackspot': 'blackspot',
        'greening': 'greening',
        'canker': 'canker',
        'unripe': 'unripe',
        'fresh': 'fresh',
        'healthy': 'Healthy',
        'hlb': 'HLB',
        'greasyspot': 'Greasy_spot',
        'citrusleafminer': 'Citrus_leafminer',
        'texasmite': 'Texas_mite',
        'redscale': 'Red_scale',
        'redscalesequelae': 'Red_scale_sequelae',
        'fe': 'Fe',
        'mg': 'Mg',
        'mn': 'Mn',
        'n': 'N',
        'zn': 'Zn'
    }
    return norm_to_std.get(label_norm, shape_label)

def prepare_dataset():
    # 清理历史可能存在的导出目录，重新创建
    for d in [OUTPUT_DET_DIR, OUTPUT_SEG_DIR]:
        if os.path.exists(d):
            shutil.rmtree(d)
            
    # 创建检测和分割的目录结构
    for base_dir in [OUTPUT_DET_DIR, OUTPUT_SEG_DIR]:
        for split in ['train', 'val', 'test']:
            os.makedirs(os.path.join(base_dir, 'images', split), exist_ok=True)
            os.makedirs(os.path.join(base_dir, 'labels', split), exist_ok=True)

    img_extensions = ["*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp"]
    image_paths = []
    for ext in img_extensions:
        image_paths.extend(glob.glob(os.path.join(DATASET_DIR, "**", ext), recursive=True))

    annotated_records = []
    warnings_list = []
    
    # 收集有标注的图片
    for img_path in image_paths:
        img_dir = os.path.dirname(img_path)
        img_name = os.path.basename(img_path)
        name_no_ext, ext = os.path.splitext(img_name)
        parent_folder = os.path.basename(img_dir)
        
        # 兼容读取 LabelMe JSON
        json_path = os.path.join(img_dir, name_no_ext + ".json")
        txt_path = os.path.join(img_dir, name_no_ext + ".txt")
        
        shapes = []
        img_w, img_h = 0, 0
        
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                img_w = data.get("imageWidth")
                img_h = data.get("imageHeight")
                shapes = data.get("shapes", [])
            except Exception as e:
                warnings_list.append(f"解析JSON失败 {json_path}: {e}")
        elif os.path.exists(txt_path):
            # 兼容 YOLO txt 格式（从 labels 目录或者同级读取）
            # 读取图片大小以换算
            try:
                from PIL import Image
                with Image.open(img_path) as im:
                    img_w, img_h = im.size
                with open(txt_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        # 换算回 points 以便于统一处理
                        class_idx = int(parts[0])
                        # 确保 class_idx 在 CLASSES 范围内
                        if 0 <= class_idx < len(CLASSES):
                            lbl = CLASSES[class_idx]
                        else:
                            lbl = "unknown"
                        cx, cy, w, h = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
                        # points: [[x1, y1], [x2, y2]]
                        x1 = (cx - w / 2) * img_w
                        y1 = (cy - h / 2) * img_h
                        x2 = (cx + w / 2) * img_w
                        y2 = (cy + h / 2) * img_h
                        shapes.append({
                            "label": lbl,
                            "points": [[x1, y1], [x2, y2]],
                            "shape_type": "rectangle"
                        })
            except Exception as e:
                warnings_list.append(f"读取YOLO TXT失败 {txt_path}: {e}")
                
        # 过滤无效或无标注图片
        valid_shapes = []
        for s in shapes:
            points = s.get("points", [])
            if len(points) < 2:
                continue
            
            raw_label = s.get("label")
            mapped_lbl = map_label(raw_label, parent_folder)
            
            if mapped_lbl not in CLASSES:
                warnings_list.append(f"警告: 标签 {raw_label} 无法映射到标准类别中 ({img_path})")
                continue
                
            s["mapped_label"] = mapped_lbl
            s["class_id"] = CLASSES.index(mapped_lbl)
            valid_shapes.append(s)
            
        if valid_shapes:
            annotated_records.append({
                "img_path": img_path,
                "img_name": img_name,
                "width": img_w,
                "height": img_h,
                "shapes": valid_shapes
            })

    print(f"总图片数: {len(image_paths)}, 有标注图片数: {len(annotated_records)}")
    
    # 按照规则划分：orange/fresh 和 leaves/Healthy 只能出现在 val/test，不能在 train。其他类别分 90% train，10% val/test。
    random.shuffle(annotated_records)
    
    train_records = []
    val_records = []
    test_records = []
    
    for r in annotated_records:
        img_path = r["img_path"]
        img_path_norm = img_path.replace('\\', '/').lower()
        
        is_fresh_fruit = ('orange/fresh/' in img_path_norm) or ('/orange/fresh' in img_path_norm)
        is_healthy_leaf = ('leaves/healthy/' in img_path_norm) or ('/leaves/healthy' in img_path_norm)
        
        if is_fresh_fruit or is_healthy_leaf:
            # 严格分入 val/test，不能有数据进入 train
            if random.random() < 0.9:
                val_records.append(r)
            else:
                test_records.append(r)
        else:
            # 其他类别：90% 进入 train，10% 进入 val/test
            rand_val = random.random()
            if rand_val < 0.9:
                train_records.append(r)
            elif rand_val < 0.95:
                val_records.append(r)
            else:
                test_records.append(r)
                
    splits = {
        'train': train_records,
        'val': val_records,
        'test': test_records
    }
    
    # 检测训练集中是否有 Healthy 叶片
    healthy_in_train = 0
    for r in train_records:
        for s in r["shapes"]:
            if s.get("mapped_label") == "Healthy":
                healthy_in_train += 1
                
    if healthy_in_train == 0:
        print("\n" + "="*80)
        print("【警告】当前 Healthy 叶片全部被划入验证集，训练集中缺少健康叶片样本，可能影响模型对健康叶片的学习。")
        print("="*80 + "\n")
    
    bbox_count = 0
    mask_count = 0
    each_class_bbox = Counter()
    has_segmentation = False
    
    # 开始拷贝并写 YOLO 标注
    for split_name, records in splits.items():
        for r in records:
            img_path = r["img_path"]
            img_name = r["img_name"]
            name_no_ext, _ = os.path.splitext(img_name)
            
            # 打开图片获取准确尺寸（防止JSON中没有宽高）
            if not r["width"] or not r["height"]:
                try:
                    from PIL import Image
                    with Image.open(img_path) as im:
                        r["width"], r["height"] = im.size
                except Exception:
                    r["width"], r["height"] = 640, 640  # 兜底
                    
            img_w = float(r["width"])
            img_h = float(r["height"])
            
            # 拷贝检测和分割下的图片
            shutil.copy2(img_path, os.path.join(OUTPUT_DET_DIR, 'images', split_name, img_name))
            shutil.copy2(img_path, os.path.join(OUTPUT_SEG_DIR, 'images', split_name, img_name))
            
            det_lines = []
            seg_lines = []
            
            for s in r["shapes"]:
                class_id = s["class_id"]
                points = s["points"]
                shape_type = s.get("shape_type", "rectangle")
                mapped_lbl = s["mapped_label"]
                
                # 无论什么 shape_type，都生成 bbox 放入检测数据集
                xs = [p[0] for p in points]
                ys = [p[1] for p in points]
                x1, y1 = min(xs), max(0.0, min(ys))
                x2, y2 = min(img_w, max(xs)), min(img_h, max(ys))
                
                # 限制边界
                x1 = max(0.0, min(x1, img_w))
                x2 = max(0.0, min(x2, img_w))
                y1 = max(0.0, min(y1, img_h))
                y2 = max(0.0, min(y2, img_h))
                
                box_w = abs(x2 - x1)
                box_h = abs(y2 - y1)
                
                if box_w <= 1 or box_h <= 1:
                    continue  # 忽略微小框
                    
                x_center = (x1 + x2) / 2.0 / img_w
                y_center = (y1 + y2) / 2.0 / img_h
                w_norm = box_w / img_w
                h_norm = box_h / img_h
                
                det_lines.append(f"{class_id} {x_center:.6f} {y_center:.6f} {w_norm:.6f} {h_norm:.6f}")
                bbox_count += 1
                each_class_bbox[mapped_lbl] += 1
                
                # 分割线: points 格式
                if shape_type == "polygon" or len(points) > 2:
                    has_segmentation = True
                    mask_count += 1
                    coords = []
                    for pt in points:
                        px = max(0.0, min(float(pt[0]) / img_w, 1.0))
                        py = max(0.0, min(float(pt[1]) / img_h, 1.0))
                        coords.append(f"{px:.6f} {py:.6f}")
                    seg_lines.append(f"{class_id} " + " ".join(coords))
                else:
                    # 矩形转化为四点多边形以防用于分割
                    mask_count += 1
                    px1 = max(0.0, min(x1 / img_w, 1.0))
                    py1 = max(0.0, min(y1 / img_h, 1.0))
                    px2 = max(0.0, min(x2 / img_w, 1.0))
                    py2 = max(0.0, min(y2 / img_h, 1.0))
                    # 顺时针: 左上，右上，右下，左下
                    poly_pts = [
                        f"{px1:.6f} {py1:.6f}",
                        f"{px2:.6f} {py1:.6f}",
                        f"{px2:.6f} {py2:.6f}",
                        f"{px1:.6f} {py2:.6f}"
                    ]
                    seg_lines.append(f"{class_id} " + " ".join(poly_pts))
            
            # 写入检测和分割的 label 文件
            det_lbl_path = os.path.join(OUTPUT_DET_DIR, 'labels', split_name, name_no_ext + ".txt")
            with open(det_lbl_path, 'w', encoding='utf-8') as f:
                if det_lines:
                    f.write("\n".join(det_lines) + "\n")
                    
            seg_lbl_path = os.path.join(OUTPUT_SEG_DIR, 'labels', split_name, name_no_ext + ".txt")
            with open(seg_lbl_path, 'w', encoding='utf-8') as f:
                if seg_lines:
                    f.write("\n".join(seg_lines) + "\n")

    # 写 data.yaml 配置文件
    for base_dir, task_name in [(OUTPUT_DET_DIR, 'detect'), (OUTPUT_SEG_DIR, 'segment')]:
        yaml_content = f"""path: {base_dir.replace(os.sep, '/')}
train: images/train
val: images/val
test: images/test

names:
"""
        for idx, c in enumerate(CLASSES):
            yaml_content += f"  {idx}: {c}\n"
            
        yaml_path = os.path.join(base_dir, 'data.yaml')
        with open(yaml_path, 'w', encoding='utf-8') as f:
            f.write(yaml_content)

    # 如果没有任何真实 polygon，删除生成的分割目录，并把 trainable_segmentation 标为 False
    # 注意：根据用户要求，如果实际都是 rectangle，我们可以在 summary 里面写 trainable_segmentation = False
    trainable_segmentation = has_segmentation
    if not has_segmentation:
        # 清理多余的分割目录以节约空间，或者保留以满足 data.yaml 存在
        if os.path.exists(OUTPUT_SEG_DIR):
            shutil.rmtree(OUTPUT_SEG_DIR)
            
    summary = {
        "class_names": CLASSES,
        "class_name_zh": [CLASSES_ZH[c] for c in CLASSES],
        "train_count": len(splits['train']),
        "val_count": len(splits['val']),
        "test_count": len(splits['test']),
        "bbox_count": bbox_count,
        "mask_count": mask_count if trainable_segmentation else 0,
        "each_class_bbox_count": dict(each_class_bbox),
        "annotation_source": "X-AnyLabeling JSON to YOLOv8",
        "trainable_detection": bbox_count > 0,
        "trainable_segmentation": trainable_segmentation,
        "warnings": warnings_list
    }
    
    os.makedirs(os.path.dirname(SUMMARY_PATH), exist_ok=True)
    with open(SUMMARY_PATH, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        
    print("=== Dataset Generation Complete ===")
    print(f"Total bboxes created: {bbox_count}")
    print(f"Trainable Detection: {bbox_count > 0}")
    print(f"Trainable Segmentation: {trainable_segmentation}")

if __name__ == "__main__":
    prepare_dataset()
