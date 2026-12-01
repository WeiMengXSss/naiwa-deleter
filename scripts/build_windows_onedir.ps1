# 打包 Windows 免安装目录版：dist\windows\NaiwaDeleter\NaiwaDeleter.exe
# 相比 onefile，目录版不会在每次右键时先解压 100MB，启动和转发都快很多。
Set-Location (Join-Path $PSScriptRoot "..")
$ErrorActionPreference = "Continue"

python -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "依赖安装失败"; exit 1 }

$pythonExe = (Get-Command python).Source
$pythonDir = Split-Path $pythonExe
$env:PATH = "$pythonDir;C:\Windows\System32;C:\Windows;C:\Windows\System32\Wbem;C:\Windows\System32\WindowsPowerShell\v1.0"

$root = (Get-Location).Path
python -m PyInstaller --noconfirm --clean --onedir --windowed `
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
    --distpath "$root\dist\windows" --workpath "$root\build\work_onedir" --specpath "$root\build" `
    "$root\main.py"
if ($LASTEXITCODE -ne 0) { Write-Host "PyInstaller 打包失败"; exit 1 }

Write-Host ""
Write-Host "打包完成：dist\windows\NaiwaDeleter\NaiwaDeleter.exe"
