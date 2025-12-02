import os
import sys
import hashlib
import winreg
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# ----------------------------------------------------
# 配置区域 (必须与 generate_key.py 保持一致)
# ----------------------------------------------------
LICENSE_FILE = "license.dat"
# 必须与 generate_key.py 中的 SECRET_SALT 完全一致
SECRET_SALT = "AIGC-V40-my-super-secret-salt-800135"
# ----------------------------------------------------

def get_machine_id():
    """ 获取机器码：只使用 Windows 注册表 MachineGuid (最稳定) """
    try:
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Cryptography",
            0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        )
        value, _ = winreg.QueryValueEx(key, "MachineGuid")
        winreg.CloseKey(key)
        if value:
            return f"REG-{value.upper()}"
    except Exception:
        pass
    return "ERROR-GET-ID-FAILED"

def validate_key(machine_id, license_key):
    """ 验证逻辑：与 generate_key.py 算法完全对应 """
    try:
        # 1. 拼接
        salted_id = f"{machine_id.strip()}-{SECRET_SALT.strip()}"
        # 2. 哈希
        hasher = hashlib.sha256()
        hasher.update(salted_id.encode('utf-8'))
        # 3. 比对前32位
        expected_key = hasher.hexdigest()[:32]
        return license_key.strip() == expected_key
    except Exception:
        return False

def show_auth_window(machine_id):
    """ 弹出激活窗口 (阻塞式) """
    # 创建临时 root 用于弹窗
    root = tk.Tk()
    root.withdraw() # 隐藏主白框

    # 自定义弹窗逻辑
    auth_win = tk.Toplevel(root)
    auth_win.title("软件激活验证")
    auth_win.geometry("450x320")
    
    # 居中
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width - 450) // 2
    y = (screen_height - 320) // 2
    auth_win.geometry(f"+{x}+{y}")
    
    auth_win.attributes('-topmost', True) # 置顶
    auth_win.grab_set() # 模态
    auth_win.resizable(False, False)

    # UI 内容
    frame = ttk.Frame(auth_win, padding=20)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="【 软件未授权 】", font=("微软雅黑", 12, "bold"), foreground="red").pack(pady=5)
    ttk.Label(frame, text="软件授权请联系：--lubao", font=("微软雅黑", 10)).pack(pady=5)
    ttk.Label(frame, text="请复制下方机器码发送给管理员获取激活码", font=("微软雅黑", 10)).pack(pady=5)

    # 机器码输入框
    entry_id = ttk.Entry(frame, justify="center", font=("Arial", 11))
    entry_id.insert(0, machine_id)
    entry_id.config(state="readonly")
    entry_id.pack(fill="x", pady=5)

    def copy_id():
        root.clipboard_clear()
        root.clipboard_append(machine_id)
        messagebox.showinfo("提示", "机器码已复制！", parent=auth_win)

    ttk.Button(frame, text="复制机器码", command=copy_id).pack(fill="x", pady=5)
    
    ttk.Separator(frame, orient="horizontal").pack(fill="x", pady=15)

    # 结果容器
    user_result = {"success": False}

    def verify_input():
        # 弹出输入框
        key = simpledialog.askstring("输入激活码", "请输入管理员提供的激活码:", parent=auth_win)
        if not key:
            return
            
        if validate_key(machine_id, key):
            try:
                with open(LICENSE_FILE, 'w', encoding='utf-8') as f:
                    f.write(key.strip())
                messagebox.showinfo("成功", "激活成功！欢迎使用。", parent=auth_win)
                user_result["success"] = True
                auth_win.destroy()
                root.destroy() # 销毁临时环境
            except Exception as e:
                messagebox.showerror("错误", f"无法写入授权文件: {e}")
        else:
            messagebox.showerror("失败", "激活码错误，请检查。", parent=auth_win)

    ttk.Button(frame, text="输入激活码并验证", command=verify_input).pack(fill="x", pady=10)

    # 监听窗口关闭事件
    def on_close():
        auth_win.destroy()
        root.destroy()
        sys.exit() # 用户直接关掉窗口，强制退出程序

    auth_win.protocol("WM_DELETE_WINDOW", on_close)
    root.wait_window(auth_win) # 等待窗口关闭
    
    return user_result["success"]

def run_guard():
    """ 主入口：检查流程 """
    machine_id = get_machine_id()
    
    # 1. 检查本地是否有 valid license
    if os.path.exists(LICENSE_FILE):
        try:
            with open(LICENSE_FILE, 'r', encoding='utf-8') as f:
                key = f.read().strip()
            if validate_key(machine_id, key):
                return # 验证通过，静默返回，让主程序继续
        except:
            pass
            
    # 2. 如果验证不通过，显示弹窗
    if not show_auth_window(machine_id):
        sys.exit() # 验证失败，直接终止程序运行

# ----------------------------------------------------
# 自动执行：只要 import 这个文件，就会执行检查
# ----------------------------------------------------
run_guard()