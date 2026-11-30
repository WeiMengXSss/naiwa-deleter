import os
import sys


def resource_path(*parts):
    """源码运行时指向项目根目录；PyInstaller 打包后指向解压目录（sys._MEIPASS）。"""
    base = getattr(sys, "_MEIPASS", None)
    if base is None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def asset(*parts):
    return resource_path("assets", *parts)


def log(*args):
    """打包成无控制台的 exe 时 sys.stdout 为 None，print 会直接抛异常，所以统一走这里。"""
    stream = sys.stderr or sys.stdout
    if stream is not None:
        print(*args, file=stream)
