# auth.py
import os
import sys
import hashlib
import winreg
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# ---------------------------------------------------------
# 配置区域
# ---------------------------------------------------------
SECRET_SALT = "AIGC-V40-my-super-secret-salt-800135" # 盐值保持不变
LICENSE_FILE = "license.dat"
APP_ID = "02" 

# --- 【修改为】批量管理员配置区域 ---
# 提示：请将所有需要白名单的机器码加入此集合。
# 你的万能钥匙仍然是 'MASTER-ADMIN'
ADMIN_MACHINE_IDS = {
    "REG-42387AF8-A44D-45C2-AE51-CA3E574F7A1C", # 你的机器码
    # "REG-AAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE",   # 示例：其他管理员机器码
}
ADMIN_LICENSE_KEY = "MASTER-ADMIN"
# ---------------------------------------------------------

def get_machine_id():
    """获取机器码"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Cryptography",
            0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        )
        value, _ = winreg.QueryValueEx(key, "MachineGuid")
        winreg.CloseKey(key)
        if value: return f"REG-{value.upper()}"
    except: pass
    return "ERROR:UNKNOWN"

def validate_key(machine_id, license_key):
    """验证算法 (隐式包含 APP_ID)"""
    machine_id = machine_id.strip() # 清理输入
    license_key = license_key.strip() # 清理输入
    
    # --- 管理员万能钥匙逻辑 ---
    if machine_id in ADMIN_MACHINE_IDS and license_key == ADMIN_LICENSE_KEY:
        return True 
    
    try:
        # 普通用户逻辑
        raw_str = f"{machine_id}-{APP_ID}-{SECRET_SALT.strip()}"
        expected_key = hashlib.sha256(raw_str.encode('utf-8')).hexdigest()[:32]
        return license_key == expected_key
    except: return False

def check_license():
    """
    主验证函数
    返回: True(验证通过) / False(验证失败)
    """
    # 1. 创建隐藏根窗口
    root = tk.Tk()
    root.withdraw()
    machine_id = get_machine_id()

    # ============================================================
    # 【核心修复】管理员特权通道：如果是白名单机器，直接放行
    # ============================================================
    if machine_id in ADMIN_MACHINE_IDS:
        # (可选) 自动生成一个 license 文件，防止逻辑改动后失效
        # try:
        #     with open(LICENSE_FILE, 'w', encoding='utf-8') as f:
        #         f.write(ADMIN_LICENSE_KEY)
        # except: pass
        
        root.destroy()
        return True # 直接通过，不弹窗！
    # ============================================================

    # 2. 尝试静默验证 (如果有本地文件且正确，直接通过)
    if os.path.exists(LICENSE_FILE):
        try:
            with open(LICENSE_FILE, 'r', encoding='utf-8') as f:
                # 检查本地文件中的 key 是否通过验证
                if validate_key(machine_id, f.read().strip()):
                    root.destroy()
                    return True
        except: pass

    # 3. 验证失败，弹出美化后的激活窗口
    auth_win = tk.Toplevel(root)
    auth_win.title("软件授权向导") 
    
    # 设置窗口大小和位置 (居中)
    w, h = 480, 380
    ws = auth_win.winfo_screenwidth()
    hs = auth_win.winfo_screenheight()
    x = (ws/2) - (w/2)
    y = (hs/2) - (h/2)
    auth_win.geometry('%dx%d+%d+%d' % (w, h, x, y))
    auth_win.resizable(False, False)
    auth_win.attributes('-topmost', True) # 强制置顶，防止被遮挡

    # 界面布局
    frame = ttk.Frame(auth_win, padding=25)
    frame.pack(fill="both", expand=True)

    # --- 顶部说明区 ---
    header_font = ("微软雅黑", 12, "bold")
    text_font = ("微软雅黑", 10)
    
    ttk.Label(frame, text="欢迎使用本软件", font=header_font).pack(anchor="w")
    ttk.Label(frame, text="当前设备尚未授权，请按照以下步骤激活：", font=text_font).pack(anchor="w", pady=(5, 15))

    # --- 步骤 1: 获取机器码 ---
    info_frame = ttk.LabelFrame(frame, text=" 第一步: 获取机器码 ", padding=10)
    info_frame.pack(fill="x", pady=5)

    contact_text = (
        "1. 点击下方按钮复制机器码。\n"
        "2. 将机器码发送给管理员获取激活码。\n\n"
        "👨‍💻 管理员微信: --lubao" 
    )
    ttk.Label(info_frame, text=contact_text, font=text_font, justify="left").pack(anchor="w")

    # 机器码显示框
    id_entry = ttk.Entry(info_frame, justify="center", font=("Arial", 10, "bold"))
    id_entry.insert(0, machine_id)
    id_entry.config(state="readonly")
    id_entry.pack(fill="x", pady=(10, 5))

    def copy_id():
        root.clipboard_clear()
        root.clipboard_append(machine_id)
        messagebox.showinfo("提示", "机器码已复制到剪贴板！\n请去微信粘贴发送给管理员。", parent=auth_win)
    
    ttk.Button(info_frame, text="📋 点击复制机器码", command=copy_id).pack(fill="x")

    # --- 视觉分隔 ---
    ttk.Separator(frame, orient="horizontal").pack(fill="x", pady=15)

    # --- 步骤 2: 输入激活码 ---
    result = {"success": False}

    def verify_action():
        # 弹窗输入
        key = simpledialog.askstring("第二步", "请输入管理员发给您的【授权激活码】:", parent=auth_win)
        
        if not key: return # 用户取消

        if validate_key(machine_id, key):
            try:
                # 激活成功，写入文件
                with open(LICENSE_FILE, 'w', encoding='utf-8') as f:
                    f.write(key.strip())
                messagebox.showinfo("激活成功", "授权验证通过，欢迎使用！", parent=auth_win)
                result["success"] = True
                auth_win.destroy()
            except Exception as e:
                messagebox.showerror("系统错误", f"无法写入授权文件: {e}", parent=auth_win)
        else:
            messagebox.showerror("激活失败", "激活码无效。\n请检查是否复制正确，或联系管理员。", parent=auth_win)

    btn_verify = ttk.Button(frame, text="🔑 我已获取激活码，点击输入 >>", command=verify_action)
    btn_verify.pack(fill="x", ipady=5) 

    # 窗口关闭处理
    def on_close():
        auth_win.destroy()
    auth_win.protocol("WM_DELETE_WINDOW", on_close)

    root.wait_window(auth_win)
    root.destroy()
    
    return result["success"]