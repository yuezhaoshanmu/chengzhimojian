# -*- coding: utf-8 -*-
"""准备 orange_date 数据集脚本。

功能：
1. 只读取当前 backend/dataset/orange_date
2. 自动扫描 orange 和 leaves 目录下的子类别文件夹。
3. 按照 80% / 10% / 10% 划分 train / val / test。
4. 支持 jpg、jpeg、png、bmp、webp。
5. 保持类别文件夹结构。
   - 原始 'grenning' 统一为 'greening'
   - 统一分类模型类别加前缀 'fruit_' / 'leaf_'
6. 输出 backend/datasets/orange_date_processed/orange_date_summary.json
"""

import json
import os
import random
import shutil
from pathlib import Path

# 定义路径
BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_SRC_DIR = BACKEND_DIR / "dataset" / "orange_date"
PROCESSED_DIR = BACKEND_DIR / "datasets" / "orange_date_processed"
SUMMARY_PATH = PROCESSED_DIR / "orange_date_summary.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

def get_images_in_dir(path: Path):
    if not path.exists():
        return []
    return [p for p in path.glob("*") if p.suffix.lower() in IMAGE_EXTS and p.is_file()]

def main():
    random.seed(42)
    
    print(f"开始扫描数据集源目录: {DATASET_SRC_DIR}")
    if not DATASET_SRC_DIR.exists():
        raise SystemExit(f"错误：源数据集路径不存在: {DATASET_SRC_DIR}")

    # 1. 扫描 fruit 类别
    fruit_src = DATASET_SRC_DIR / "orange"
    fruit_categories = {}
    if fruit_src.exists():
        for p in fruit_src.iterdir():
            if p.is_dir():
                orig_name = p.name
                # 'grenning' 映射为 'greening'
                target_name = "greening" if orig_name == "grenning" else orig_name
                images = get_images_in_dir(p)
                if images:
                    fruit_categories[target_name] = images
                    print(f"发现水果类别 '{orig_name}' (映射为 '{target_name}'): {len(images)} 张图片")

    # 2. 扫描 leaf 类别
    leaf_src = DATASET_SRC_DIR / "leaves"
    leaf_categories = {}
    if leaf_src.exists():
        for p in leaf_src.iterdir():
            if p.is_dir():
                target_name = p.name
                images = get_images_in_dir(p)
                if images:
                    leaf_categories[target_name] = images
                    print(f"发现叶片类别 '{target_name}': {len(images)} 张图片")

    # 3. 统计和警告判断
    all_class_counts = {}
    for c_name, imgs in fruit_categories.items():
        all_class_counts[f"fruit_{c_name}"] = len(imgs)
    for c_name, imgs in leaf_categories.items():
        all_class_counts[f"leaf_{c_name}"] = len(imgs)

    has_empty_class = False
    # 期望的水果分类类别 (5类)
    expected_fruit = {"blackspot", "greening", "canker", "unripe", "fresh"}
    for exp in expected_fruit:
        if exp not in fruit_categories:
            print(f"警告：未发现期望的水果分类类别 '{exp}'")
            has_empty_class = True
            
    # 期望的叶片分类类别 (12类)
    expected_leaf = {
        "Healthy", "HLB", "Greasy_spot", "Citrus_leafminer", "Texas_mite",
        "Red_scale", "Red_scale_sequelae", "Fe", "Mg", "Mn", "N", "Zn"
    }
    for exp in expected_leaf:
        if exp not in leaf_categories:
            print(f"警告：未发现期望的叶片分类类别 '{exp}'")
            has_empty_class = True

    # 判断极度不均衡 (最大类别数是最小类别数的 20 倍以上且最小类别数 > 0)
    has_extreme_imbalance = False
    if all_class_counts:
        max_cnt = max(all_class_counts.values())
        min_cnt = min(all_class_counts.values())
        if min_cnt > 0 and (max_cnt / min_cnt) > 20:
            has_extreme_imbalance = True

    warnings = []
    if has_empty_class:
        warnings.append("存在期望的类别在数据集中缺失（空类别）")
    if has_extreme_imbalance:
        warnings.append("存在极度类别不平衡（最大类别数量是最小类别的20倍以上）")

    # 清空或创建处理目录
    if PROCESSED_DIR.exists():
        print(f"清理已存在的处理目录: {PROCESSED_DIR}")
        shutil.rmtree(PROCESSED_DIR)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # 准备划分复制函数
    def split_and_copy(categories, dest_subfolder, prefix=""):
        split_stats = {"train": 0, "val": 0, "test": 0}
        for cls_name, images in categories.items():
            # 打乱并分割
            imgs_copy = list(images)
            random.shuffle(imgs_copy)
            
            n_total = len(imgs_copy)
            n_train = int(n_total * 0.8)
            n_val = int(n_total * 0.1)
            
            train_imgs = imgs_copy[:n_train]
            val_imgs = imgs_copy[n_train:n_train + n_val]
            test_imgs = imgs_copy[n_train + n_val:]
            
            splits = {
                "train": train_imgs,
                "val": val_imgs,
                "test": test_imgs
            }
            
            folder_name = f"{prefix}{cls_name}"
            for split_name, split_imgs in splits.items():
                split_dest = PROCESSED_DIR / dest_subfolder / split_name / folder_name
                split_dest.mkdir(parents=True, exist_ok=True)
                for img in split_imgs:
                    try:
                        from PIL import Image
                        with Image.open(img) as pil_img:
                            resized_img = pil_img.resize((224, 224), Image.Resampling.LANCZOS)
                            if resized_img.mode in ("RGBA", "P"):
                                resized_img = resized_img.convert("RGB")
                            # 统一保存为 jpeg 或保持原图格式
                            resized_img.save(split_dest / img.name, quality=95)
                    except Exception as e:
                        print(f"警告：缩放图片 {img} 失败，回退到普通拷贝: {e}")
                        shutil.copy2(img, split_dest / img.name)
                split_stats[split_name] += len(split_imgs)
                
        return split_stats

    # 4. 生成 fruit_cls
    print("划分并生成 fruit_cls 数据集...")
    fruit_stats = split_and_copy(fruit_categories, "fruit_cls")
    
    # 5. 生成 leaf_cls
    print("划分并生成 leaf_cls 数据集...")
    leaf_stats = split_and_copy(leaf_categories, "leaf_cls")
    
    # 6. 生成 unified_cls
    print("划分并生成 unified_cls 数据集...")
    # 合并两个字典
    unified_categories = {}
    for c_name, imgs in fruit_categories.items():
        unified_categories[f"fruit_{c_name}"] = imgs
    for c_name, imgs in leaf_categories.items():
        unified_categories[f"leaf_{c_name}"] = imgs
        
    unified_stats = split_and_copy(unified_categories, "unified_cls")

    # 7. 写入 summary json
    summary_data = {
        "original_path": str(DATASET_SRC_DIR.resolve()),
        "processed_path": str(PROCESSED_DIR.resolve()),
        "fruit_class_count": len(fruit_categories),
        "leaf_class_count": len(leaf_categories),
        "unified_class_count": len(unified_categories),
        "counts_per_class": all_class_counts,
        "split_stats": {
            "fruit_cls": fruit_stats,
            "leaf_cls": leaf_stats,
            "unified_cls": unified_stats
        },
        "trainable": len(all_class_counts) > 0,
        "has_empty_class": has_empty_class,
        "has_extreme_imbalance": has_extreme_imbalance,
        "warnings": warnings
    }

    with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)

    print(f"\n数据集准备完成！Summary 已保存至: {SUMMARY_PATH}")
    print(f"Fruit 类别数: {len(fruit_categories)}, Leaf 类别数: {len(leaf_categories)}, Unified 类别数: {len(unified_categories)}")
    print(f"Fruit 划分情况: {fruit_stats}")
    print(f"Leaf 划分情况: {leaf_stats}")
    print(f"Unified 划分情况: {unified_stats}")

if __name__ == "__main__":
    main()
