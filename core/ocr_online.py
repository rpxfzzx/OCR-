# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 联网 OCR 引擎 / Online OCR Engine / オンライン OCR エンジン
═══════════════════════════════════════════════════════════════════════

[中文] 封装百度云 OCR API（支持中英日韩等多语言）
       免费额度：
         - 通用文字识别：1000 次/天
         - 高精度版：500 次/天
       申请地址：https://console.bce.baidu.com/ai/#/ai/ocr/overview/index

[EN]   Wraps Baidu Cloud OCR API (Chinese/English/Japanese/Korean etc.).
       Free quota:
         - General: 1000/day
         - Accurate: 500/day

[日本] 百度云 OCR API のラッパー（中英日韓などをサポート）
       無料枠：
         - 通常認識: 1000 回/日
         - 高精度版: 500 回/日
═══════════════════════════════════════════════════════════════════════
"""
import time
import base64


# [中文] HTTP 重试配置 / [EN] HTTP retry config / [日本] HTTP リトライ設定
MAX_RETRIES = 3
RETRY_BACKOFF = 2  # [中文] 重试延迟倍数 / [EN] Backoff multiplier / [日本] 待機時間の倍率


class OnlineOCR:
    """
    [中文] 联网 OCR 引擎 - 百度云 API
    [EN]   Online OCR engine - Baidu Cloud API
    [日本] オンライン OCR エンジン - 百度云 API

    [中文] 使用示例 / [EN] Usage / [日本] 使用例:
        engine = OnlineOCR('your_api_key', 'your_secret_key')
        texts = engine.recognize('path/to/image.jpg')
    """

    # ─────────────────────────────────────────────────────────────────
    # [中文] API 端点 URL / [EN] API endpoint URLs / [日本] API エンドポイント URL
    # ─────────────────────────────────────────────────────────────────
    # [中文] 获取 access_token 的 URL
    # [EN]   URL for getting access_token
    # [日本] access_token 取得用 URL
    TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"

    # [中文] 通用文字识别（速度快，精度一般）
    # [EN]   General OCR (fast, normal accuracy)
    # [日本] 通常認識（高速・標準精度）
    GENERAL_URL = "https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic"

    # [中文] 高精度版（速度慢，精度高）
    # [EN]   High accuracy version (slow, accurate)
    # [日本] 高精度版（低速・高精度）
    ACCURATE_URL = "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate_basic"

    def __init__(self, api_key='', secret_key='', accurate=False, multi_lang='CHN_ENG'):
        """
        Args:
            api_key (str):
                [中文] 百度云 API Key / [EN] Baidu API Key / [日本] 百度云 API Key
            secret_key (str):
                [中文] 百度云 Secret Key / [EN] Baidu Secret Key / [日本] 百度云 Secret Key
            accurate (bool):
                [中文] 是否使用高精度版
                [EN]   Whether to use high-accuracy version
                [日本] 高精度版を使うかどうか
            multi_lang (str):
                [中文] 语言类型: CHN_ENG / ENG / JAP / KOR
                [EN]   Language type
                [日本] 言語タイプ
        """
        self.api_key = api_key
        self.secret_key = secret_key
        self.accurate = accurate
        self.multi_lang = multi_lang

        # [中文] access_token 缓存，有效期 30 天
        # [EN]   Cached access_token, valid for 30 days
        # [日本] access_token のキャッシュ（30 日間有効）
        self.access_token = None
        self.token_expire = 0  # [中文] token 过期时间戳 / [EN] Unix timestamp / [日本] 有効期限

    def _get_token(self, log_callback=None):
        """
        [中文] 获取 access_token（带缓存） / [EN] Get access_token (with caching) / [日本] access_token を取得（キャッシュ付き）

        Returns:
            str | None:
                [中文] 成功返回 token，失败返回 None
                [EN]   Returns token on success, None on failure
                [日本] 成功時はトークン、失敗時は None
        """
        def _log(msg):
            if log_callback:
                log_callback(msg)

        # [中文] 检查缓存是否仍有效 / [EN] Check cache validity / [日本] キャッシュの有効性を確認
        if self.access_token and time.time() < self.token_expire:
            return self.access_token

        import requests

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = requests.post(
                    self.TOKEN_URL,
                    params={
                        'grant_type': 'client_credentials',
                        'client_id': self.api_key,
                        'client_secret': self.secret_key,
                    },
                    timeout=10,
                )
                data = resp.json()

                if 'access_token' in data:
                    self.access_token = data['access_token']
                    expires_in = data.get('expires_in', 2592000)
                    self.token_expire = time.time() + expires_in - 3600
                    return self.access_token

                _log(f"✗ 获取token失败 / Token request failed / トークン取得失敗: {data}")
                return None

            except Exception as e:
                if attempt < MAX_RETRIES:
                    wait = RETRY_BACKOFF ** attempt
                    _log(f"ⓘ Token请求重试 ({attempt}/{MAX_RETRIES}) / Retrying / リトライ中... 等待 {wait}s")
                    time.sleep(wait)
                else:
                    _log(f"✗ 联网失败 / Network error / ネットワークエラー: {e}")
                    return None

        return None

    def recognize(self, image_path, log_callback=None):
        """
        [中文] 识别单张图片
        [EN]   Recognize a single image
        [日本] 単一の画像を認識

        Args:
            image_path (str | Path):
                [中文] 图片路径 / [EN] Image path / [日本] 画像パス
            log_callback (callable, optional):
                [中文] 日志回调 / [EN] Logger / [日本] ログコールバック

        Returns:
            list[dict]:
                [中文] 识别结果列表 / [EN] List of results / [日本] 認識結果のリスト
        """
        def _log(msg):
            if log_callback:
                log_callback(msg)

        # [中文] 先获取 token / [EN] Get token first / [日本] 先にトークンを取得
        token = self._get_token(log_callback)
        if not token:
            return []

        import requests

        # [中文] 图片转 base64 编码 / [EN] Encode image as base64 / [日本] 画像を base64 エンコード
        try:
            with open(image_path, 'rb') as f:
                img_b64 = base64.b64encode(f.read()).decode()
        except Exception as e:
            _log(f"✗ 图片读取失败 / Image read error / 画像読込失敗: {e}")
            return []

        # ─── [中文] 根据模式选择接口 / [EN] Choose endpoint / [日本] エンドポイント選択 ───
        if self.accurate:
            url = f"{self.ACCURATE_URL}?access_token={token}"
            data = {'image': img_b64}
        else:
            url = f"{self.GENERAL_URL}?access_token={token}"
            data = {
                'image': img_b64,
                'language_type': self.multi_lang,
            }

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = requests.post(
                    url,
                    data=data,
                    headers={'Content-Type': 'application/x-www-form-urlencoded'},
                    timeout=30,
                )
                result = resp.json()

                # ─── [中文] 解析结果 / [EN] Parse result / [日本] 結果を解析 ───
                if 'words_result' in result:
                    texts = []
                    for item in result['words_result']:
                        texts.append({
                            'text': item['words'],
                            'confidence': 1.0,
                        })
                    return texts

                elif 'error_msg' in result:
                    error_code = result.get('error_code', '')
                    # [中文] 17/18/19 是 QPS 限流错误，可重试
                    # [EN]   17/18/19 are rate limit errors, retry-able
                    # [日本] 17/18/19 はレート制限エラー、リトライ可能
                    if error_code in (17, 18, 19) and attempt < MAX_RETRIES:
                        wait = RETRY_BACKOFF ** attempt
                        _log(f"ⓘ 请求限流 ({attempt}/{MAX_RETRIES}) / Rate limited / レート制限... 等待 {wait}s")
                        time.sleep(wait)
                        continue
                    _log(f"✗ API错误 / API error / API エラー: {result['error_msg']}")
                    return []

                else:
                    return []

            except Exception as e:
                if attempt < MAX_RETRIES:
                    wait = RETRY_BACKOFF ** attempt
                    _log(f"ⓘ 网络重试 ({attempt}/{MAX_RETRIES}) / Retrying / リトライ中... 等待 {wait}s")
                    time.sleep(wait)
                else:
                    _log(f"✗ 识别错误 / Recognition error / 認識エラー: {e}")
                    return []

        return []
