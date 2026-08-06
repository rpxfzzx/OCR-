# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 CLI 命令行模块 / CLI Module / CLI モジュール
═══════════════════════════════════════════════════════════════════════

[中文] 命令行界面，适合脚本、批处理、定时任务等无人值守场景

[EN]   Command-line interface for scripting, batch jobs, and unattended runs

[日本] コマンドラインインターフェース、スクリプト・バッチ・定期実行向け

[中文] 使用示例 / [EN] Examples / [日本] 使用例:
    python main.py --mode offline --lang 中英 --fmt xlsx
    python main.py --mode offline --lang 全部-分轮 --fmt csv
    python main.py --mode online --online-lang JAP --accurate --fmt xlsx
═══════════════════════════════════════════════════════════════════════
"""
import argparse

from core.processor import OCRProcessor
from core.config import LANG_PRESETS, BAIDU_LANGS, EXPORT_FORMATS
from core.paths import IMAGE_DIR, OUTPUT_DIR


def build_parser():
    """
    [中文] 构建命令行参数解析器
    [EN]   Build the argparse parser
    [日本] argparse パーサーを構築

    Returns:
        argparse.ArgumentParser
    """
    parser = argparse.ArgumentParser(
        description=(
            '[中文] OCR 批量识别工具 - 命令行版\n'
            '[EN]   OCR batch recognition tool - CLI version\n'
            '[日本] OCR 一括認識ツール - CLI 版'
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    # [中文] 识别模式 / [EN] Mode / [日本] モード
    parser.add_argument(
        '--mode',
        choices=['offline', 'online'],
        help='[中文] 识别模式 / [EN] Recognition mode / [日本] 認識モード',
    )

    # [中文] 离线语言预设 / [EN] Offline language preset / [日本] オフライン言語プリセット
    parser.add_argument(
        '--lang',
        choices=list(LANG_PRESETS.keys()),
        help=(
            '[中文] 离线语言预设 / [EN] Offline preset / [日本] オフライン言語\n'
            '  中英 / 英文 / 日英 / 韩英 / 繁中英 / 全部-分轮'
        ),
    )

    # [中文] 联网语言 / [EN] Online language / [日本] オンライン言語
    parser.add_argument(
        '--online-lang',
        choices=BAIDU_LANGS,
        help='[中文] 联网语言 / [EN] Online lang / [日本] オンライン言語',
    )

    # [中文] 导出格式 / [EN] Export format / [日本] エクスポート形式
    parser.add_argument(
        '--fmt',
        choices=EXPORT_FORMATS,
        help='[中文] 导出格式 / [EN] Export format / [日本] エクスポート形式',
    )

    # [中文] 是否使用高精度版（仅联网）
    parser.add_argument(
        '--accurate',
        action='store_true',
        help='[中文] 联网用高精度版 / [EN] Use accurate / [日本] 高精度版',
    )

    return parser


def apply_args_to_config(args, config):
    """
    [中文] 把命令行参数应用到 config（仅当参数被显式指定时才覆盖）
    [EN]   Apply CLI args to config (only override when explicitly set)
    [日本] CLI 引数を config に反映（明示的に指定された時のみ上書き）

    Args:
        args: argparse.Namespace
        config: Config 对象
    """
    if args.mode:
        config['mode'] = args.mode
    if args.lang:
        config['lang_preset'] = args.lang
    if args.online_lang:
        config['online_lang'] = args.online_lang
    if args.fmt:
        config['export_format'] = args.fmt
    if args.accurate:
        config['use_accurate'] = True


def make_progress_printer():
    """
    [中文] 生成一个进度条打印函数
    [EN]   Return a progress printer
    [日本] プログレスバー表示関数を生成

    Returns:
        callable(current, total)
    """
    BAR_LENGTH = 30

    def printer(current, total):
        # [中文] 计算填充的字符数 / [EN] Calculate filled length / [日本] 埋めた部分の長さを計算
        filled = int(BAR_LENGTH * current / total) if total > 0 else 0
        bar = '█' * filled + '░' * (BAR_LENGTH - filled)
        # [中文] \r 使光标回到行首，实现进度条动画
        # [EN]   \r returns cursor to line start for animation
        # [日本] \r でカーソルを行頭に戻してアニメーション効果
        print(f'\r进度 / Progress / 進捗 [{bar}] {current}/{total}', end='', flush=True)
        # [中文] 结束时换行 / [EN] Newline when done / [日本] 完了時に改行
        if current == total:
            print()

    return printer


def run_cli():
    """
    [中文] CLI 主入口
    [EN]   CLI main entry
    [日本] CLI メインエントリ

    Returns:
        int: [中文] 退出码 / [EN] Exit code / [日本] 終了コード
    """
    # ─── [中文] 1. 解析参数 / [EN] Parse args / [日本] 引数を解析 ───
    parser = build_parser()
    args = parser.parse_args()

    # ─── [中文] 2. 初始化处理器 / [EN] Init processor / [日本] プロセッサー初期化 ───
    processor = OCRProcessor()

    # ─── [中文] 3. 应用命令行参数 / [EN] Apply args / [日本] 引数を適用 ───
    apply_args_to_config(args, processor.config)

    # ─── [中文] 4. 打印头部信息 / [EN] Print header / [日本] ヘッダー表示 ───
    print('=' * 70)
    print(f"📁 图片目录 / Image dir / 画像: {IMAGE_DIR}")
    print(f"📂 导出目录 / Output dir / 出力: {OUTPUT_DIR}")
    print(f"🔧 模式 / Mode / モード: {processor.config['mode']} | "
          f"语言 / Lang / 言語: {processor.config.get('lang_preset')}")
    print('=' * 70)

    # ─── [中文] 5. 执行识别 / [EN] Run recognition / [日本] 認識実行 ───
    results = processor.process(
        log_callback=print,                  # [中文] 直接用 print 输出日志
        progress_callback=make_progress_printer(),
    )

    # ─── [中文] 6. 导出结果 / [EN] Export / [日本] エクスポート ───
    if results:
        fmt = processor.config['export_format']
        output_path = processor.export(results, fmt)
        print(f"\n✓ 识别完成 / Done / 完了: {len(results)} 张 / images / 枚")
        print(f"✓ 已导出 / Exported / 出力済み: {output_path}")
        return 0  # [中文] 成功退出码 / [EN] Success / [日本] 成功

    print("\n⚠ 无结果 / No results / 結果なし")
    return 1  # [中文] 失败退出码 / [EN] Failure / [日本] 失敗
