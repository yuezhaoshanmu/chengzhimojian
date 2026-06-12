# -*- coding: utf-8 -*-
"""检查 orange_date 数据集中的标注格式和类别"""
import os
import json
import glob
from collections import Counter
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = str(BACKEND_DIR / "dataset" / "orange_date")
REPORT_PATH = str(BACKEND_DIR / "datasets" / "orange_date_processed" / "annotation_inspection_report.json")

def inspect():
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    
    img_extensions = ["*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp"]
    image_paths = []
    for ext in img_extensions:
        image_paths.extend(glob.glob(os.path.join(DATASET_DIR, "**", ext), recursive=True))
    
    total_images = len(image_paths)
    annotated_images_count = 0
    unannotated_images_count = 0
    unannotated_list = []
    error_list = []
    
    label_format_counts = Counter()
    has_bbox = False
    has_polygon = False
    
    class_bbox_counts = Counter()
    class_image_counts = Counter()
    
    # 检查类别一致性
    class_names_consistent_with_dirs = True
    grenning_mapped_to_greening = False
    
    # 类别归一化映射用于一致性检查 (忽略大小写和下划线)
    def normalize(name):
        return name.lower().replace('_', '').replace(' ', '')
    
    # 扫描
    for img_path in image_paths:
        img_dir = os.path.dirname(img_path)
        img_name = os.path.basename(img_path)
        name_no_ext, _ = os.path.splitext(img_name)
        
        # 确定目录类别
        parent_dir = os.path.basename(img_dir)
        norm_parent = normalize(parent_dir)
        if norm_parent == 'grenning':
            norm_parent = 'greening'
            grenning_mapped_to_greening = True
            
        # 查找标注文件
        json_path = os.path.join(img_dir, name_no_ext + ".json")
        txt_path = os.path.join(img_dir, name_no_ext + ".txt")
        xml_path = os.path.join(img_dir, name_no_ext + ".xml")
        
        annotated = False
        shapes_found = []
        
        if os.path.exists(json_path):
            annotated = True
            label_format_counts["labelme_json"] += 1
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                shapes = data.get("shapes", [])
                shapes_found = shapes
            except Exception as e:
                error_list.append({"file": json_path, "error": str(e)})
        elif os.path.exists(txt_path):
            annotated = True
            label_format_counts["yolo_txt"] += 1
            try:
                with open(txt_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        shapes_found.append({"label": parts[0], "shape_type": "rectangle" if len(parts) == 5 else "polygon"})
            except Exception as e:
                error_list.append({"file": txt_path, "error": str(e)})
        elif os.path.exists(xml_path):
            annotated = True
            label_format_counts["voc_xml"] += 1
            shapes_found = [{"label": "unknown_xml", "shape_type": "rectangle"}]
        
        if annotated:
            annotated_images_count += 1
            img_classes = set()
            for s in shapes_found:
                lbl = s.get("label")
                if lbl:
                    norm_lbl = normalize(lbl)
                    if norm_lbl == 'grenning':
                        norm_lbl = 'greening'
                        grenning_mapped_to_greening = True
                    
                    # 检查一致性
                    # 排除 grenning 这种显式允许的映射
                    if norm_lbl != norm_parent:
                        class_names_consistent_with_dirs = False
                        
                    img_classes.add(lbl)
                    class_bbox_counts[lbl] += 1
                    
                    stype = s.get("shape_type", "rectangle")
                    if stype == "rectangle":
                        has_bbox = True
                    elif stype == "polygon" or stype == "linestring":
                        has_polygon = True
            
            for c in img_classes:
                class_image_counts[c] += 1
        else:
            unannotated_images_count += 1
            unannotated_list.append(img_path)
            
    # 判断是否可以训练
    trainable_detection = annotated_images_count > 0 and has_bbox
    trainable_segmentation = annotated_images_count > 0 and has_polygon
    
    # 获取标注格式类型
    if not label_format_counts:
        format_type = "unknown"
    elif len(label_format_counts) == 1:
        format_type = list(label_format_counts.keys())[0]
    else:
        format_type = "mixed"
        
    report = {
        "总图片数": total_images,
        "有标注图片数": annotated_images_count,
        "无标注图片数": unannotated_images_count,
        "标注格式类型": format_type,
        "是否包含 bbox": has_bbox,
        "是否包含 polygon / mask": has_polygon,
        "每个类别的标注框数量": dict(class_bbox_counts),
        "每个类别的图片数量": dict(class_image_counts),
        "无标注图片列表": unannotated_list,
        "错误标注文件列表": error_list,
        "类别名是否和目录名一致": class_names_consistent_with_dirs,
        "grenning 是否已映射为 greening": grenning_mapped_to_greening,
        "是否可以训练检测模型": trainable_detection,
        "是否可以训练分割模型": trainable_segmentation
    }
    
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
        
    print("=== Annotation Inspection Summary ===")
    print(f"Total Images: {total_images}")
    print(f"Annotated: {annotated_images_count}")
    print(f"Unannotated: {unannotated_images_count}")
    print(f"Format Type: {format_type}")
    print(f"Bbox counts: {dict(class_bbox_counts)}")
    print(f"Trainable Detection: {trainable_detection}")
    print(f"Trainable Segmentation: {trainable_segmentation}")

if __name__ == "__main__":
    inspect()
