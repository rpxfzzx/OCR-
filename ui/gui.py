# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 GUI 界面模块 / GUI Module / GUI モジュール
═══════════════════════════════════════════════════════════════════════

[中文] 基于 Tkinter 的图形界面，Python 自带无需安装
[EN]   Tkinter-based GUI; Tkinter ships with Python, no install needed
[日本] Tkinter ベースの GUI、Python 標準搭載で追加インストール不要

[中文] 界面结构 / [EN] UI Layout / [日本] UI レイアウト:
       ┌─────────────────────────────────┐
       │  识别设置 (Mode/Lang/Format)     │
       ├─────────────────────────────────┤
       │  API 配置 (仅联网需要)            │
       ├─────────────────────────────────┤
       │  [开始] [停止] [打开目录] ...     │
       ├─────────────────────────────────┤
       │  进度条                          │
       ├─────────────────────────────────┤
       │  日志显示区 (scrollable)          │
       ├─────────────────────────────────┤
       │  状态栏                          │
       └─────────────────────────────────┘
═══════════════════════════════════════════════════════════════════════
"""
import os
import sys
import shutil
import subprocess
import threading
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

from core.processor import OCRProcessor
from core.config import LANG_PRESETS, BAIDU_LANGS, EXPORT_FORMATS
from core.paths import IMAGE_DIR, OUTPUT_DIR, MODEL_DIR


# ─────────────────────────────────────────────────────────────────────
# [中文] UI 常量 / [EN] UI constants / [日本] UI 定数
# ─────────────────────────────────────────────────────────────────────
WINDOW_TITLE = "OCR 多语言识别工具 v2.0 — 离线/联网 / Offline/Online / オフライン/オンライン"
WINDOW_SIZE = "820x680"
WINDOW_MIN_SIZE = (780, 600)

# [中文] 百度云申请页面 / [EN] Baidu Cloud registration / [日本] 百度云 申込ページ
BAIDU_CONSOLE_URL = "https://console.bce.baidu.com/ai/#/ai/ocr/overview/index"


class OCRApp:
    """
    [中文] GUI 主应用类
    [EN]   Main GUI application class
    [日本] GUI メインアプリケーションクラス
    """

    def __init__(self, root):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(*WINDOW_MIN_SIZE)

        # ─── [中文] 状态变量 / [EN] State variables / [日本] 状態変数 ───
        self.processor = OCRProcessor()
        self.is_running = False       # [中文] 是否正在处理
        self.stop_flag = False        # [中文] 停止标志
        self.results = []             # [中文] 最近一次的识别结果

        # ─── [中文] Tkinter 变量（双向绑定 UI 和数据）
        # ─── [EN]   Tkinter variables (two-way UI-data binding)
        # ─── [日本] Tkinter 変数（UI とデータの双方向バインド）
        self.mode_var = tk.StringVar(value='offline')
        self.preset_var = tk.StringVar(value='中英')
        self.online_lang_var = tk.StringVar(value='CHN_ENG')
        self.fmt_var = tk.StringVar(value='xlsx')
        self.accurate_var = tk.BooleanVar(value=False)
        self.api_key_var = tk.StringVar()
        self.secret_key_var = tk.StringVar()
        self.status_var = tk.StringVar(value="就绪 / Ready / 準備完了")

        # ─── [中文] 构建界面 / [EN] Build UI / [日本] UI 構築 ───
        self._build_ui()

        # ─── [中文] 从配置加载设置到 UI / [EN] Load config into UI / [日本] 設定を UI に反映 ───
        self._load_config_to_ui()

        # ─── [中文] 显示欢迎信息 / [EN] Print welcome / [日本] ウェルカムメッセージ ───
        self._print_welcome()

    # ═════════════════════════════════════════════════════════════════
    # [中文] UI 构建 / [EN] UI Building / [日本] UI 構築
    # ═════════════════════════════════════════════════════════════════
    def _build_ui(self):
        """
        [中文] 构建整个界面
        [EN]   Build the entire UI
        [日本] UI 全体を構築
        """
        self._build_settings_panel()
        self._build_api_panel()
        self._build_action_bar()
        self._build_progress_bar()
        self._build_log_area()
        self._build_status_bar()

        # ─── [中文] 注册拖放事件 / [EN] Register drag-drop / [日本] ドラッグ＆ドロップ登録 ───
        self._setup_drag_drop()

    def _build_settings_panel(self):
        """
        [中文] 构建识别设置面板
        [EN]   Build the recognition settings panel
        [日本] 認識設定パネルを構築
        """
        panel = ttk.LabelFrame(self.root, text="识别设置 / Settings / 設定", padding=10)
        panel.pack(fill='x', padx=10, pady=5)

        # ─── 第1行：识别模式 / Row 1: Mode / 1行目: モード ───
        ttk.Label(panel, text="模式 / Mode / モード:").grid(row=0, column=0, sticky='w', padx=5, pady=3)
        ttk.Radiobutton(
            panel, text="🔌 离线 / Offline / オフライン",
            variable=self.mode_var, value='offline'
        ).grid(row=0, column=1, sticky='w', padx=5)
        ttk.Radiobutton(
            panel, text="🌐 联网 / Online / オンライン",
            variable=self.mode_var, value='online'
        ).grid(row=0, column=2, sticky='w', padx=5)

        # ─── 第2行：离线语言 / Row 2: Offline Lang / 2行目: オフライン言語 ───
        ttk.Label(panel, text="离线语言 / Offline Lang / オフライン言語:").grid(
            row=1, column=0, sticky='w', padx=5, pady=3
        )
        ttk.Combobox(
            panel, textvariable=self.preset_var,
            values=list(LANG_PRESETS.keys()),
            state='readonly', width=15,
        ).grid(row=1, column=1, sticky='w', padx=5)
        ttk.Label(
            panel,
            text="(中日韩混排请选「全部-分轮」/ Mixed CJK → select 'all' / 中日韓混在 → 「全部-分轮」)",
            foreground='gray',
        ).grid(row=1, column=2, columnspan=2, sticky='w')

        # ─── 第3行：联网语言 / Row 3: Online Lang / 3行目: オンライン言語 ───
        ttk.Label(panel, text="联网语言 / Online Lang / オンライン言語:").grid(
            row=2, column=0, sticky='w', padx=5, pady=3
        )
        ttk.Combobox(
            panel, textvariable=self.online_lang_var,
            values=BAIDU_LANGS,
            state='readonly', width=15,
        ).grid(row=2, column=1, sticky='w', padx=5)
        ttk.Checkbutton(
            panel,
            text="高精度版 / Accurate / 高精度 (more accurate, less quota)",
            variable=self.accurate_var,
        ).grid(row=2, column=2, sticky='w', padx=5)

        # ─── 第4行：导出格式 / Row 4: Export Format / 4行目: エクスポート形式 ───
        ttk.Label(panel, text="导出格式 / Format / 形式:").grid(
            row=3, column=0, sticky='w', padx=5, pady=3
        )
        fmt_frame = ttk.Frame(panel)
        fmt_frame.grid(row=3, column=1, columnspan=3, sticky='w')
        for fmt in EXPORT_FORMATS:
            ttk.Radiobutton(
                fmt_frame, text=fmt.upper(),
                variable=self.fmt_var, value=fmt,
            ).pack(side='left', padx=8)

    def _build_api_panel(self):
        """
        [中文] 构建百度云 API 配置面板
        [EN]   Build the Baidu Cloud API config panel
        [日本] 百度云 API 設定パネルを構築
        """
        panel = ttk.LabelFrame(
            self.root,
            text="联网模式 · 百度云 API 配置 / Baidu Cloud API / 百度云 API 設定",
            padding=10,
        )
        panel.pack(fill='x', padx=10, pady=5)

        # API Key
        ttk.Label(panel, text="API Key:").grid(row=0, column=0, sticky='w', padx=5, pady=3)
        ttk.Entry(panel, textvariable=self.api_key_var, width=55).grid(row=0, column=1, padx=5)

        # Secret Key（密码框）
        ttk.Label(panel, text="Secret Key:").grid(row=1, column=0, sticky='w', padx=5, pady=3)
        ttk.Entry(
            panel, textvariable=self.secret_key_var,
            width=55, show='*',   # [中文] 用 * 隐藏密钥
        ).grid(row=1, column=1, padx=5)

        # 按钮
        ttk.Button(
            panel, text="💾 保存 / Save / 保存",
            command=self._on_save_config, width=12,
        ).grid(row=0, column=2, padx=5)
        ttk.Button(
            panel, text="🔑 申请 / Apply / 申込",
            command=self._open_baidu_console, width=12,
        ).grid(row=1, column=2, padx=5)

    def _build_action_bar(self):
        """
        [中文] 构建操作按钮栏
        [EN]   Build the action button bar
        [日本] 操作ボタンバーを構築
        """
        bar = ttk.Frame(self.root)
        bar.pack(fill='x', padx=10, pady=5)

        self.start_btn = ttk.Button(
            bar, text="▶  开始识别 / Start / 開始",
            command=self._on_start, width=18,
        )
        self.start_btn.pack(side='left', padx=3)

        self.stop_btn = ttk.Button(
            bar, text="■  停止 / Stop / 停止",
            command=self._on_stop, width=12, state='disabled',
        )
        self.stop_btn.pack(side='left', padx=3)

        ttk.Separator(bar, orient='vertical').pack(side='left', fill='y', padx=8)

        ttk.Button(
            bar, text="📁 图片目录 / Images / 画像",
            command=lambda: self._open_dir(IMAGE_DIR),
        ).pack(side='left', padx=3)

        ttk.Button(
            bar, text="📂 导出目录 / Output / 出力",
            command=lambda: self._open_dir(OUTPUT_DIR),
        ).pack(side='left', padx=3)

        ttk.Button(
            bar, text="🗑 清空日志 / Clear / クリア",
            command=lambda: self.log_text.delete('1.0', 'end'),
        ).pack(side='left', padx=3)

    def _build_progress_bar(self):
        """
        [中文] 构建进度条
        [EN]   Build the progress bar
        [日本] プログレスバーを構築
        """
        self.progress = ttk.Progressbar(self.root, mode='determinate')
        self.progress.pack(fill='x', padx=10, pady=2)

    def _build_log_area(self):
        """
        [中文] 构建日志显示区
        [EN]   Build the log area
        [日本] ログ表示エリアを構築
        """
        frame = ttk.LabelFrame(self.root, text="处理日志 / Log / ログ", padding=5)
        frame.pack(fill='both', expand=True, padx=10, pady=5)
        self.log_text = scrolledtext.ScrolledText(
            frame, wrap='word',
            font=('Consolas', 9),  # [中文] 等宽字体，便于查看
            height=15,
        )
        self.log_text.pack(fill='both', expand=True)

    def _build_status_bar(self):
        """
        [中文] 构建底部状态栏
        [EN]   Build the bottom status bar
        [日本] ステータスバーを構築
        """
        ttk.Label(
            self.root, textvariable=self.status_var,
            relief='sunken', anchor='w',
        ).pack(fill='x', side='bottom')

    # ═════════════════════════════════════════════════════════════════
    # [中文] 配置读写 / [EN] Config I/O / [日本] 設定入出力
    # ═════════════════════════════════════════════════════════════════
    def _load_config_to_ui(self):
        """
        [中文] 从 config 对象读取值并填充 UI
        [EN]   Load values from config object into UI
        [日本] config オブジェクトから UI に値を読み込む
        """
        c = self.processor.config
        self.mode_var.set(c.get('mode', 'offline'))
        self.preset_var.set(c.get('lang_preset', '中英'))
        self.online_lang_var.set(c.get('online_lang', 'CHN_ENG'))
        self.fmt_var.set(c.get('export_format', 'xlsx'))
        self.api_key_var.set(c.get('api_key', ''))
        self.secret_key_var.set(c.get('secret_key', ''))
        self.accurate_var.set(c.get('use_accurate', False))

    def _save_ui_to_config(self, silent=False):
        """
        [中文] 把 UI 当前值保存到 config
        [EN]   Save current UI values to config
        [日本] 現在の UI 値を config に保存

        Args:
            silent (bool):
                [中文] True 则不弹窗提示 / [EN] True to skip popup / [日本] True でポップアップなし
        """
        self.processor.config.update({
            'mode': self.mode_var.get(),
            'lang_preset': self.preset_var.get(),
            'online_lang': self.online_lang_var.get(),
            'export_format': self.fmt_var.get(),
            'api_key': self.api_key_var.get().strip(),
            'secret_key': self.secret_key_var.get().strip(),
            'use_accurate': self.accurate_var.get(),
        })
        self.processor.config.save()

        if not silent:
            self.log("✓ 配置已保存 / Config saved / 設定を保存しました")
            messagebox.showinfo("提示 / Info / 情報", "配置已保存 / Saved / 保存完了")

    # ═════════════════════════════════════════════════════════════════
    # [中文] 事件处理 / [EN] Event handlers / [日本] イベントハンドラ
    # ═════════════════════════════════════════════════════════════════
    def _on_save_config(self):
        """[中文] 点击保存按钮 / [EN] On Save click / [日本] 保存ボタンクリック"""
        self._save_ui_to_config(silent=False)

    def _open_baidu_console(self):
        """[中文] 打开百度云申请页面 / [EN] Open Baidu console / [日本] 百度云コンソールを開く"""
        webbrowser.open(BAIDU_CONSOLE_URL)

    def _open_dir(self, path):
        """
        [中文] 跨平台打开文件夹
        [EN]   Open a folder (cross-platform)
        [日本] フォルダを開く（クロスプラットフォーム）
        """
        path = Path(path)
        try:
            if sys.platform == 'win32':
                os.startfile(str(path))
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', str(path)])
            else:
                subprocess.Popen(['xdg-open', str(path)])
        except Exception as e:
            messagebox.showerror(
                "错误 / Error / エラー",
                f"无法打开目录 / Cannot open / 開けません: {e}"
            )

    def _on_start(self):
        """
        [中文] 开始识别按钮点击
        [EN]   Start button clicked
        [日本] 開始ボタンクリック
        """
        if self.is_running:
            return  # [中文] 防止重复点击 / [EN] Prevent double-click / [日本] 二重クリック防止

        # [中文] 保存当前 UI 状态到 config / [EN] Save UI state / [日本] UI 状態を保存
        self._save_ui_to_config(silent=True)

        # [中文] 更新运行状态 / [EN] Update running state / [日本] 実行状態を更新
        self.is_running = True
        self.stop_flag = False
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.progress['value'] = 0

        # [中文] 识别在后台线程执行，避免 UI 卡死
        # [EN]   Run recognition in background thread to keep UI responsive
        # [日本] 認識をバックグラウンドスレッドで実行し UI をブロックしない
        threading.Thread(target=self._run_in_thread, daemon=True).start()

    def _on_stop(self):
        """[中文] 停止按钮点击 / [EN] Stop clicked / [日本] 停止ボタンクリック"""
        self.stop_flag = True
        self.log("⚠ 正在停止 / Stopping / 停止中...")

    def _run_in_thread(self):
        """
        [中文] 在后台线程执行识别流程
        [EN]   Run recognition pipeline in background thread
        [日本] バックグラウンドスレッドで認識フローを実行
        """
        try:
            # [中文] 调用核心处理器 / [EN] Call core processor / [日本] コアプロセッサー呼び出し
            self.results = self.processor.process(
                log_callback=self.log,
                progress_callback=self.update_progress,
                stop_flag=lambda: self.stop_flag,
            )

            if self.results:
                self.log(f"✓ 识别完成 / Done / 完了：{len(self.results)} 张")
                # [中文] 自动导出 / [EN] Auto export / [日本] 自動エクスポート
                fmt = self.fmt_var.get()
                output_path = self.processor.export(self.results, fmt)

                if output_path:
                    self.log(f"✓ 已导出 / Exported / 出力済み: {output_path}")
                    self.status_var.set(f"✓ 完成 / Done / 完了 → {output_path.name}")

                    # [中文] 询问是否打开目录 / [EN] Ask to open dir / [日本] ディレクトリを開くか確認
                    if messagebox.askyesno(
                        "完成 / Done / 完了",
                        f"已导出到 / Exported to / 出力先:\n{output_path}\n\n"
                        f"是否打开导出目录？/ Open output folder? / 出力フォルダを開きますか？"
                    ):
                        self._open_dir(OUTPUT_DIR)
            else:
                self.log("⚠ 无结果 / No results / 結果なし")
                self.status_var.set("无结果 / No results / 結果なし")

        except Exception as e:
            # [中文] 捕获所有异常并显示 / [EN] Catch and display all errors / [日本] 例外を表示
            self.log(f"✗ 错误 / Error / エラー: {e}")
            self.log(traceback.format_exc())
            messagebox.showerror("错误 / Error / エラー", str(e))

        finally:
            # [中文] 恢复按钮状态 / [EN] Restore button state / [日本] ボタン状態を復元
            self.is_running = False
            self.start_btn.config(state='normal')
            self.stop_btn.config(state='disabled')

    # ═════════════════════════════════════════════════════════════════
    # [中文] UI 辅助方法 / [EN] UI helpers / [日本] UI ヘルパー
    # ═════════════════════════════════════════════════════════════════
    def log(self, msg):
        """
        [中文] 追加一条日志到日志区
        [EN]   Append a line to the log area
        [日本] ログエリアに 1 行追加
        """
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.log_text.insert('end', f"[{timestamp}] {msg}\n")
        self.log_text.see('end')  # [中文] 自动滚动到底部 / [EN] Auto scroll / [日本] 自動スクロール
        # [中文] 强制刷新，确保日志立即显示
        # [EN]   Force refresh so log shows immediately
        # [日本] ログを即時表示するために強制リフレッシュ
        self.root.update_idletasks()

    def update_progress(self, current, total):
        """
        [中文] 更新进度条
        [EN]   Update progress bar
        [日本] プログレスバー更新
        """
        self.progress['maximum'] = total
        self.progress['value'] = current
        self.status_var.set(f"处理中 / Processing / 処理中: {current}/{total}")
        self.root.update_idletasks()

    # ═════════════════════════════════════════════════════════════════
    # [中文] 拖放支持 / [EN] Drag & drop / [日本] ドラッグ＆ドロップ
    # ═════════════════════════════════════════════════════════════════
    def _setup_drag_drop(self):
        """
        [中文] 注册拖放事件（Windows 平台支持文件拖放）
        [EN]   Register drag-drop events (Windows supports file drag-drop)
        [日本] ドラッグ＆ドロップイベントを登録（Windows でファイルドロップ対応）
        """
        try:
            # [中文] tkinterdnd2 需要单独安装，不存在则静默跳过
            # [EN]   tkinterdnd2 needs separate install; skip silently if missing
            # [日本] tkinterdnd2 は別途インストールが必要、なければ静かにスキップ
            from tkinterdnd2 import DND_FILES, TkinterDnD
            if isinstance(self.root, TkinterDnD.Tk):
                self.root.drop_target_register(DND_FILES)
                self.root.dnd_bind('<<Drop>>', self._on_drop)
                self.log("ⓘ 拖放功能已启用 / Drag-drop enabled / D&D 有効")
        except ImportError:
            pass

    def _on_drop(self, event):
        """
        [中文] 处理文件拖放 / [EN] Handle file drop / [日本] ファイルドロップ処理
        """
        # [中文] tkinterdnd2 返回的 event.data 格式为带花括号的路径
        # [EN]   tkinterdnd2 returns paths enclosed in braces
        # [日本] tkinterdnd2 は中括弧で囲まれたパスを返す
        raw = event.data.strip()
        paths = []

        # [中文] 解析拖放路径 / [EN] Parse dropped paths / [日本] ドロップされたパスを解析
        import re
        for match in re.finditer(r'\{([^}]+)\}|(\S+)', raw):
            paths.append(match.group(1) or match.group(2))

        if not paths:
            return

        # [中文] 复制所有文件到 image_data/ / [EN] Copy all files to image_data/ / [日本] 全ファイルを image_data/ にコピー
        copied = 0
        for src in paths:
            src_path = Path(src)
            if not src_path.is_file():
                continue
            ext = src_path.suffix.lower()
            from core.paths import SUPPORTED_EXT
            if ext in SUPPORTED_EXT:
                dest = IMAGE_DIR / src_path.name
                # [中文] 避免覆盖，添加序号 / [EN] Avoid overwrite by appending number / [日本] 上書き防止のため番号を付与
                counter = 1
                while dest.exists():
                    dest = IMAGE_DIR / f"{src_path.stem}_{counter}{src_path.suffix}"
                    counter += 1
                shutil.copy2(src_path, dest)
                copied += 1

        if copied > 0:
            self.log(f"✓ 拖放导入 {copied} 张图片 / Imported {copied} images / {copied} 枚の画像をインポート")
            self.status_var.set(f"已导入 / Imported / インポート: {copied} 张 / images / 枚")
        else:
            self.log("ⓘ 拖放文件无支持的图片格式 / No supported formats / 対応形式なし")

    # ═════════════════════════════════════════════════════════════════
    # [中文] 欢迎信息 / [EN] Welcome / [日本] ウェルカム
    # ═════════════════════════════════════════════════════════════════
    def _print_welcome(self):
        """
        [中文] 启动时打印欢迎信息
        [EN]   Print welcome on startup
        [日本] 起動時にウェルカムを表示
        """
        self.log(f"📁 图片目录 / Image dir / 画像: {IMAGE_DIR}")
        self.log(f"📂 导出目录 / Output dir / 出力: {OUTPUT_DIR}")
        self.log(f"🧠 模型目录 / Model dir / モデル: {MODEL_DIR}")
        self.log("=" * 70)
        self.log("使用步骤 / Usage / 使い方:")
        self.log("  ① 把图片放入 image_data/ / Put images in image_data/ / 画像を image_data/ に配置")
        self.log("  ② 选择模式和语言 / Select mode and language / モードと言語を選択")
        self.log("  ③ 点击开始识别 / Click Start / 開始ボタンをクリック")
        self.log("  ④ 结果保存在 output_file/ / Output in output_file/ / 結果は output_file/ に")
        self.log("=" * 70)


# ═════════════════════════════════════════════════════════════════════
# [中文] GUI 入口函数 / [EN] GUI entry / [日本] GUI エントリ
# ═════════════════════════════════════════════════════════════════════
def run_gui():
    """
    [中文] 启动 GUI 界面（供外部调用）
    [EN]   Start the GUI (to be called externally)
    [日本] GUI を起動（外部から呼び出される）
    """
    root = tk.Tk()

    # [中文] 应用系统主题 / [EN] Apply system theme / [日本] システムテーマを適用
    try:
        style = ttk.Style()
        if sys.platform == 'win32':
            style.theme_use('vista')
        else:
            style.theme_use('clam')
    except Exception:
        pass  # [中文] 主题切换失败时使用默认 / [EN] Fall back to default / [日本] 失敗時はデフォルト

    OCRApp(root)
    root.mainloop()
