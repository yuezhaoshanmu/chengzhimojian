# -*- coding: utf-8 -*-
"""直方图均衡化（CLAHE）暗光与低对比度对抗增强工具"""
import os
from pathlib import Path

def enhance_image_if_dark(image_path, output_path=None):
    """
    检测图像对比度和亮度，如果偏暗或对比度过低，自动应用 CLAHE 限制对比度自适应直方图均衡化。
    """
    try:
        import cv2
        import numpy as np
        
        # 支持 Path 和字符串
        img_path_str = str(image_path)
        if not os.path.exists(img_path_str):
            return False
            
        # 针对 Windows 系统中文路径，使用 numpy 读取并解码
        img_array = np.fromfile(img_path_str, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None:
            return False
            
        # 转换到 LAB 色彩空间（L表示亮度，A/B表示色彩）
        lab = cv2.split(cv2.cvtColor(img, cv2.COLOR_BGR2LAB))
        l_channel = lab[0]
        a_channel = lab[1]
        b_channel = lab[2]
        
        # 计算亮度均值和标准差（代表对比度）
        mean_l = float(np.mean(l_channel))
        std_l = float(np.std(l_channel))
        
        # 如果亮度均值 < 75（偏暗）或标准差 < 38（低对比度）
        if mean_l < 75.0 or std_l < 38.0:
            # clipLimit 限制对比度，tileGridSize 划分子块以进行局部自适应均衡
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            cl = clahe.apply(l_channel)
            
            # 合并通道转回 BGR
            enhanced_lab = cv2.merge((cl, a_channel, b_channel))
            enhanced_bgr = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
            
            target_path = str(output_path) if output_path else img_path_str
            # 针对 Windows 系统中文路径，进行编码并写入文件
            _, img_encoded = cv2.imencode(os.path.splitext(target_path)[1], enhanced_bgr)
            img_encoded.tofile(target_path)
            # print(f"已应用 CLAHE 图像增强：{img_path_str} (均值: {mean_l:.1f}, 标准差: {std_l:.1f})")
            return True
    except Exception as e:
        print(f"暗光增强失败 {image_path}: {e}")
    return False

def enhance_realtime_gamma(image_path, gamma=0.70):
    """
    对实时帧图像进行高速伽马校正亮度补偿（gamma = 0.6 ~ 0.8 提亮暗部），直接覆写原图以供 YOLO 推理和前端展示。
    """
    try:
        import cv2
        import numpy as np
        
        img_path_str = str(image_path)
        if not os.path.exists(img_path_str):
            return False
            
        img_array = np.fromfile(img_path_str, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None:
            return False
            
        # 伽马校正查找表 (LUT) 提速，耗时 < 1ms
        invGamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** invGamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        enhanced = cv2.LUT(img, table)
        
        _, img_encoded = cv2.imencode(os.path.splitext(img_path_str)[1], enhanced)
        img_encoded.tofile(img_path_str)
        return True
    except Exception as e:
        print(f"实时帧 Gamma 亮度补偿失败: {e}")
    return False
