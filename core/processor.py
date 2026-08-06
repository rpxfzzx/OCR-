# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 核心处理器 / Core Processor / コアプロセッサー
═══════════════════════════════════════════════════════════════════════

[中文] 业务流程的总指挥，串联整个识别-导出流程：
         配置 → 读图 → 识别（离线/联网） → 导出

[EN]   The orchestrator of the pipeline:
         Config → Load images → Recognize (offline/online) → Export

[日本] パイプラインの司令塔：
         設定 → 画像読込 → 認識（オフライン/オンライン） → エクスポート
═══════════════════════════════════════════════════════════════════════
"""
import time
from datetime import datetime

from .config import Config, LANG_PRESETS
from .paths import OUTPUT_DIR, IMAGE_DIR, get_image_files, validate_image
from .ocr_offline import OfflineOCR
from .ocr_online import OnlineOCR
from .exporter import Exporter


class OCRProcessor:
    """
    [中文] OCR 处理器，负责串联整个识别流程
    [EN]   OCR processor that orchestrates the full pipeline
    [日本] OCR プロセッサー、認識フロー全体を統括

    [中文] 使用示例 / [EN] Usage / [日本] 使用例:
        proc = OCRProcessor()
        proc.config['mode'] = 'offline'
        results = proc.process(log_callback=print)
        proc.export(results, 'xlsx')
    """

    # ─────────────────────────────────────────────────────────────────
    # [中文] 导出格式分发表 / [EN] Export format dispatcher / [日本] エクスポート形式ディスパッチャ
    # ─────────────────────────────────────────────────────────────────
    # [中文] 格式名 → 导出函数的映射，新增格式时在此登记
    # [EN]   Format name → export function mapping; register new formats here
    # [日本] 形式名 → エクスポート関数のマップ、新形式はここに登録
    EXPORT_DISPATCHER = {
        'txt':  Exporter.export_txt,
        'csv':  Exporter.export_csv,
        'xlsx': Exporter.export_xlsx,
        'xls':  Exporter.export_xls,
        'json': Exporter.export_json,
        'md':   Exporter.export_md,
    }

    # ─────────────────────────────────────────────────────────────────
    # [中文] 分轮识别时使用的语言组合
    # [EN]   Language groups used in multi-round mode
    # [日本] 分割認識時の言語グループ
    # ─────────────────────────────────────────────────────────────────
    MULTI_ROUND_GROUPS = [
        ['ch_sim', 'en'],  # [中文] 第一轮：中英 / [EN] Round 1: CN+EN / [日本] 第1回: 中英
        ['ja', 'en'],      # [中文] 第二轮：日英 / [EN] Round 2: JP+EN / [日本] 第2回: 日英
        ['ko', 'en'],      # [中文] 第三轮：韩英 / [EN] Round 3: KR+EN / [日本] 第3回: 韓英
    ]

    def __init__(self):
        """
        [中文] 初始化配置和引擎
        [EN]   Initialize config and engines
        [日本] 設定とエンジンを初期化
        """
        # [中文] 配置对象 / [EN] Config / [日本] 設定
        self.config = Config()

        # [中文] 离线引擎（延迟加载模型）
        # [EN]   Offline engine (model lazy-loaded)
        # [日本] オフラインエンジン（モデル遅延ロード）
        self.offline = OfflineOCR()

        # [中文] 联网引擎（按需创建）/ [EN] Online engine (created on demand) / [日本] 必要時に作成
        self.online = None

    # ═════════════════════════════════════════════════════════════════
    # [中文] 主处理流程 / [EN] Main processing pipeline / [日本] メイン処理フロー
    # ═════════════════════════════════════════════════════════════════
    def process(self, log_callback=None, progress_callback=None, stop_flag=None):
        """
        [中文] 批量处理 image_data/ 下的所有图片

        [EN]   Batch process all images in image_data/

        [日本] image_data/ 配下の全画像を一括処理

        Args:
            log_callback (callable, optional):
                [中文] 日志输出回调 / [EN] Log output callback / [日本] ログ出力コールバック
                [中文] 接收一个字符串参数 / [EN] Takes one str arg / [日本] 文字列 1 つを受け取る

            progress_callback (callable, optional):
                [中文] 进度回调，形参 (当前, 总数)
                [EN]   Progress callback, signature (current, total)
                [日本] 進捗コールバック、引数 (現在, 合計)

            stop_flag (callable, optional):
                [中文] 无参函数，返回 True 则中止处理
                [EN]   Zero-arg function; return True to abort
                [日本] 引数なし関数、True を返すと処理を中断

        Returns:
            list[dict]:
                [中文] 识别结果列表
                [EN]   List of recognition results
                [日本] 認識結果のリスト
        """
        # ─── [中文] 工具函数：安全调用回调 / [EN] Helpers / [日本] ヘルパー関数 ───
        def log(msg):
            if log_callback:
                log_callback(msg)

        def update_progress(cur, total):
            if progress_callback:
                progress_callback(cur, total)

        def should_stop():
            return stop_flag() if stop_flag else False

        # ─── [中文] 1. 收集图片 / [EN] Collect images / [日本] 画像収集 ───
        images = get_image_files()
        if not images:
            log(f"⚠ {IMAGE_DIR} 中没有图片 / No images found / 画像が見つかりません")
            return []

        log(f"发现 {len(images)} 张图片 / Found {len(images)} images / {len(images)} 枚の画像を検出")

        # ─── [中文] 1.5. 预验证图片 / [EN] Pre-validate images / [日本] 画像の事前検証 ───
        valid_images = []
        invalid_count = 0
        for img in images:
            is_valid, err = validate_image(img)
            if is_valid:
                valid_images.append(img)
            else:
                invalid_count += 1
                log(f"ⓘ 跳过无效图片 / Skip invalid / 無効な画像をスキップ: {img.name} - {err}")
        if invalid_count:
            log(f"ⓘ 跳过 {invalid_count} 张无效图片 / Skipped {invalid_count} invalid / {invalid_count} 枚をスキップ")
        if not valid_images:
            log(f"⚠ 无有效图片 / No valid images / 有効な画像がありません")
            return []

        images = valid_images

        # ─── [中文] 2. 初始化引擎 / [EN] Init engine / [日本] エンジン初期化 ───
        mode = self.config['mode']
        preset = self.config.get('lang_preset', '中英')
        is_multi_round = (preset == '全部-分轮')

        if mode == 'offline':
            if is_multi_round:
                # [中文] 分轮模式：每张图片会动态切换语言，此处不预加载
                # [EN]   Multi-round mode: languages switch per image, skip preload
                # [日本] 分割モード：画像ごとに言語を切り替えるため事前ロードしない
                log("ⓘ 分轮识别模式 / Multi-round mode / 分割認識モード")
            else:
                # [中文] 普通模式：预加载对应语言模型
                # [EN]   Normal mode: preload the language model
                # [日本] 通常モード：対応する言語モデルを事前ロード
                langs = LANG_PRESETS.get(preset, ['ch_sim', 'en'])
                if not self.offline.load(langs, log_callback):
                    return []
        else:  # online
            # [中文] 检查 API 配置 / [EN] Check API credentials / [日本] API 認証情報を確認
            if not self.config.get('api_key') or not self.config.get('secret_key'):
                log("✗ 请先配置百度云 API Key / Configure Baidu API Key first / 先に API Key を設定")
                return []
            # [中文] 按当前配置创建联网引擎
            # [EN]   Create online engine with current config
            # [日本] 現在の設定でオンラインエンジンを作成
            self.online = OnlineOCR(
                api_key=self.config['api_key'],
                secret_key=self.config['secret_key'],
                accurate=self.config.get('use_accurate', False),
                multi_lang=self.config.get('online_lang', 'CHN_ENG'),
            )

        # ─── [中文] 3. 逐张识别 / [EN] Recognize each image / [日本] 1 枚ずつ認識 ───
        results = []
        failed_images = []
        total = len(images)
        total_texts = 0

        for i, img_path in enumerate(images, start=1):
            # [中文] 检查是否手动停止 / [EN] Check stop flag / [日本] 停止フラグを確認
            if should_stop():
                log("⚠ 已手动停止 / Stopped manually / 手動停止")
                break

            log(f"[{i}/{total}] 识别 / Recognize / 認識 {img_path.name} ...")

            # [中文] 根据模式选择识别方法 / [EN] Dispatch by mode / [日本] モードで振り分け
            img_error = None
            texts = []
            try:
                if mode == 'offline':
                    if is_multi_round:
                        texts = self.offline.recognize_multi_round(
                            img_path,
                            self.MULTI_ROUND_GROUPS,
                            log_callback,
                            stop_flag=stop_flag,
                        )
                    else:
                        texts = self.offline.recognize(img_path, log_callback)
                else:
                    texts = self.online.recognize(img_path, log_callback)
                    time.sleep(0.1)
            except Exception as e:
                img_error = str(e)
                log(f"   ✗ 识别异常 / Error / エラー: {e}")

            if img_error:
                failed_images.append({'filename': img_path.name, 'error': img_error})

            # [中文] 收集结果 / [EN] Collect result / [日本] 結果を収集
            results.append({
                'filename': img_path.name,
                'path': str(img_path),
                'texts': texts,
                'error': img_error,
            })
            total_texts += len(texts)

            log(f"   └ 识别 {len(texts)} 行 / Got {len(texts)} lines / {len(texts)} 行取得")
            update_progress(i, total)

        # ─── [中文] 4. 输出统计摘要 / [EN] Summary / [日本] 集計 ───
        log("=" * 50)
        log(f"处理完成 / Done / 完了: {len(results)} 张 / images / 枚")
        log(f"识别文本 / Total texts / テキスト合計: {total_texts} 行 / lines / 行")
        if failed_images:
            log(f"✗ 失败 / Failed / 失敗: {len(failed_images)} 张 / images / 枚")
            for fi in failed_images:
                log(f"   - {fi['filename']}: {fi['error']}")

        return results

    # ═════════════════════════════════════════════════════════════════
    # [中文] 导出方法 / [EN] Export method / [日本] エクスポートメソッド
    # ═════════════════════════════════════════════════════════════════
    def export(self, results, fmt='xlsx'):
        """
        [中文] 导出识别结果到文件

        [EN]   Export recognition results to a file

        [日本] 認識結果をファイルにエクスポート

        Args:
            results (list[dict]):
                [中文] process() 返回的结果
                [EN]   results returned by process()
                [日本] process() から返された結果

            fmt (str):
                [中文] 格式：xlsx / xls / csv / txt
                [EN]   Format: xlsx / xls / csv / txt
                [日本] 形式：xlsx / xls / csv / txt

        Returns:
            Path | None:
                [中文] 导出文件路径，无结果时返回 None
                [EN]   Output file path; None if no results
                [日本] 出力ファイルパス、結果なしなら None
        """
        if not results:
            return None

        # [中文] 查找对应的导出函数 / [EN] Look up exporter / [日本] 対応関数を検索
        exporter = self.EXPORT_DISPATCHER.get(fmt)
        if exporter is None:
            raise ValueError(
                f"不支持的格式 / Unsupported format / 未対応形式: {fmt}"
            )

        # [中文] 带时间戳的文件名，避免覆盖
        # [EN]   Timestamped filename to prevent overwrite
        # [日本] 上書き防止のためタイムスタンプ付きファイル名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = OUTPUT_DIR / f"ocr_result_{timestamp}.{fmt}"

        # [中文] 调用对应的导出函数 / [EN] Call the exporter / [日本] エクスポート関数呼び出し
        exporter(results, output_path)
        return output_path
