"""找到被右键的文件图标在屏幕上的位置。

Windows：用 UI 自动化在资源管理器 / 桌面窗口里按文件名找图标，拿它的矩形中心。
macOS ：用 Finder 脚本拿选中项的位置。
找不到：退回到鼠标当前位置（刚点完菜单，鼠标就在文件旁边），再不行就屏幕中央。

所有函数都返回 Qt 的逻辑像素坐标（QPoint），和 Qt 的全局坐标一致。
"""
import os
import subprocess
import sys
import time

from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QCursor, QGuiApplication

from .resources import log

EXPLORER_CLASSES = {"CabinetWClass", "Progman", "WorkerW", "ExploreWClass"}


def locate(path):
    """返回 (QPoint, 方式说明)。"""
    if sys.platform == "win32":
        pt = _locate_windows(path)
        if pt is not None:
            return pt, "uia"
    elif sys.platform == "darwin":
        pt = _locate_macos(path)
        if pt is not None:
            return pt, "finder"
    return QCursor.pos(), "cursor"


def screen_center():
    screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
    g = screen.geometry()
    return QPoint(g.center())


# ---------- Windows ----------

def _physical_to_dip(x, y):
    """UIA 给的是物理像素。用鼠标当前位置在两套坐标系里的差来换算，兼容多屏和缩放。"""
    import ctypes

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
    dpr = screen.devicePixelRatio()
    qc = QCursor.pos()
    ox, oy = qc.x() - pt.x / dpr, qc.y() - pt.y / dpr
    return QPoint(round(x / dpr + ox), round(y / dpr + oy))


def _selected(c):
    try:
        return bool(c.GetSelectionItemPattern().IsSelected)
    except Exception:
        return False


def _locate_windows(path):
    try:
        import uiautomation as auto
    except Exception as e:
        log(f"[locate] uiautomation unavailable: {e}")
        return None

    name = os.path.basename(path.rstrip("\\/"))
    targets = {name.lower(), os.path.splitext(name)[0].lower()}
    try:
        root = auto.GetRootControl()
        wins = [w for w in root.GetChildren() if w.ClassName in EXPLORER_CLASSES]
        # 桌面优先：右键桌面图标是最常见的用法，而且桌面通常排在一堆资源管理器窗口后面
        desktop = [w for w in wins if w.ClassName in {"Progman", "WorkerW"}]
        folders = [w for w in wins if w.ClassName not in {"Progman", "WorkerW"}]
        fg = auto.GetForegroundControl()
        if fg is not None:
            folders.sort(key=lambda w: w.NativeWindowHandle != fg.NativeWindowHandle)
        wins = (desktop + folders[:2])[:4]
        list_type = auto.ControlType.ListItemControl

        for w in wins:
            deadline = time.monotonic() + 1.2
            c = auto.FindControl(
                w,
                lambda c, d: time.monotonic() < deadline
                and c.ControlType == list_type
                and c.Name.lower() in targets,
                maxDepth=20,
            )
            if c is not None:
                r = c.BoundingRectangle
                if r.right > r.left and r.bottom > r.top:
                    return _physical_to_dip((r.left + r.right) / 2, (r.top + r.bottom) / 2)

        # 按名字没找到（比如扩展名显示设置不同）：找那个窗口里被选中的项（右键会选中它）
        for w in wins[:3]:
            deadline = time.monotonic() + 1.2
            c = auto.FindControl(
                w,
                lambda c, d: time.monotonic() < deadline
                and c.ControlType == list_type
                and _selected(c),
                maxDepth=20,
            )
            if c is not None:
                r = c.BoundingRectangle
                if r.right > r.left and r.bottom > r.top:
                    return _physical_to_dip((r.left + r.right) / 2, (r.top + r.bottom) / 2)
    except Exception as e:
        log(f"[locate] failed: {e}")
    return None


# ---------- macOS ----------

_FINDER_SCRIPT = '''
on run argv
    set targetPath to item 1 of argv
    tell application "Finder"
        set sel to selection
        if (count of sel) is 0 then return ""
        set theItem to item 1 of sel
        try
            if (POSIX path of (theItem as alias)) is not targetPath then return ""
        end try
        set {px, py} to position of theItem
        return px & "," & py
    end tell
end run
'''

_ICON_HALF = 32  # Finder 图标一般是 32~64pt，position 是图标左上角，往中心偏一点


def _locate_macos(path):
    try:
        out = subprocess.run(
            ["osascript", "-e", _FINDER_SCRIPT, path],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        if not out:
            return None
        x, y = (int(float(v)) for v in out.split(","))
        # Finder 的 position 本身就是屏幕坐标（左上角原点），和 Qt 一致
        return QPoint(x + _ICON_HALF, y + _ICON_HALF)
    except Exception as e:
        log(f"[locate] finder failed: {e}")
        return None
