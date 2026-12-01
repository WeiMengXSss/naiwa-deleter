# 打包 Windows 单文件 exe：dist\NaiwaDeleter.exe
# 用法：powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
Set-Location (Join-Path $PSScriptRoot "..")
$ErrorActionPreference = "Continue"

python -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "依赖安装失败"; exit 1 }

# PyInstaller 会按 PATH 搜索 DLL。不要把 Anaconda/其他 Python 发行版的
# 旧 ICU（icudt58）、UCRT 混进来，否则 Qt6Core 会加载到错误的 icuuc.dll。
$pythonExe = (Get-Command python).Source
$pythonDir = Split-Path $pythonExe
$env:PATH = "$pythonDir;C:\Windows\System32;C:\Windows;C:\Windows\System32\Wbem;C:\Windows\System32\WindowsPowerShell\v1.0"

$root = (Get-Location).Path
python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name NaiwaDeleter `
    --icon "$root\assets\icon.ico" `
    --add-data "$root\assets\naiwa_win64;assets\naiwa_win64" `
    --add-data "$root\assets\audio;assets\audio" `
    --add-data "$root\assets\icon.png;assets" `
    --hidden-import send2trash `
    --hidden-import uiautomation `
    --hidden-import comtypes `
    --hidden-import PyQt6.QtMultimedia `
    --hidden-import PyQt6.QtNetwork `
    --distpath "$root\dist" --workpath "$root\build\work" --specpath "$root\build" `
    "$root\main.py"
if ($LASTEXITCODE -ne 0) { Write-Host "PyInstaller 打包失败"; exit 1 }

Write-Host ""
Write-Host "打包完成：dist\NaiwaDeleter.exe"
Write-Host "双击 exe 会常驻系统托盘（不会召唤奶蛙），并注册右键菜单「召唤奶蛙吃掉它」。"
Write-Host "退出常驻：右键托盘图标 → 退出奶蛙，或 NaiwaDeleter.exe --quit"
