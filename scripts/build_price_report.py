#!/usr/bin/env python3
"""Build an HTML price report from exported Bright Data files."""

from __future__ import annotations

import argparse
import csv
import html
import json
from pathlib import Path
from statistics import mean
from typing import Iterable

PREFERRED_KEYS = {
    "title": ["title", "name", "product_title"],
    "price_text": ["price", "current_price", "sale_price", "item_price"],
    "currency": ["currency", "price_currency"],
    "shipping": ["shipping", "shipping_price", "shipping_cost"],
    "condition": ["condition", "item_condition"],
    "seller": ["seller", "seller_name", "seller_username", "store_name"],
    "item_url": ["url", "item_url", "product_url", "link"],
    "image_url": ["image", "image_url", "thumbnail", "main_image"],
    "keyword": ["keyword", "search_keyword", "query"],
    "source": ["source", "marketplace", "site"],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate HTML and Markdown price reports.")
    parser.add_argument("--input", type=Path, required=True, help="Input export file.")
    parser.add_argument("--html", type=Path, required=True, help="Output HTML report path.")
    parser.add_argument(
        "--markdown",
        type=Path,
        help="Optional Markdown summary output path.",
    )
    parser.add_argument(
        "--title",
        default="eBay 价格报告",
        help="Report title shown in HTML and Markdown outputs.",
    )
    parser.add_argument(
        "--lang",
        choices=("zh-CN", "en"),
        default="zh-CN",
        help="UI language for the generated report. Defaults to zh-CN.",
    )
    return parser.parse_args()


def read_records(path: Path) -> list[dict[str, object]]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        text = path.read_text(encoding="utf-8")
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            rows: list[dict[str, object]] = []
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                item = json.loads(line)
                if isinstance(item, dict):
                    rows.append(item)
            if rows:
                return rows
            raise
        if isinstance(data, list):
            return [row for row in data if isinstance(row, dict)]
        if isinstance(data, dict):
            for key in ("items", "results", "data"):
                value = data.get(key)
                if isinstance(value, list):
                    return [row for row in value if isinstance(row, dict)]
            return [data]
        raise ValueError("Unsupported JSON structure.")
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    if suffix in {".ndjson", ".jsonl"}:
        rows: list[dict[str, object]] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                item = json.loads(line)
                if isinstance(item, dict):
                    rows.append(item)
        return rows
    raise ValueError(f"Unsupported input format: {suffix}")


def choose_value(record: dict[str, object], candidates: Iterable[str]) -> str:
    lowered = {str(key).lower(): value for key, value in record.items()}
    for key in candidates:
        value = lowered.get(key.lower())
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return ""


def parse_price_number(raw: str) -> float | None:
    if not raw:
        return None
    cleaned = "".join(ch for ch in raw if ch.isdigit() or ch in {".", ","})
    if not cleaned:
        return None
    if cleaned.count(",") > 0 and cleaned.count(".") == 0:
        cleaned = cleaned.replace(",", ".")
    else:
        cleaned = cleaned.replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def normalize_record(record: dict[str, object]) -> dict[str, object]:
    normalized = {
        "title": choose_value(record, PREFERRED_KEYS["title"]),
        "price_text": choose_value(record, PREFERRED_KEYS["price_text"]),
        "currency": choose_value(record, PREFERRED_KEYS["currency"]),
        "shipping": choose_value(record, PREFERRED_KEYS["shipping"]),
        "condition": choose_value(record, PREFERRED_KEYS["condition"]),
        "seller": choose_value(record, PREFERRED_KEYS["seller"]),
        "item_url": choose_value(record, PREFERRED_KEYS["item_url"]),
        "image_url": choose_value(record, PREFERRED_KEYS["image_url"]),
        "keyword": choose_value(record, PREFERRED_KEYS["keyword"]),
        "source": choose_value(record, PREFERRED_KEYS["source"]) or "eBay",
    }
    normalized["price_value"] = parse_price_number(str(normalized["price_text"]))
    return normalized


def summarize(records: list[dict[str, object]]) -> dict[str, object]:
    prices = [row["price_value"] for row in records if isinstance(row.get("price_value"), float)]
    return {
        "count": len(records),
        "priced_count": len(prices),
        "min_price": min(prices) if prices else None,
        "max_price": max(prices) if prices else None,
        "avg_price": mean(prices) if prices else None,
    }


def format_money(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:,.2f}"


def get_report_labels(lang: str) -> dict[str, object]:
    if lang == "en":
        return {
            "html_lang": "en",
            "untitled": "(untitled)",
            "eyebrow": "Marketplace Report",
            "summary": "Structured from Bright Data eBay exports. Use this report to compare current listing prices, sellers, and shipping at a glance.",
            "stats": {
                "count": "Listings",
                "priced_count": "Priced Rows",
                "min_price": "Min Price",
                "max_price": "Max Price",
                "avg_price": "Avg Price",
            },
            "headers": {
                "image": "Image",
                "title": "Title",
                "price_text": "Price",
                "currency": "Currency",
                "price_value": "Parsed Price",
                "shipping": "Shipping",
                "condition": "Condition",
                "seller": "Seller",
                "keyword": "Keyword",
            },
            "markdown": {
                "count": "Listings",
                "priced_count": "Priced rows",
                "min_price": "Min price",
                "max_price": "Max price",
                "avg_price": "Avg price",
                "header": "| Title | Price | Currency | Shipping | Condition | Seller | Keyword | URL |",
            },
        }
    return {
        "html_lang": "zh-CN",
        "untitled": "（未命名商品）",
        "eyebrow": "电商价格报告",
        "summary": "本报告基于 Bright Data 导出的 eBay 数据生成，可快速对比当前商品价格、卖家信息与运费情况。",
        "stats": {
            "count": "商品数",
            "priced_count": "可解析价格数",
            "min_price": "最低价",
            "max_price": "最高价",
            "avg_price": "平均价",
        },
        "headers": {
            "image": "图片",
            "title": "标题",
            "price_text": "价格",
            "currency": "币种",
            "price_value": "解析价格",
            "shipping": "运费",
            "condition": "商品状态",
            "seller": "卖家",
            "keyword": "关键词",
        },
        "markdown": {
            "count": "商品数",
            "priced_count": "可解析价格数",
            "min_price": "最低价",
            "max_price": "最高价",
            "avg_price": "平均价",
            "header": "| 标题 | 价格 | 币种 | 运费 | 商品状态 | 卖家 | 关键词 | 链接 |",
        },
    }


def render_html_report(
    title: str,
    summary: dict[str, object],
    records: list[dict[str, object]],
    lang: str,
) -> str:
    labels = get_report_labels(lang)
    stats = labels["stats"]
    headers = labels["headers"]
    row_html = []
    for row in records:
        title_cell = html.escape(str(row["title"] or labels["untitled"]))
        url = str(row["item_url"] or "").strip()
        title_markup = title_cell
        if url:
            title_markup = f'<a href="{html.escape(url)}" target="_blank" rel="noreferrer">{title_cell}</a>'
        image_url = str(row["image_url"] or "").strip()
        image_markup = "-"
        if image_url:
            image_markup = f'<img src="{html.escape(image_url)}" alt="{title_cell}" loading="lazy">'
        row_html.append(
            "<tr>"
            f"<td>{image_markup}</td>"
            f"<td>{title_markup}</td>"
            f"<td>{html.escape(str(row['price_text'] or '-'))}</td>"
            f"<td>{html.escape(str(row['currency'] or '-'))}</td>"
            f"<td>{format_money(row['price_value'])}</td>"
            f"<td>{html.escape(str(row['shipping'] or '-'))}</td>"
            f"<td>{html.escape(str(row['condition'] or '-'))}</td>"
            f"<td>{html.escape(str(row['seller'] or '-'))}</td>"
            f"<td>{html.escape(str(row['keyword'] or '-'))}</td>"
            "</tr>"
        )

    return f"""<!doctype html>
<html lang="{labels["html_lang"]}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f5f1e8;
      --panel: #fffdf9;
      --ink: #1d1b18;
      --muted: #6a6257;
      --line: #dfd6ca;
      --accent: #0a7a5a;
      --accent-soft: #dff2eb;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Iowan Old Style", "Palatino Linotype", serif;
      background:
        radial-gradient(circle at top left, #fff9ef, transparent 32%),
        linear-gradient(180deg, #f8f2e6 0%, var(--bg) 100%);
      color: var(--ink);
    }}
    main {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 32px 20px 56px;
    }}
    .hero {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 28px;
      box-shadow: 0 20px 60px rgba(29, 27, 24, 0.08);
    }}
    .eyebrow {{
      display: inline-block;
      padding: 6px 10px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      font: 600 12px/1.2 system-ui, sans-serif;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    h1 {{
      margin: 14px 0 10px;
      font-size: clamp(32px, 5vw, 54px);
      line-height: 1;
    }}
    p {{
      color: var(--muted);
      font-size: 18px;
      line-height: 1.6;
    }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 14px;
      margin-top: 24px;
    }}
    .stat {{
      padding: 18px;
      border-radius: 18px;
      background: #fcfaf6;
      border: 1px solid var(--line);
    }}
    .stat strong {{
      display: block;
      margin-top: 8px;
      font-size: 28px;
    }}
    .table-wrap {{
      margin-top: 24px;
      overflow-x: auto;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 20px 60px rgba(29, 27, 24, 0.08);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      min-width: 980px;
    }}
    th, td {{
      padding: 14px 16px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      vertical-align: top;
      font-size: 14px;
    }}
    th {{
      position: sticky;
      top: 0;
      background: #fbf6ee;
      font: 600 13px/1.3 system-ui, sans-serif;
      letter-spacing: 0.03em;
      color: var(--muted);
    }}
    td img {{
      width: 72px;
      height: 72px;
      border-radius: 14px;
      object-fit: cover;
      background: #efe7da;
    }}
    a {{
      color: #0b5f94;
      text-decoration: none;
    }}
    a:hover {{
      text-decoration: underline;
    }}
    @media (max-width: 720px) {{
      main {{ padding: 20px 14px 40px; }}
      .hero, .table-wrap {{ border-radius: 18px; }}
      p {{ font-size: 16px; }}
    }}
  </style>
</head>
<body>
  <main>
    <section class="hero">
      <span class="eyebrow">{labels["eyebrow"]}</span>
      <h1>{html.escape(title)}</h1>
      <p>{labels["summary"]}</p>
      <div class="stats">
        <div class="stat">{stats["count"]}<strong>{summary["count"]}</strong></div>
        <div class="stat">{stats["priced_count"]}<strong>{summary["priced_count"]}</strong></div>
        <div class="stat">{stats["min_price"]}<strong>{format_money(summary["min_price"])}</strong></div>
        <div class="stat">{stats["max_price"]}<strong>{format_money(summary["max_price"])}</strong></div>
        <div class="stat">{stats["avg_price"]}<strong>{format_money(summary["avg_price"])}</strong></div>
      </div>
    </section>
    <section class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{headers["image"]}</th>
            <th>{headers["title"]}</th>
            <th>{headers["price_text"]}</th>
            <th>{headers["currency"]}</th>
            <th>{headers["price_value"]}</th>
            <th>{headers["shipping"]}</th>
            <th>{headers["condition"]}</th>
            <th>{headers["seller"]}</th>
            <th>{headers["keyword"]}</th>
          </tr>
        </thead>
        <tbody>
          {''.join(row_html)}
        </tbody>
      </table>
    </section>
  </main>
</body>
</html>
"""


def render_markdown_report(
    title: str,
    summary: dict[str, object],
    records: list[dict[str, object]],
    lang: str,
) -> str:
    labels = get_report_labels(lang)["markdown"]
    lines = [
        f"# {title}",
        "",
        f"- {labels['count']}: {summary['count']}",
        f"- {labels['priced_count']}: {summary['priced_count']}",
        f"- {labels['min_price']}: {format_money(summary['min_price'])}",
        f"- {labels['max_price']}: {format_money(summary['max_price'])}",
        f"- {labels['avg_price']}: {format_money(summary['avg_price'])}",
        "",
        labels["header"],
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in records:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["title"] or "-").replace("|", "\\|"),
                    str(row["price_text"] or "-").replace("|", "\\|"),
                    str(row["currency"] or "-").replace("|", "\\|"),
                    str(row["shipping"] or "-").replace("|", "\\|"),
                    str(row["condition"] or "-").replace("|", "\\|"),
                    str(row["seller"] or "-").replace("|", "\\|"),
                    str(row["keyword"] or "-").replace("|", "\\|"),
                    str(row["item_url"] or "-").replace("|", "\\|"),
                ]
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> int:
    args = parse_args()
    raw_records = read_records(args.input)
    records = [normalize_record(row) for row in raw_records]
    records.sort(key=lambda row: (row["price_value"] is None, row["price_value"] or float("inf")))
    summary = summarize(records)

    write_text(args.html, render_html_report(args.title, summary, records, args.lang))
    if args.markdown:
        write_text(args.markdown, render_markdown_report(args.title, summary, records, args.lang))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
