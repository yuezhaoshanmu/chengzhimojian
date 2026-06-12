import os
import base64

# 简单的脐橙色块图片（1x1像素的绿色）
simple_green = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)

image_path = os.path.join(os.path.dirname(__file__), 'login-bg.jpg')

# 检查现有文件
if os.path.exists(image_path):
    size = os.path.getsize(image_path)
    print(f"当前文件大小: {size} bytes")
    if size < 1000:  # 文件太小，可能是无效的base64文件
        print("文件无效，重新创建...")
        with open(image_path, 'wb') as f:
            f.write(simple_green)
        print("已创建简单的绿色占位图片")
    else:
        print("文件看起来正常")
else:
    print("文件不存在")
