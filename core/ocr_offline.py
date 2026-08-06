# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 离线 OCR 引擎 / Offline OCR Engine / オフライン OCR エンジン
═══════════════════════════════════════════════════════════════════════

[中文] 封装 EasyOCR，提供多语言离线识别能力
       EasyOCR 特点：
         - 原生支持 80+ 种语言
         - 无需联网，完全本地运行
         - 模型会自动下载到 models/ 目录

[EN]   Wraps EasyOCR to provide multi-language offline OCR.
       EasyOCR features:
         - Natively supports 80+ languages
         - Fully offline
         - Models auto-downloaded to models/ directory

[日本] EasyOCR をラップし、多言語オフライン認識機能を提供。
       EasyOCR の特徴：
         - 80 以上の言語をネイティブサポート
         - 完全にローカルで動作
         - モデルは models/ ディレクトリに自動ダウンロード
═══════════════════════════════════════════════════════════════════════
"""
from .paths import MODEL_DIR


class OfflineOCR:
    """
    [中文] 离线 OCR 引擎封装类
    [EN]   Offline OCR engine wrapper
    [日本] オフライン OCR エンジンのラッパークラス

    [中文] 使用示例 / [EN] Usage / [日本] 使用例:
        engine = OfflineOCR()
        engine.load(['ch_sim', 'en'])
        texts = engine.recognize('path/to/image.jpg')
    """

    def __init__(self):
        # [中文] EasyOCR Reader 实例，延迟加载 / [EN] Lazy-loaded / [日本] 遅延ロード
        self.reader = None
        # [中文] 当前已加载的语言组合 / [EN] Currently loaded languages / [日本] 現在ロード中の言語
        self.current_langs = None

    def load(self, langs, log_callback=None) -> bool:
        """
        [中文] 加载指定语言组合的模型
        [EN]   Load the model for the given language combination
        [日本] 指定された言語の組み合わせのモデルをロード

        Args:
            langs (list[str]):
                [中文] 语言代码列表，如 ['ch_sim', 'en']
                [EN]   List of language codes, e.g. ['ch_sim', 'en']
                [日本] 言語コードのリスト、例: ['ch_sim', 'en']
            log_callback (callable, optional):
                [中文] 日志回调函数，用于输出加载进度
                [EN]   Logger callback to report loading progress
                [日本] ロード進捗を出力するログコールバック

        Returns:
            bool:
                [中文] True=成功，False=失败
                [EN]   True on success, False on failure
                [日本] 成功なら True、失敗なら False
        """
        def _log(msg):
            # [中文] 安全调用日志回调 / [EN] Safely call logger / [日本] 安全にログを呼び出す
            if log_callback:
                log_callback(msg)

        # [中文] 语言组合没变，跳过重复加载（节省时间）
        # [EN]   Skip reloading if languages haven't changed (saves time)
        # [日本] 言語の組み合わせが変わっていなければ再ロードをスキップ
        if self.reader is not None and self.current_langs == tuple(langs):
            return True

        try:
            _log(f"正在加载离线OCR模型 / Loading offline model / モデルを読み込み中: {langs}")
            _log("  ⓘ 首次使用会下载模型（100-200MB）/ First-time download (100-200MB) / 初回はダウンロード")

            # [中文] 延迟导入，避免未安装时整个程序报错
            # [EN]   Lazy import so the app doesn't fail if easyocr is missing
            # [日本] 遅延インポート：easyocr 未インストールでもアプリ全体が落ちないようにする
            import easyocr

            # [中文] 构造 Reader / [EN] Create Reader / [日本] Reader を作成
            self.reader = easyocr.Reader(
                langs,
                # [中文] 使用 CPU，兼容性最好（GPU 版需要装 CUDA）
                # [EN]   Use CPU for best compatibility (GPU needs CUDA)
                # [日本] 最も互換性の高い CPU を使用（GPU 版は CUDA が必要）
                gpu=False,
                # [中文] 把模型保存到本项目的 models/ 目录，便于随程序分发
                # [EN]   Save models to our models/ dir for portable distribution
                # [日本] モデルをプロジェクトの models/ に保存し、配布しやすくする
                model_storage_directory=str(MODEL_DIR),
                # [中文] 允许首次运行时下载模型
                # [EN]   Allow first-time model download
                # [日本] 初回実行時のモデルダウンロードを許可
                download_enabled=True,
                # [中文] 静默模式，不打印冗余日志
                # [EN]   Silent mode, suppress verbose logs
                # [日本] サイレントモード、冗長なログを抑制
                verbose=False,
            )
            # [中文] 记录当前语言，用于下次判断是否需要重载
            # [EN]   Remember current langs for the next load comparison
            # [日本] 次回のロード判定のために現在の言語を記憶
            self.current_langs = tuple(langs)
            _log(f"✓ 离线OCR模型加载完成 / Model loaded / モデルの読み込み完了")
            return True

        except ImportError:
            _log("✗ 未安装 easyocr / easyocr not installed / easyocr 未インストール")
            _log("  执行 / Run / 実行: pip install easyocr")
            return False
        except Exception as e:
            _log(f"✗ 离线OCR加载失败 / Load failed / ロード失敗: {e}")
            return False

    def recognize(self, image_path, log_callback=None):
        """
        [中文] 识别单张图片，返回文本列表
        [EN]   Recognize a single image, return a list of texts
        [日本] 単一の画像を認識し、テキストのリストを返す

        Args:
            image_path (str | Path):
                [中文] 图片路径 / [EN] Image path / [日本] 画像パス
            log_callback (callable, optional):
                [中文] 日志回调 / [EN] Logger / [日本] ログコールバック

        Returns:
            list[dict]:
                [中文] 每个元素形如 {'text': '...', 'confidence': 0.95}
                [EN]   Each element: {'text': '...', 'confidence': 0.95}
                [日本] 各要素: {'text': '...', 'confidence': 0.95}
        """
        def _log(msg):
            if log_callback:
                log_callback(msg)

        # [中文] 未加载模型时直接返回空 / [EN] Return empty if not loaded / [日本] 未ロードなら空を返す
        if self.reader is None:
            return []

        try:
            # [中文] EasyOCR 返回格式 / [EN] EasyOCR output / [日本] EasyOCR の返り値:
            #   [([[x1,y1],[x2,y2],[x3,y3],[x4,y4]], '文本text', 0.95), ...]
            #   分别是 [坐标框, 识别文本, 置信度]
            result = self.reader.readtext(
                str(image_path),
                detail=1,            # [中文] 返回详细信息（含置信度）
                paragraph=False,     # [中文] 不合并段落，保留原始行
            )

            texts = []
            for item in result:
                # [中文] 解构每一项结果 / [EN] Unpack each result / [日本] 各結果を分解
                if len(item) >= 3:
                    _bbox, text, confidence = item[0], item[1], item[2]
                    texts.append({
                        'text': text,
                        # [中文] 置信度保留3位小数 / [EN] Keep 3 decimal places / [日本] 小数3桁
                        'confidence': round(float(confidence), 3),
                    })
            return texts

        except Exception as e:
            # [中文] 单张失败不影响整体 / [EN] One failure doesn't stop batch / [日本] 1 枚失敗でも全体は継続
            _log(f"[ERROR] 识别失败 / Recognition failed / 認識失敗 {image_path}: {e}")
            return []

    def recognize_multi_round(self, image_path, lang_groups, log_callback=None, stop_flag=None):
        """
        [中文] 分轮识别（用于 EasyOCR 不兼容的语言组合）
                适用场景：图片同时含有中文、日文、韩文
                原理：分别用「中英」「日英」「韩英」各识别一遍，合并去重

        [EN]   Multi-round recognition (for incompatible language combinations).
                Use case: image contains Chinese, Japanese, AND Korean.
                Approach: run separate passes for each group and merge unique results.

        [日本] 分割認識（EasyOCR が同時対応できない言語組み合わせ用）
                用途：画像に中国語・日本語・韓国語が混在する場合
                仕組み：「中英」「日英」「韓英」で別々に認識し、重複を除いて統合

        Args:
            image_path (str | Path):
                [中文] 图片路径 / [EN] Image path / [日本] 画像パス
            lang_groups (list[list[str]]):
                [中文] 语言组列表，如 [['ch_sim','en'], ['ja','en'], ['ko','en']]
                [EN]   List of language groups
                [日本] 言語グループのリスト
            log_callback (callable, optional):
                [中文] 日志回调 / [EN] Logger / [日本] ログコールバック
            stop_flag (callable, optional):
                [中文] 无参函数，返回 True 则中止本图片的分轮识别
                [EN]   Zero-arg function; return True to abort rounds
                [日本] 引数なし関数、True を返すと分割認識を中断

        Returns:
            list[dict]:
                [中文] 合并去重后的文本列表
                [EN]   Merged, deduplicated text list
                [日本] 統合・重複除去後のテキストリスト
        """
        def _should_stop():
            return stop_flag() if stop_flag else False

        all_texts = []
        # [中文] 用集合去重 / [EN] Use set for dedup / [日本] 集合で重複を除去
        seen = set()

        for langs in lang_groups:
            if _should_stop():
                break

            # [中文] 每轮重新加载对应语言模型
            # [EN]   Reload the corresponding model for each round
            # [日本] 各ラウンドで対応するモデルをリロード
            if not self.load(langs, log_callback):
                continue

            texts = self.recognize(image_path, log_callback)
            for t in texts:
                # [中文] 去空格后作为去重 key
                # [EN]   Use stripped text as dedup key
                # [日本] 前後の空白を除いたテキストを重複判定キーにする
                key = t['text'].strip()
                if key and key not in seen:
                    seen.add(key)
                    all_texts.append(t)

        return all_texts
