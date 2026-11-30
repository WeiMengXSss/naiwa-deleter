# 打包 Windows 单文件 exe：dist\NaiwaDeleter.exe
# 用法：powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
Set-Location (Join-Path $PSScriptRoot "..")
$ErrorActionPreference = "Continue"

python -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "依赖安装失败"; exit 1 }

$root = (Get-Location).Path
python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name NaiwaDeleter `
    --icon "$root\assets\icon.ico" `
    --add-data "$root\assets\naiwa;assets\naiwa" `
    --add-data "$root\assets\audio\naiwa_laugh.wav;assets\audio" `
    --add-data "$root\assets\icon.png;assets" `
    --hidden-import send2trash `
    --hidden-import uiautomation `
    --hidden-import comtypes `
    --distpath "$root\dist" --workpath "$root\build\work" --specpath "$root\build" `
    "$root\main.py"
if ($LASTEXITCODE -ne 0) { Write-Host "PyInstaller 打包失败"; exit 1 }

Write-Host ""
Write-Host "打包完成：dist\NaiwaDeleter.exe"
Write-Host "双击 exe 会常驻系统托盘（不会召唤奶蛙），并注册右键菜单「召唤奶蛙吃掉它」。"
Write-Host "退出常驻：右键托盘图标 → 退出奶蛙，或 NaiwaDeleter.exe --quit"
