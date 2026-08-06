# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 配置管理模块 / Config Management / 設定管理モジュール
═══════════════════════════════════════════════════════════════════════

[中文] 负责读写 config.json，管理所有运行时可配置的选项
[EN]   Handles reading/writing config.json and all runtime options
[日本] config.json の読み書きと実行時オプションを管理
═══════════════════════════════════════════════════════════════════════
"""
import json
from .paths import CONFIG_FILE


# ─────────────────────────────────────────────────────────────────────
# [中文] 语言预设表 / [EN] Language presets / [日本] 言語プリセット表
# ─────────────────────────────────────────────────────────────────────
# [中文] EasyOCR 技术限制：中文(ch_sim)不能与日文(ja)、韩文(ko)同时加载
#        所以提供"全部-分轮"模式，分三次识别后合并结果
# [EN]   EasyOCR limitation: Chinese (ch_sim) cannot coexist with Japanese (ja)
#        or Korean (ko). Use "全部-分轮" (All-MultiRound) to run 3 passes.
# [日本] EasyOCR の制約：中国語(ch_sim)は日本語(ja)・韓国語(ko)と同時ロード不可
#        そのため「全部-分轮」(全言語-分割) モードで 3 回実行して結果を統合
LANG_PRESETS = {
    # [中文] 显示名: EasyOCR 语言代码列表 / [EN] Display: list of lang codes / [日本] 表示名: 言語コードリスト
    '中英':        ['ch_sim', 'en'],   # [中文] 简体中文 + 英文
    '英文':        ['en'],              # [EN]   English only
    '日英':        ['ja', 'en'],        # [日本] 日本語 + 英語
    '韩英':        ['ko', 'en'],        # Korean + English
    '繁中英':       ['ch_tra', 'en'],   # Traditional Chinese + English
    '全部-分轮':    ['ch_sim', 'en', 'ja', 'ko'],  # [中文] 分三轮识别 / [EN] 3-pass mode / [日本] 3回分割認識
}


# ─────────────────────────────────────────────────────────────────────
# [中文] 百度云 OCR 支持的语言类型
# [EN]   Baidu Cloud OCR language types
# [日本] 百度云 OCR の言語タイプ
# ─────────────────────────────────────────────────────────────────────
BAIDU_LANGS = ['CHN_ENG', 'ENG', 'JAP', 'KOR']


# ─────────────────────────────────────────────────────────────────────
# [中文] 支持的导出格式 / [EN] Export formats / [日本] エクスポート形式
# ─────────────────────────────────────────────────────────────────────
EXPORT_FORMATS = ['xlsx', 'xls', 'csv', 'txt', 'json', 'md']


class Config:
    """
    [中文] 配置管理器，采用字典式访问，支持 JSON 持久化
    [EN]   Config manager with dict-like access and JSON persistence
    [日本] 辞書形式でアクセス可能な設定マネージャー、JSON で永続化
    """

    # [中文] 默认配置 / [EN] Default config / [日本] デフォルト設定
    DEFAULTS = {
        # [中文] 识别模式: offline=离线 / online=联网
        # [EN]   Recognition mode: offline or online
        # [日本] 認識モード: offline(オフライン) / online(オンライン)
        'mode': 'offline',

        # [中文] 离线模式使用的语言预设（见 LANG_PRESETS 的 key）
        # [EN]   Language preset used in offline mode (key of LANG_PRESETS)
        # [日本] オフラインモードで使う言語プリセット
        'lang_preset': '中英',

        # [中文] 联网模式使用的语言类型（百度云）
        # [EN]   Language type for online mode (Baidu Cloud)
        # [日本] オンラインモードの言語タイプ（百度云）
        'online_lang': 'CHN_ENG',

        # [中文] 是否使用百度云高精度版（更准，但免费额度更少）
        # [EN]   Whether to use Baidu's high-accuracy version (more accurate, less quota)
        # [日本] 百度云の高精度版を使うかどうか（精度高・無料枠少）
        'use_accurate': False,

        # [中文] 百度云 API 凭证 / [EN] Baidu API credentials / [日本] 百度云 API 認証情報
        'api_key': '',
        'secret_key': '',

        # [中文] 导出格式 / [EN] Export format / [日本] エクスポート形式
        'export_format': 'xlsx',
    }

    def __init__(self):
        # [中文] 先用默认值初始化 / [EN] Init with defaults / [日本] デフォルト値で初期化
        self._data = dict(self.DEFAULTS)
        # [中文] 尝试从磁盘读取 / [EN] Try loading from disk / [日本] ディスクから読み込みを試行
        self.load()

    # ─── [中文] 字典式访问 / [EN] Dict-like access / [日本] 辞書形式アクセス ───
    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value

    def get(self, key, default=None):
        return self._data.get(key, default)

    def update(self, d: dict):
        self._data.update(d)

    def to_dict(self) -> dict:
        """[中文] 返回当前配置的副本 / [EN] Return a copy / [日本] コピーを返す"""
        return dict(self._data)

    # ─── [中文] 持久化 / [EN] Persistence / [日本] 永続化 ───
    def load(self):
        """
        [中文] 从 config.json 加载配置，文件不存在或损坏时保持默认值
        [EN]   Load from config.json; keep defaults if missing or corrupted
        [日本] config.json から読み込み、ファイルが存在・破損時はデフォルトのまま
        """
        if not CONFIG_FILE.exists():
            return
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
            # [中文] 只更新已知字段，防止配置污染
            # [EN]   Only update known fields to prevent pollution
            # [日本] 既知のフィールドのみ更新して設定汚染を防ぐ
            for key in self.DEFAULTS:
                if key in loaded:
                    self._data[key] = loaded[key]
        except (json.JSONDecodeError, OSError) as e:
            print(f"[WARN] 配置文件读取失败，使用默认值 / Config load failed: {e}")

    def save(self):
        """
        [中文] 保存配置到 config.json
        [EN]   Save config to config.json
        [日本] config.json に設定を保存
        """
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            print(f"[ERROR] 配置保存失败 / Config save failed: {e}")
