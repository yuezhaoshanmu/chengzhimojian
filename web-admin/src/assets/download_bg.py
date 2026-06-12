import urllib.request
import os

# 图片保存路径
image_path = os.path.join(os.path.dirname(__file__), 'login-bg.jpg')

# 使用一个脐橙/橙子的免费图片URL
urls = [
    "https://images.unsplash.com/photo-1587300003388-59208cc962cb?w=1920&h=1080&fit=crop",
    "https://images.unsplash.com/photo-1547514701-42782101795e?w=1920&h=1080&fit=crop",
    "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=1920&h=1080&fit=crop"
]

success = False
for url in urls:
    try:
        print(f"正在下载: {url[:50]}...")
        urllib.request.urlretrieve(url, image_path)
        size = os.path.getsize(image_path)
        if size > 100000:  # 文件大于100KB才认为下载成功
            print(f"✅ 图片下载成功! 文件大小: {size/1024:.1f} KB")
            success = True
            break
        else:
            print(f"⚠️ 文件太小，重新尝试...")
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        continue

if not success:
    print("无法下载网络图片，请手动将您的图片保存为:")
    print(f"  {image_path}")
