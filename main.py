# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 OCR 多语言识别工具 - 程序入口
 OCR Multi-Language Recognition Tool - Entry Point
 OCR 多言語認識ツール - エントリポイント
═══════════════════════════════════════════════════════════════════════

[中文] 这是整个程序的主入口文件
       - 不带参数运行：启动 GUI 图形界面
       - 带参数运行：  以 CLI 模式运行（见 ui/cli.py）

[EN]   This is the main entry point of the application
       - No arguments: launch the GUI
       - With arguments: run in CLI mode (see ui/cli.py)

[日本] アプリケーションのメインエントリポイント
       - 引数なし：GUI を起動
       - 引数あり：CLI モードで実行 (ui/cli.py を参照)

[中文] 项目结构 / [EN] Project layout / [日本] プロジェクト構成:

    ocr_tool/
    ├── main.py                  ← [中文] 入口 / [EN] Entry / [日本] エントリ
    ├── core/                    ← [中文] 核心业务 / [EN] Core logic / [日本] コアロジック
    │   ├── config.py            ← [中文] 配置管理
    │   ├── paths.py             ← [中文] 路径管理
    │   ├── ocr_offline.py       ← [中文] 离线引擎 (EasyOCR)
    │   ├── ocr_online.py        ← [中文] 联网引擎 (百度云)
    │   ├── exporter.py          ← [中文] 导出功能
    │   └── processor.py         ← [中文] 主流程编排
    ├── ui/                      ← [中文] 界面 / [EN] UI / [日本] UI
    │   ├── gui.py               ← [中文] 图形界面
    │   └── cli.py               ← [中文] 命令行界面
    ├── image_data/              ← [中文] 放待识别图片
    ├── output_file/             ← [中文] 导出结果
    └── models/                  ← [中文] 离线模型（自动下载）
═══════════════════════════════════════════════════════════════════════
"""
import sys
import traceback
from datetime import datetime
from pathlib import Path


def _setup_exception_hook():
    """
    [中文] 全局异常捕获：windowed 模式下 GUI 崩溃时写入日志文件
          中文 Windows 的 --windowed exe 无控制台窗口，崩溃时用户看不到任何信息
          此钩子确保错误信息写入 ocr_error.log

    [EN]   Global exception hook: log crashes to file in windowed mode
          Chinese Windows --windowed exe has no console; users see nothing on crash
          This hook ensures error details are written to ocr_error.log

    [日本] グローバル例外フック：windowed モードでクラッシュ時にログファイルに出力
          中国語 Windows の --windowed exe はコンソールなし、クラッシュ時に何も表示されない
          このフックでエラー詳細を ocr_error.log に書き込む
    """
    def _handler(exc_type, exc_value, exc_tb):
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))

        # [中文] 写入项目根目录 / [EN] Write to project root / [日本] プロジェクトルートに書き込み
        try:
            log_path = Path(__file__).parent / 'ocr_error.log'
            with open(log_path, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*60}\n")
                f.write(f"[{timestamp}] Crash report / 崩溃报告 / クラッシュレポート\n")
                f.write(f"{'='*60}\n")
                f.write(error_msg)
        except Exception:
            pass  # [中文] 写日志本身失败则放弃 / [EN] Give up if logging itself fails

        # [中文] 仍然调用默认处理器 / [EN] Still call default handler
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _handler


_setup_exception_hook()


def setup_path():
    """
    [中文] 把项目根目录加入 sys.path，确保 core/ 和 ui/ 能被正确导入
    [EN]   Add project root to sys.path so core/ and ui/ can be imported
    [日本] プロジェクトルートを sys.path に追加し、core/ と ui/ をインポート可能にする

    [中文] 这样做的好处是：无论从哪里启动，模块导入都能正常工作
    [EN]   This ensures module imports work regardless of launch directory
    [日本] どこから起動してもモジュールインポートが機能するようにする
    """
    project_root = Path(__file__).parent.resolve()
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))


def ensure_directories():
    """
    [中文] 确保必要的目录存在
    [EN]   Make sure required directories exist
    [日本] 必要なディレクトリが存在することを確認
    """
    from core.paths import ensure_dirs
    ensure_dirs()


def main():
    """
    [中文] 程序主入口
    [EN]   Main entry point
    [日本] メインエントリポイント

    [中文] 决策逻辑 / [EN] Decision logic / [日本] 判定ロジック:
           - sys.argv 只有脚本名（len==1） → 启动 GUI
           - sys.argv 带了参数 (len>1)     → 走 CLI
    """
    # [中文] 1. 设置 Python 搜索路径
    # [EN]   1. Setup Python search path
    # [日本] 1. Python 検索パスを設定
    setup_path()

    # [中文] 2. 确保目录存在
    # [EN]   2. Ensure dirs exist
    # [日本] 2. ディレクトリ存在を確認
    ensure_directories()

    # [中文] 3. 根据命令行参数决定入口
    # [EN]   3. Decide entry based on args
    # [日本] 3. 引数に基づいてエントリを決定
    if len(sys.argv) > 1:
        # ─── [中文] 带参数 → CLI 模式 / [EN] With args → CLI / [日本] 引数あり → CLI ───
        from ui.cli import run_cli
        sys.exit(run_cli())
    else:
        # ─── [中文] 无参数 → GUI 模式 / [EN] No args → GUI / [日本] 引数なし → GUI ───
        from ui.gui import run_gui
        run_gui()


# ─────────────────────────────────────────────────────────────────────
# [中文] Python 标准启动入口
# [EN]   Standard Python entry
# [日本] Python 標準のエントリポイント
# ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    main()
