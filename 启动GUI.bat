@echo off
:: ═══════════════════════════════════════════════════════════════
:: [中文] OCR 工具 - 启动 GUI
:: [EN]   OCR Tool - Launch GUI
:: [日本] OCR ツール - GUI 起動
:: ═══════════════════════════════════════════════════════════════

setlocal enabledelayedexpansion

:: ── [中文] 设置控制台编码为 UTF-8 ──
:: [EN]   Set console encoding to UTF-8
:: 65001 = UTF-8; 如果失败则降级到 936 (GBK)
chcp 65001 >nul 2>&1
if errorlevel 1 (
    chcp 936 >nul 2>&1
)

title OCR Tool - GUI

echo ============================================================
echo   OCR Multi-Language Tool / OCR 多语言识别工具
echo   (CN/EN/JP/KR) - [GUI Mode]
echo ============================================================
echo.

:: ── [中文] 检查 Python ──
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found / Python 未检测到
    echo         Install Python 3.8 - 3.11
    echo         https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [OK] Python detected / 已检测到 Python
python --version

:: ── [中文] 检查基础依赖 ──
echo.
echo [1/2] Checking dependencies / 检查依赖...
python -c "import openpyxl, xlwt, requests" 2>nul
if errorlevel 1 (
    echo Installing basic dependencies / 安装基础依赖...
    set "PYTHONIOENCODING=utf-8"
    pip install openpyxl xlwt requests -i https://pypi.tuna.tsinghua.edu.cn/simple
)

:: ── [中文] 检查 EasyOCR (可选) ──
python -c "import easyocr" 2>nul
if errorlevel 1 (
    echo.
    echo [NOTE] EasyOCR not installed (offline mode needs it) / 未安装 EasyOCR (离线模式需要)
    set /p INSTALL="Install now? ~500MB download. [Y/n]: "
    if /i not "!INSTALL!"=="n" (
        set "PYTHONIOENCODING=utf-8"
        pip install easyocr -i https://pypi.tuna.tsinghua.edu.cn/simple
    )
)

:: ── [中文] 启动 GUI ──
echo.
echo [2/2] Launching GUI / 启动中...
set "PYTHONIOENCODING=utf-8"
python main.py

pause
endlocal
