"""Web管理后台截图脚本 - 使用pyautogui截取浏览器页面"""
import subprocess
import time
import os
import pyautogui
import pyperclip

SAVE_DIR = r"C:\Users\y1770\Desktop\图片"
os.makedirs(SAVE_DIR, exist_ok=True)

BASE_URL = "http://localhost:5173"

# Web管理后台页面列表
pages = [
    ("web-login", "/login", "Web管理后台-登录页"),
    ("web-dashboard", "/dashboard", "Web管理后台-数据总览"),
    ("web-users", "/users", "Web管理后台-用户管理"),
    ("web-pest", "/pest", "Web管理后台-病虫害监管"),
    ("web-monitor-live", "/monitor-live", "Web管理后台-实时画面监控"),
    ("web-detect-image", "/detect-image", "Web管理后台-图片AI检测"),
    ("web-detect-video", "/detect-video", "Web管理后台-视频AI检测"),
    ("web-monitor-realtime", "/monitor-realtime", "Web管理后台-在线实时监测"),
    ("web-quality", "/quality", "Web管理后台-品质监管"),
    ("web-review", "/review", "Web管理后台-内容审核"),
    ("web-orders", "/orders", "Web管理后台-订单监管"),
    ("web-prediction", "/prediction", "Web管理后台-智能预测"),
    ("web-config", "/config", "Web管理后台-系统配置"),
]

def open_browser_with_url(url):
    """用默认浏览器打开URL"""
    subprocess.Popen(['cmd', '/c', 'start', url], shell=False)
    time.sleep(2)

def take_screenshot(filename):
    """截取全屏截图"""
    screenshot = pyautogui.screenshot()
    filepath = os.path.join(SAVE_DIR, f"{filename}.png")
    screenshot.save(filepath)
    print(f"已保存: {filepath}")

def main():
    print("开始截取Web管理后台页面...")
    print(f"保存目录: {SAVE_DIR}")
    
    # 先打开登录页
    print("\n1. 打开登录页...")
    open_browser_with_url(f"{BASE_URL}/login")
    time.sleep(3)
    take_screenshot("web-login")
    
    # 登录 - 在登录页输入账号密码
    print("\n2. 登录管理员账号...")
    # 点击用户名输入框区域（大致位置）
    pyautogui.click(960, 500)  # 屏幕中间偏上
    time.sleep(0.5)
    pyperclip.copy("admin")
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.5)
    
    # Tab到密码框
    pyautogui.press('tab')
    time.sleep(0.5)
    pyperclip.copy("admin123")
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.5)
    
    # 按Enter登录
    pyautogui.press('enter')
    time.sleep(3)
    
    # 截取dashboard
    take_screenshot("web-dashboard")
    
    # 逐个访问其他页面
    for filename, path, title in pages[2:]:  # 跳过login和dashboard
        print(f"\n访问: {title} ({path})")
        # 用浏览器地址栏导航
        pyautogui.hotkey('ctrl', 'l')  # 选中地址栏
        time.sleep(0.5)
        pyperclip.copy(f"{BASE_URL}{path}")
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.3)
        pyautogui.press('enter')
        time.sleep(2.5)
        take_screenshot(filename)
    
    print("\n所有Web管理后台页面截图完成！")
    print(f"保存位置: {SAVE_DIR}")

if __name__ == "__main__":
    main()
