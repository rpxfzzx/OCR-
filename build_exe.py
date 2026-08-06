# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 一键打包脚本 / Build Script / ビルドスクリプト
═══════════════════════════════════════════════════════════════════════

[中文] 把 Python 源码打包成独立的 exe，用户双击即可运行，无需安装 Python

[EN]   Packages the Python source into a standalone exe
       End users can run it without installing Python

[日本] Python ソースを独立した exe にパッケージ化
       エンドユーザーは Python 不要で実行可能

[中文] 两种版本 / [EN] Two versions / [日本] 2 バージョン:
  - 轻量版 (Lite): ~30MB, 仅联网 / online only / オンラインのみ
  - 完整版 (Full): ~1.5GB, 含离线引擎 / offline included / オフライン含む

[中文] 用法 / [EN] Usage / [日本] 使い方:
    python build_exe.py
═══════════════════════════════════════════════════════════════════════
"""
import sys
import os
import io
import shutil
import subprocess
from pathlib import Path


# ═════════════════════════════════════════════════════════════════════
# [中文] 编码安全层：解决中文Windows控制台GBK编码导致的崩溃问题
# [EN]   Encoding safety: fix GBK console crashes on Chinese Windows
# [日本] エンコーディング安全層：中国語WindowsのGBKコンソールクラッシュ対策
# ═════════════════════════════════════════════════════════════════════

def _setup_console_encoding():
    """
    [中文] 强制 stdout/stderr 使用 UTF-8，防止 emoji 和日文输出崩溃
          中文 Windows 默认 GBK (cp936)，不支持的字符会抛 UnicodeEncodeError

    [EN]   Force stdout/stderr to UTF-8 to prevent emoji/Japanese output crashes
          Chinese Windows defaults to GBK (cp936) which raises on unsupported chars

    [日本] stdout/stderr を UTF-8 に強制設定し、絵文字・日本語出力のクラッシュを防止
          中国語 Windows の既定 GBK (cp936) は未対応文字で例外を出す
    """
    if sys.platform != 'win32':
        return

    # [中文] 设置 PYTHONIOENCODING 环境变量（影响子进程）
    # [EN]   Set PYTHONIOENCODING env var (affects subprocesses)
    # [日本] PYTHONIOENCODING 環境変数を設定（子プロセスに影響）
    if not os.environ.get('PYTHONIOENCODING'):
        os.environ['PYTHONIOENCODING'] = 'utf-8'

    for stream_name in ('stdout', 'stderr'):
        stream = getattr(sys, stream_name)
        try:
            # [中文] Python 3.7+ 用 reconfigure；低版本用 TextIOWrapper
            # [EN]   Python 3.7+ use reconfigure; older use TextIOWrapper
            # [日本] Python 3.7+ は reconfigure、旧版は TextIOWrapper
            if hasattr(stream, 'reconfigure'):
                stream.reconfigure(encoding='utf-8', errors='replace')
            elif isinstance(stream, io.TextIOWrapper):
                setattr(sys, stream_name, io.TextIOWrapper(
                    stream.buffer, encoding='utf-8', errors='replace'
                ))
        except Exception:
            pass


# [中文] 在 import 阶段就设置编码 / [EN] Setup encoding at import time
_setup_console_encoding()


def safe_print(msg):
    """
    [中文] 安全打印：自动处理编码，替换无法显示的字符为 '?'
    [EN]   Safe print: auto-handle encoding, replace undisplayable chars with '?'
    [日本] 安全出力：エンコーディング自動処理、表示不能文字は '?' に置換
    """
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        # [中文] 极端情况下的最终兜底（正常情况下 _setup_console_encoding 已处理）
        print(msg.encode('ascii', errors='replace').decode('ascii'), flush=True)


def safe_input(prompt):
    """
    [中文] 安全输入：在中文 Windows 控制台下正确处理中文输入
    [EN]   Safe input: correctly handle Chinese input on Chinese Windows console
    [日本] 安全入力：中国語 Windows コンソールで中国語入力を正しく処理
    """
    try:
        safe_print(prompt)
        return input().strip()
    except UnicodeDecodeError:
        # [中文] GBK 兼容模式降级
        return input("Enter: ").strip()


# ─────────────────────────────────────────────────────────────────────
# [中文] 路径常量 / [EN] Path constants / [日本] パス定数
# ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DIST_DIR = BASE_DIR / "dist"
BUILD_DIR = BASE_DIR / "build"
MODEL_DIR = BASE_DIR / "models"
RELEASE_DIR = BASE_DIR / "release"

# [中文] exe 文件名使用 ASCII（避免 PyInstaller 中文路径兼容问题）
# [EN]   Exe names use ASCII (avoid PyInstaller Chinese path issues)
# [日本] exe 名は ASCII を使用（PyInstaller の中国語パス問題を回避）
EXE_NAME_LITE = "OCR_Tool_Lite"      # 轻量版 / Lite version
EXE_NAME_FULL = "OCR_Tool_Full"      # 完整版 / Full version
RELEASE_NAME_LITE = "OCR工具_联网版"   # 轻量版发布目录（中文名仅用于发布目录）
RELEASE_NAME_FULL = "OCR工具_完整版"   # 完整版发布目录


def check_pyinstaller():
    """
    [中文] 检查 PyInstaller 是否安装，未安装则自动安装
    [EN]   Check if PyInstaller is installed, install if not
    [日本] PyInstaller の有無を確認、未インストールなら自動インストール
    """
    try:
        import PyInstaller
        safe_print(f"[OK] PyInstaller installed / 已安装 / インストール済み: {PyInstaller.__version__}")
    except ImportError:
        safe_print("[!] Installing PyInstaller / 安装中 / インストール中...")
        subprocess.check_call([
            sys.executable, '-m', 'pip', 'install', 'pyinstaller',
            '-i', 'https://pypi.tuna.tsinghua.edu.cn/simple',
        ])


def preload_models():
    """
    [中文] 打包前预下载所有离线模型
    [EN]   Pre-download all offline models before packaging
    [日本] パッケージ前にすべてのオフラインモデルを事前ダウンロード
    """
    safe_print("\n[*] Pre-download offline models / 离线模型预下载 / モデル事前DL...")
    try:
        import easyocr
        lang_groups = [
            ['ch_sim', 'en'],
            ['ja', 'en'],
            ['ko', 'en'],
            ['ch_tra', 'en'],
        ]
        for langs in lang_groups:
            safe_print(f"    Downloading / 下载 / DL: {langs}")
            easyocr.Reader(
                langs,
                gpu=False,
                model_storage_directory=str(MODEL_DIR),
                download_enabled=True,
                verbose=False,
            )
        safe_print("[OK] Model pre-download complete / 模型预下载完成 / 事前DL完了")
        return True
    except Exception as e:
        safe_print(f"[WARN] Model pre-download failed / 失败 / 失敗: {e}")
        safe_print("      Will download on first run (needs internet)")
        safe_print("      首次运行时仍可联网下载 / 初回実行時にダウンロード可能")
        return False


def _run_pyinstaller(args, description, cwd=None):
    """
    [中文] 安全的 PyInstaller 调用
    [EN]   Safe PyInstaller invocation
    [日本] 安全な PyInstaller 呼び出し

    [中文] 中文Windows下给 PyInstaller 子进程传递 UTF-8 环境变量
    [EN]   Pass UTF-8 env vars to PyInstaller subprocess on Chinese Windows
    """
    if cwd is None:
        cwd = BASE_DIR

    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    # [中文] 清理可能的编码干扰 / [EN] Clear encoding interference
    env.pop('PYTHONLEGACYWINDOWSSTDIO', None)

    safe_print(f"\n{'='*60}")
    safe_print(f"[BUILD] {description}")
    safe_print(f"{'='*60}")

    try:
        subprocess.check_call(
            [sys.executable, '-m', 'PyInstaller'] + args,
            cwd=str(cwd),
            env=env,
            # [中文] 不捕获输出，让 PyInstaller 直接显示进度
            # [EN]   Don't capture, let PyInstaller show progress directly
        )
        safe_print(f"[OK] {description}")
    except subprocess.CalledProcessError as e:
        safe_print(f"[FAIL] {description}: exit code {e.returncode}")
        safe_print("       See build/ directory for details / 详见 build/ 目录")
        raise


def build_lite():
    """
    [中文] 打包轻量版（仅联网功能，体积小）
    [EN]   Build lite version (online only, small)
    [日本] 軽量版をビルド（オンラインのみ、小サイズ）
    """
    safe_print(f"  Name: {EXE_NAME_LITE} | Mode: onefile | Online only (~30MB)")

    args = [
        '--onefile',
        '--windowed',
        f'--name={EXE_NAME_LITE}',
        '--clean',
        '--noconfirm',

        # [中文] 排除庞大的离线依赖，缩小体积
        '--exclude-module=easyocr',
        '--exclude-module=torch',
        '--exclude-module=torchvision',
        '--exclude-module=cv2',
        '--exclude-module=scipy',
        '--exclude-module=skimage',
        '--exclude-module=matplotlib',
        '--exclude-module=PIL',
        '--exclude-module=numpy',
        '--exclude-module=shapely',
        '--exclude-module=pyclipper',

        '--hidden-import=openpyxl',
        '--hidden-import=xlwt',
        '--hidden-import=requests',

        'main.py',
    ]
    _run_pyinstaller(args, "Lite version / 轻量版 / 軽量版")


def build_full():
    """
    [中文] 打包完整版（含离线引擎）
    [EN]   Build full version (with offline engine)
    [日本] 完全版をビルド（オフラインエンジン込み）
    """
    safe_print(f"  Name: {EXE_NAME_FULL} | Mode: onedir | Offline ~1.5GB")
    safe_print("  [WARN] ~1.5GB size, 15-30 min / 约1.5GB, 15-30分钟 / 約1.5GB, 15-30分")

    preload_models()

    args = [
        '--onedir',
        '--windowed',
        f'--name={EXE_NAME_FULL}',
        '--clean',
        '--noconfirm',

        '--collect-all=easyocr',
        '--collect-all=torch',
        '--collect-all=torchvision',

        '--hidden-import=openpyxl',
        '--hidden-import=xlwt',
        '--hidden-import=requests',

        'main.py',
    ]
    _run_pyinstaller(args, "Full version / 完整版 / 完全版")


def prepare_release():
    """
    [中文] 整理发布包：exe + 必需文件夹 + 模型
    [EN]   Prepare release: exe + required folders + models
    [日本] リリース準備：exe + 必要フォルダ + モデル
    """
    safe_print(f"\n[*] Preparing release / 准备发布包 / リリース準備...")
    RELEASE_DIR.mkdir(exist_ok=True)

    # ─── [中文] 轻量版 / [EN] Lite / [日本] 軽量版 ───
    lite_exe = DIST_DIR / f"{EXE_NAME_LITE}.exe"
    if lite_exe.exists():
        lite_release = RELEASE_DIR / RELEASE_NAME_LITE
        lite_release.mkdir(exist_ok=True)
        shutil.copy(lite_exe, lite_release)
        (lite_release / "image_data").mkdir(exist_ok=True)
        (lite_release / "output_file").mkdir(exist_ok=True)

        readme = BASE_DIR / "使用说明.txt"
        if readme.exists():
            shutil.copy(readme, lite_release)
        safe_print(f"  [OK] Lite: {lite_release}")

    # ─── [中文] 完整版 / [EN] Full / [日本] 完全版 ───
    full_dir = DIST_DIR / EXE_NAME_FULL
    if full_dir.exists():
        full_release = RELEASE_DIR / RELEASE_NAME_FULL
        if full_release.exists():
            shutil.rmtree(full_release)
        shutil.copytree(full_dir, full_release)

        (full_release / "image_data").mkdir(exist_ok=True)
        (full_release / "output_file").mkdir(exist_ok=True)

        if MODEL_DIR.exists() and any(MODEL_DIR.iterdir()):
            shutil.copytree(
                MODEL_DIR, full_release / "models",
                dirs_exist_ok=True,
            )
            safe_print("  [OK] Models bundled / 模型已随附 / モデル同梱済み")

        readme = BASE_DIR / "使用说明.txt"
        if readme.exists():
            shutil.copy(readme, full_release)
        safe_print(f"  [OK] Full: {full_release}")

    safe_print(f"\n[OK] Release dir / 发布目录 / リリース: {RELEASE_DIR}")


def cleanup():
    """
    [中文] 清理打包中间产物
    [EN]   Clean up build artifacts
    [日本] ビルド中間ファイルをクリーンアップ
    """
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    for spec in BASE_DIR.glob("*.spec"):
        spec.unlink()


def main():
    """[中文] 打包脚本主入口 / [EN] Main / [日本] メイン"""
    check_pyinstaller()

    safe_print("")
    safe_print("Select build type / 选择打包方式 / ビルドタイプ選択:")
    safe_print("  1. Lite version - Online only / 轻量版-仅联网 (~30MB)")
    safe_print("  2. Full version - Offline included / 完整版-含离线 (~1.5GB)")
    safe_print("  3. Both / 两者都打包 / 両方")
    choice = safe_input("Enter 1/2/3 [default 2 / 默认2]: ") or "2"

    if choice == "1":
        build_lite()
    elif choice == "2":
        build_full()
    elif choice == "3":
        build_lite()
        build_full()
    else:
        safe_print("Invalid choice / 无效选择 / 無効な選択")
        return

    prepare_release()
    cleanup()
    safe_print("\n[DONE] Build complete / 打包完成 / 完了!")


if __name__ == '__main__':
    main()
