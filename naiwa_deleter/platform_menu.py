"""平台相关：右键菜单注册。
Windows：写 HKCU 注册表（Software\\Classes\\*\\shell\\SummonNaiwa）。
macOS：Finder 的「快速操作」需要写 ~/Library/Services/*.workflow，由 scripts/install_macos_quick_action.sh 完成，
       这里只负责给出提示和卸载入口。
"""
import os
import subprocess
import sys

from .resources import log

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"

MENU_KEY = r"Software\Classes\*\shell\SummonNaiwa"
MENU_NAME = "召唤奶蛙吃掉它"
WORKFLOW_DIR = os.path.expanduser(f"~/Library/Services/{MENU_NAME}.workflow")


def _command_line():
    """右键菜单里要执行的命令：打包成 exe 直接运行；源码运行用 pythonw 避免弹黑框。"""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" "%1"', f'"{sys.executable}",0'
    python = sys.executable
    pythonw = os.path.join(os.path.dirname(python), "pythonw.exe" if IS_WINDOWS else "python3")
    if os.path.exists(pythonw):
        python = pythonw
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
    from .resources import asset
    return f'"{python}" "{script}" --no-register "%1"', f'"{asset("icon.ico")}",0'


def register_context_menu():
    """返回 True 表示已写入；macOS 上返回 False 并打印安装指引。"""
    if IS_WINDOWS:
        import winreg
        command, icon = _command_line()
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, MENU_KEY)
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, MENU_NAME)
        winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, icon)
        winreg.CloseKey(key)
        cmd_key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, MENU_KEY + r"\command")
        winreg.SetValue(cmd_key, "", winreg.REG_SZ, command)
        winreg.CloseKey(cmd_key)
        return True
    if IS_MACOS:
        log("[menu] macOS 请运行 scripts/install_macos_quick_action.sh 安装 Finder 快速操作。")
    return False


def unregister_context_menu():
    if IS_WINDOWS:
        import winreg
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, MENU_KEY + r"\command")
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, MENU_KEY)
            return True
        except FileNotFoundError:
            return False
    if IS_MACOS:
        if os.path.exists(WORKFLOW_DIR):
            subprocess.run(["/bin/rm", "-rf", WORKFLOW_DIR], check=False)
        subprocess.run(["/System/Library/CoreServices/pbs", "-flush"], check=False)
        return True
    return False
