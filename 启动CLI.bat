@echo off
:: ═══════════════════════════════════════════════════════════════
:: [中文] OCR 工具 - 启动 CLI
:: [EN]   OCR Tool - Launch CLI
:: [日本] OCR ツール - CLI 起動
:: ═══════════════════════════════════════════════════════════════

setlocal enabledelayedexpansion

chcp 65001 >nul 2>&1
if errorlevel 1 (
    chcp 936 >nul 2>&1
)

title OCR Tool - CLI

echo ============================================================
echo   OCR Multi-Language Tool / OCR 多语言识别工具
echo   [CLI Mode / 命令行模式]
echo ============================================================
echo.
echo Quick presets / 快捷预设:
echo   --mode offline --lang 中英 --fmt xlsx
echo   --mode offline --lang 全部-分轮 --fmt csv
echo   --mode offline --lang 日英 --fmt txt
echo   --mode online --online-lang JAP --fmt xlsx
echo.
echo Offline lang / 离线语言: 中英 英文 日英 韩英 繁中英 全部-分轮
echo Online lang  / 联网语言: CHN_ENG ENG JAP KOR
echo Formats      / 导出格式: xlsx xls csv txt json md
echo ============================================================
echo.
echo [DEFAULT] offline CN+EN -> xlsx / 默认: 离线中英 -> xlsx
echo.

set "PYTHONIOENCODING=utf-8"
python main.py --mode offline --lang 中英 --fmt xlsx

pause
endlocal
