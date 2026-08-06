@echo off
:: ═══════════════════════════════════════════════════════════════
:: [中文] OCR 工具 - 打包脚本
:: [EN]   OCR Tool - Build Script
:: [日本] OCR ツール - ビルドスクリプト
:: ═══════════════════════════════════════════════════════════════

setlocal enabledelayedexpansion

chcp 65001 >nul 2>&1
if errorlevel 1 (
    chcp 936 >nul 2>&1
)

title OCR Tool - Build

echo ============================================================
echo   OCR Tool - Build standalone EXE
echo   OCR 工具 - 打包为独立 EXE
echo ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found / Python 未检测到
    pause
    exit /b 1
)
echo [OK] Python detected / 已检测到 Python
python --version

echo.
echo [1/3] Installing build dependencies / 安装打包依赖...
set "PYTHONIOENCODING=utf-8"
pip install pyinstaller openpyxl xlwt requests -i https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo [2/3] Checking EasyOCR (for full version) / 检查 EasyOCR...
set /p INSTALL_EASY="Install easyocr for full build? ~500MB [y/N]: "
if /i "!INSTALL_EASY!"=="y" (
    pip install easyocr -i https://pypi.tuna.tsinghua.edu.cn/simple
)

echo.
echo [3/3] Running build script / 运行打包脚本...
set "PYTHONIOENCODING=utf-8"
python build_exe.py

if errorlevel 1 (
    echo.
    echo [FAIL] Build failed / 打包失败
    echo        Check messages above / 请查看上方错误信息
) else (
    echo.
    echo [DONE] Check release\ directory / 查看 release\ 目录
)

pause
endlocal
