# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 路径管理模块 / Path Management / パス管理モジュール
═══════════════════════════════════════════════════════════════════════

[中文] 统一管理程序使用到的各种目录路径
       兼容两种运行模式：① 直接运行 Python 源码 ② PyInstaller 打包后的 exe

[EN]   Centralized path management for the application.
       Compatible with both running modes:
         1) Running Python source directly
         2) Running as a PyInstaller-packaged executable

[日本] アプリケーションが使用するパスを一元管理します。
       以下の 2 つの実行モードに対応しています：
         1) Python ソースを直接実行
         2) PyInstaller でパッケージ化された exe を実行
═══════════════════════════════════════════════════════════════════════
"""
import sys
from pathlib import Path


def get_base_dir() -> Path:
    """
    [中文] 获取程序的基准目录（存放配置、图片、输出的目录）
    [EN]   Get the base directory (where configs, images, outputs reside)
    [日本] アプリの基準ディレクトリを取得（設定・画像・出力の格納先）

    [中文] 打包后：返回 exe 所在目录
           未打包：返回脚本所在目录的上一级（项目根目录）
    [EN]   Packaged: returns directory containing the exe
           Not packaged: returns the project root directory
    [日本] パッケージ化後: exe のあるディレクトリを返します
           未パッケージ: プロジェクトのルートディレクトリを返します
    """
    if getattr(sys, 'frozen', False):
        # [中文] PyInstaller 打包后，sys.frozen 为 True
        # [EN]   When packaged by PyInstaller, sys.frozen is True
        # [日本] PyInstaller でパッケージ化されると sys.frozen が True になる
        return Path(sys.executable).parent
    # [中文] 源码运行时，以本文件所在目录的上级（项目根）为准
    # [EN]   When running source, use the parent of this file's directory
    # [日本] ソース実行時は、このファイルの親ディレクトリをベースとする
    return Path(__file__).parent.parent


# ─────────────────────────────────────────────────────────────────────
# [中文] 定义各个关键目录 / [EN] Define key directories / [日本] 主要ディレクトリの定義
# ─────────────────────────────────────────────────────────────────────
BASE_DIR = get_base_dir()

# [中文] 图片输入目录 / [EN] Input images folder / [日本] 入力画像フォルダ
IMAGE_DIR = BASE_DIR / "image_data"

# [中文] 导出结果目录 / [EN] Output results folder / [日本] 出力結果フォルダ
OUTPUT_DIR = BASE_DIR / "output_file"

# [中文] 离线模型目录 / [EN] Offline models folder / [日本] オフラインモデルフォルダ
MODEL_DIR = BASE_DIR / "models"

# [中文] 配置文件路径 / [EN] Config file path / [日本] 設定ファイルのパス
CONFIG_FILE = BASE_DIR / "config.json"


def ensure_dirs():
    """
    [中文] 确保所有必需的目录都存在，不存在则创建
    [EN]   Ensure all required directories exist; create them if missing
    [日本] 必要なディレクトリがすべて存在することを確認し、なければ作成
    """
    for d in (IMAGE_DIR, OUTPUT_DIR, MODEL_DIR):
        d.mkdir(parents=True, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────
# [中文] 支持的图片格式 / [EN] Supported image formats / [日本] 対応画像形式
# ─────────────────────────────────────────────────────────────────────
SUPPORTED_EXT = {
    '.jpg', '.jpeg', '.png', '.bmp',
    '.tiff', '.tif', '.webp'
}


def get_image_files():
    """
    [中文] 扫描 image_data/ 目录，返回所有支持格式的图片路径列表
    [EN]   Scan image_data/ and return a list of supported image paths
    [日本] image_data/ をスキャンし、対応形式の画像パスリストを返す

    Returns:
        list[Path]: [中文] 图片路径列表 / [EN] list of image paths / [日本] 画像パスのリスト
    """
    if not IMAGE_DIR.exists():
        return []

    images = []
    for ext in SUPPORTED_EXT:
        # [中文] 同时匹配小写和大写扩展名
        # [EN]   Match both lowercase and uppercase extensions
        # [日本] 大文字・小文字両方の拡張子にマッチ
        images.extend(IMAGE_DIR.glob(f'*{ext}'))
        images.extend(IMAGE_DIR.glob(f'*{ext.upper()}'))

    # [中文] 去重后按文件名排序 / [EN] dedupe and sort / [日本] 重複を除いてソート
    return sorted(set(images))


def validate_image(image_path):
    """
    [中文] 验证图片文件是否有效（非空、可读、尺寸合理）
    [EN]   Validate image file (non-empty, readable, reasonable size)
    [日本] 画像ファイルの検証（空でない、読み取り可能、適切なサイズ）

    Args:
        image_path (Path): [中文] 图片路径 / [EN] Image path / [日本] 画像パス

    Returns:
        tuple[bool, str | None]:
            [中文] (是否有效, 错误信息或None) / [EN] (valid, error or None) / [日本] (有効か, エラーまたはNone)
    """
    from pathlib import Path

    path = Path(image_path)

    # [中文] 文件存在检查 / [EN] File existence check / [日本] ファイル存在確認
    if not path.exists():
        return False, "文件不存在 / File not found / ファイルが見つかりません"

    # [中文] 文件大小检查 / [EN] File size check / [日本] ファイルサイズ確認
    size = path.stat().st_size
    if size == 0:
        return False, "文件为空 / File is empty / ファイルが空です"
    if size > 20 * 1024 * 1024:  # 20MB
        return False, "文件过大 (>20MB) / File too large / ファイルが大きすぎます"

    # [中文] 文件头魔数验证 / [EN] Magic number verification / [日本] マジックナンバー検証
    ext = path.suffix.lower()
    magic_checks = {
        '.jpg':  (b'\xff\xd8\xff',),
        '.jpeg': (b'\xff\xd8\xff',),
        '.png':  (b'\x89PNG\r\n\x1a\n',),
        '.bmp':  (b'BM',),
        '.tiff': (b'II*\x00', b'MM\x00*'),
        '.tif':  (b'II*\x00', b'MM\x00*'),
        '.webp': (b'RIFF',),
    }

    if ext in magic_checks:
        try:
            with open(path, 'rb') as f:
                header = f.read(12)
            if not any(header.startswith(magic) for magic in magic_checks[ext]):
                return False, "文件格式无效 / Invalid format / 形式が無効です"
        except OSError as e:
            return False, f"文件读取失败 / Read error / 読込失敗: {e}"

    return True, None
