# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 导出模块 / Exporter / エクスポートモジュール
═══════════════════════════════════════════════════════════════════════

[中文] 把识别结果导出为不同格式：xlsx / xls / csv / txt

[EN]   Export recognition results to different formats:
       xlsx / xls / csv / txt

[日本] 認識結果を以下の形式でエクスポート：
       xlsx / xls / csv / txt

[中文] 如需添加新格式（如 JSON、Markdown），只需：
         1) 在本文件添加 export_xxx 静态方法
         2) 在 processor.py 的 export() 方法的 dispatcher 中注册
         3) 在 config.py 的 EXPORT_FORMATS 中添加扩展名

[EN]   To add a new format (e.g. JSON, Markdown):
         1) Add an export_xxx static method here
         2) Register it in processor.py's export() dispatcher
         3) Add the extension to EXPORT_FORMATS in config.py

[日本] 新しい形式（JSON、Markdown など）を追加するには：
         1) このファイルに export_xxx 静的メソッドを追加
         2) processor.py の export() ディスパッチャーに登録
         3) config.py の EXPORT_FORMATS に拡張子を追加
═══════════════════════════════════════════════════════════════════════
"""
import csv
import json


# ─────────────────────────────────────────────────────────────────────
# [中文] 公共列名 / [EN] Shared column headers / [日本] 共通カラム名
# ─────────────────────────────────────────────────────────────────────
HEADERS = ['文件名', '序号', '识别文本', '置信度']
# [中文] Filename / Index / RecognizedText / Confidence
# [日本] ファイル名 / 番号 / 認識テキスト / 信頼度

XLS_MAX_ROWS = 65536  # [中文] xls 格式的最大行数限制 / [EN] Max rows for xls / [日本] xls 形式の最大行数


class Exporter:
    """
    [中文] 导出器，所有方法均为静态方法
    [EN]   Exporter with static methods
    [日本] エクスポートクラス、すべて静的メソッド

    [中文] 统一输入格式 `results` / [EN] Unified input format / [日本] 入力形式統一:
        results = [
            {
                'filename': 'image1.jpg',
                'path': '/absolute/path/image1.jpg',
                'texts': [
                    {'text': '识别的文字', 'confidence': 0.95},
                    ...
                ]
            },
            ...
        ]
    """

    # ─────────────────────────────────────────────────────────────────
    # [中文] TXT 导出 / [EN] TXT export / [日本] TXT エクスポート
    # ─────────────────────────────────────────────────────────────────
    @staticmethod
    def export_txt(results, output_path):
        """
        [中文] 导出为纯文本，每张图之间用分隔符隔开
        [EN]   Export as plain text, images separated by a delimiter
        [日本] プレーンテキストでエクスポート、画像間は区切り線で分離
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            for item in results:
                # [中文] 文件名作为分隔标题 / [EN] Filename as section title / [日本] ファイル名をタイトル
                f.write(f"===== {item['filename']} =====\n")
                # [中文] 逐行写入识别文本 / [EN] Write each line / [日本] 各行を書き込み
                for line in item['texts']:
                    f.write(line['text'] + '\n')
                f.write('\n')  # [中文] 图片之间空行 / [EN] Blank line between images
        return output_path

    # ─────────────────────────────────────────────────────────────────
    # [中文] CSV 导出 / [EN] CSV export / [日本] CSV エクスポート
    # ─────────────────────────────────────────────────────────────────
    @staticmethod
    def export_csv(results, output_path):
        """
        [中文] 导出为 CSV
               注意：使用 utf-8-sig 编码（带 BOM），确保 Excel 打开时不乱码
        [EN]   Export as CSV.
               Note: utf-8-sig encoding (with BOM) to avoid garbled text in Excel.
        [日本] CSV としてエクスポート。
               注：Excel で文字化けしないよう utf-8-sig（BOM 付き）でエンコード。
        """
        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            # [中文] 写入表头 / [EN] Write headers / [日本] ヘッダーを書き込み
            writer.writerow(HEADERS)
            # [中文] 写入每行数据 / [EN] Write each data row / [日本] 各行のデータを書き込み
            for item in results:
                for idx, line in enumerate(item['texts'], start=1):
                    writer.writerow([
                        item['filename'],
                        idx,
                        line['text'],
                        line['confidence'],
                    ])
        return output_path

    # ─────────────────────────────────────────────────────────────────
    # [中文] XLSX 导出（现代 Excel 格式）
    # [EN]   XLSX export (modern Excel format)
    # [日本] XLSX エクスポート（新しい Excel 形式）
    # ─────────────────────────────────────────────────────────────────
    @staticmethod
    def export_xlsx(results, output_path):
        """
        [中文] 导出为 xlsx，生成两个工作表：
                 - Sheet1 "识别明细"：每行一条文字
                 - Sheet2 "按图汇总"：按图片聚合全部文本

        [EN]   Export as xlsx with two sheets:
                 - Sheet1 "Detail": one row per recognized line
                 - Sheet2 "Summary": text aggregated per image

        [日本] xlsx としてエクスポート。2 つのワークシートを生成：
                 - Sheet1「認識明細」：1 行 1 テキスト
                 - Sheet2「画像別集計」：画像ごとに全テキストを統合
        """
        try:
            # [中文] 延迟导入，避免未安装时崩溃整个程序
            # [EN]   Lazy import to avoid crashing if not installed
            # [日本] 未インストール時のクラッシュ回避のため遅延インポート
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
        except ImportError:
            raise ImportError(
                "请先安装 openpyxl / Please install openpyxl first / "
                "openpyxl をインストールしてください: pip install openpyxl"
            )

        wb = Workbook()

        # ─── [中文] Sheet 1: 识别明细 / [EN] Sheet 1: Detail / [日本] Sheet 1: 明細 ───
        ws = wb.active
        ws.title = "识别明细"
        ws.append(HEADERS)

        # [中文] 统一的表头样式 / [EN] Shared header style / [日本] ヘッダースタイル共通
        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        header_align = Alignment(horizontal='center', vertical='center')

        def apply_header_style(row):
            """[中文] 应用表头样式 / [EN] Apply header style / [日本] ヘッダースタイル適用"""
            for cell in row:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align

        apply_header_style(ws[1])

        # [中文] 写入数据行 / [EN] Write data rows / [日本] データ行を書き込み
        for item in results:
            for idx, line in enumerate(item['texts'], start=1):
                ws.append([item['filename'], idx, line['text'], line['confidence']])

        # [中文] 设置列宽 / [EN] Set column widths / [日本] 列幅を設定
        ws.column_dimensions['A'].width = 30   # [中文] 文件名
        ws.column_dimensions['B'].width = 8    # [中文] 序号
        ws.column_dimensions['C'].width = 60   # [中文] 识别文本
        ws.column_dimensions['D'].width = 10   # [中文] 置信度

        # [中文] 冻结首行（便于滚动查看）/ [EN] Freeze header / [日本] 先頭行を固定
        ws.freeze_panes = 'A2'

        # ─── [中文] Sheet 2: 按图汇总 / [EN] Sheet 2: Summary / [日本] Sheet 2: 集計 ───
        ws2 = wb.create_sheet('按图汇总')
        ws2.append(['文件名', '识别行数', '合并文本'])
        apply_header_style(ws2[1])

        for item in results:
            # [中文] 把所有文本用换行符连接起来
            # [EN]   Join all texts with newlines
            # [日本] すべてのテキストを改行で結合
            merged = '\n'.join(t['text'] for t in item['texts'])
            ws2.append([item['filename'], len(item['texts']), merged])

        ws2.column_dimensions['A'].width = 30
        ws2.column_dimensions['B'].width = 10
        ws2.column_dimensions['C'].width = 80

        # [中文] 合并文本列启用自动换行 / [EN] Wrap text / [日本] 自動折り返し
        for row in ws2.iter_rows(min_row=2):
            row[2].alignment = Alignment(wrap_text=True, vertical='top')

        wb.save(output_path)
        return output_path

    # ─────────────────────────────────────────────────────────────────
    # [中文] XLS 导出（老版 Excel 格式）
    # [EN]   XLS export (legacy Excel format)
    # [日本] XLS エクスポート（旧 Excel 形式）
    # ─────────────────────────────────────────────────────────────────
    @staticmethod
    def export_xls(results, output_path):
        """
        [中文] 导出为 xls（兼容 Office 2003）
               注意：xls 单表最多 65536 行，超出会失败
        [EN]   Export as xls (compatible with Office 2003).
               Note: xls is limited to 65536 rows per sheet.
        [日本] xls としてエクスポート（Office 2003 互換）。
               注：xls は 1 シートあたり最大 65536 行。
        """
        try:
            import xlwt
        except ImportError:
            raise ImportError(
                "请先安装 xlwt / Please install xlwt first / "
                "xlwt をインストールしてください: pip install xlwt"
            )

        wb = xlwt.Workbook(encoding='utf-8')
        ws = wb.add_sheet('识别明细')

        # [中文] 计算总行数并检查限制 / [EN] Count rows and check limit / [日本] 行数を計算して制限チェック
        total_rows = sum(len(item['texts']) for item in results)
        if total_rows > XLS_MAX_ROWS:
            raise ValueError(
                f"数据行数 {total_rows} 超过 xls 上限 {XLS_MAX_ROWS} / "
                f"Row count exceeds xls limit / 行数が制限を超過。"
                f"请使用 xlsx 格式 / Use xlsx format / xlsx 形式を使用してください"
            )

        # [中文] 表头样式（xlwt 语法）/ [EN] Header style / [日本] ヘッダースタイル
        header_style = xlwt.easyxf(
            'font: bold on, color white; '
            'pattern: pattern solid, fore_color ocean_blue; '
            'align: horiz center'
        )

        # [中文] 写入表头 / [EN] Write headers / [日本] ヘッダー書き込み
        for col, h in enumerate(HEADERS):
            ws.write(0, col, h, header_style)

        # [中文] 写入数据 / [EN] Write data / [日本] データ書き込み
        row_idx = 1
        for item in results:
            for idx, line in enumerate(item['texts'], start=1):
                ws.write(row_idx, 0, item['filename'])
                ws.write(row_idx, 1, idx)
                ws.write(row_idx, 2, line['text'])
                ws.write(row_idx, 3, line['confidence'])
                row_idx += 1

        # [中文] 设置列宽 / [EN] Set column widths / [日本] 列幅設定
        # [中文] xlwt 的单位是 1/256 字符宽度
        # [EN]   xlwt unit is 1/256 of a character width
        # [日本] xlwt の単位は文字幅の 1/256
        ws.col(0).width = 30 * 256
        ws.col(1).width = 8 * 256
        ws.col(2).width = 60 * 256
        ws.col(3).width = 10 * 256

        wb.save(str(output_path))
        return output_path

    # ─────────────────────────────────────────────────────────────────
    # [中文] JSON 导出 / [EN] JSON export / [日本] JSON エクスポート
    # ─────────────────────────────────────────────────────────────────
    @staticmethod
    def export_json(results, output_path):
        """
        [中文] 导出为 JSON 格式，保留完整结构和置信度
        [EN]   Export as JSON, preserving full structure and confidence
        [日本] JSON 形式でエクスポート。完全な構造と信頼度を保持
        """
        output = []
        for item in results:
            output.append({
                'filename': item['filename'],
                'path': item.get('path', ''),
                'error': item.get('error'),
                'texts': item['texts'],
                'text_count': len(item['texts']),
            })

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        return output_path

    # ─────────────────────────────────────────────────────────────────
    # [中文] Markdown 导出 / [EN] Markdown export / [日本] Markdown エクスポート
    # ─────────────────────────────────────────────────────────────────
    @staticmethod
    def export_md(results, output_path):
        """
        [中文] 导出为 Markdown 格式，适合查看和分享
        [EN]   Export as Markdown, suitable for viewing and sharing
        [日本] Markdown 形式でエクスポート。閲覧・共有に最適
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("# OCR 识别结果 / OCR Results / OCR 認識結果\n\n")

            # [中文] 统计摘要
            total_texts = sum(len(item['texts']) for item in results)
            failed = sum(1 for item in results if item.get('error'))
            f.write(f"- 图片数 / Images / 画像数: {len(results)}\n")
            f.write(f"- 识别文本 / Total texts / テキスト合計: {total_texts}\n")
            if failed:
                f.write(f"- 失败 / Failed / 失敗: {failed}\n")
            f.write("\n---\n\n")

            for item in results:
                f.write(f"## {item['filename']}\n\n")
                if item.get('error'):
                    f.write(f"> **错误 / Error / エラー**: {item['error']}\n\n")
                if item['texts']:
                    f.write("| # | 识别文本 / Text / テキスト | 置信度 / Confidence / 信頼度 |\n")
                    f.write("|---|---------------------------|------------------------------|\n")
                    for idx, t in enumerate(item['texts'], start=1):
                        conf = t.get('confidence', 1.0)
                        f.write(f"| {idx} | {t['text']} | {conf:.3f} |\n")
                else:
                    f.write("*(无识别结果 / No text / テキストなし)*\n")
                f.write("\n")
        return output_path
