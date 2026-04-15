# ebay-product-search

一个可直接放进 Codex / OpenAI Codex CLI 的 `ebay-product-search` skill，用于通过 Bright Data 的 Web Scraper / Dataset API 按关键词采集 eBay 商品数据，并导出结构化文件或生成可读的价格报告。

## 功能特性

- 按一个或多个关键词发起 eBay 商品搜索任务
- 支持限制每个关键词的抓取条数
- 下载 Bright Data snapshot 导出结果
- 支持导出 `json`、`csv`、`ndjson`、`jsonl`
- 将导出数据整理为 HTML 价格报告
- 可选生成 Markdown 摘要
- 内置常见 eBay 字段归一化映射，便于后续分析
- 所有脚本仅依赖 Python 标准库

## 适用场景

- 想快速拉取 eBay 某类商品的价格列表
- 需要把 Bright Data 的 snapshot 下载为表格或 JSON
- 想给同事或客户输出一份可直接浏览的价格报告
- 想把这套流程封装成 Codex skill 反复使用

## 仓库结构

```text
.
├── SKILL.md
├── agents/
│   └── openai.yaml
├── assets/
│   └── sample-price-report.html
├── references/
│   ├── field_mapping.md
│   └── workflow.md
├── scripts/
│   ├── build_price_report.py
│   ├── download_snapshot.py
│   └── search_ebay.py
└── README.md
```

## 环境要求

- Python 3.9+
- Bright Data 账号
- 可用的 `BRIGHTDATA_TOKEN`

默认使用的 eBay 数据集 ID：

```text
gd_ltr9mjt81n0zzdk1fb
```

如果你的账号使用了其他数据集，可以通过环境变量覆盖：

```bash
export BRIGHTDATA_EBAY_DATASET_ID="your_dataset_id"
```

## 快速开始

先设置 token：

```bash
export BRIGHTDATA_TOKEN="your_bright_data_token"
```

### 1）发起 eBay 搜索

```bash
python3 scripts/search_ebay.py \
  --keyword "baby toys" \
  --keyword "wooden toys" \
  --limit-per-input 20 \
  --output run/search-response.json
```

成功后，脚本会输出一个简洁 JSON 摘要，并尽量提取 `snapshot_ids`。

### 2）下载 snapshot 导出结果

```bash
python3 scripts/download_snapshot.py \
  --snapshot-id SNAPSHOT_ID \
  --format json \
  --format csv \
  --output-dir run/exports
```

输出示例：

```text
run/exports/SNAPSHOT_ID.json
run/exports/SNAPSHOT_ID.csv
```

### 3）生成 HTML 价格报告

```bash
python3 scripts/build_price_report.py \
  --input run/exports/SNAPSHOT_ID.json \
  --html run/reports/price-report.html \
  --markdown run/reports/price-report.md \
  --title "eBay Price Report - baby toys" \
  --lang zh-CN
```

生成结果：

- `run/reports/price-report.html`
- `run/reports/price-report.md`（可选）

## 各脚本说明

### `scripts/search_ebay.py`

用于向 Bright Data 提交 eBay 关键词搜索任务。

常用参数：

- `--keyword`：关键词，可重复传入多个
- `--limit-per-input`：每个关键词最多抓取多少条，默认 `100`
- `--output`：保存原始接口响应 JSON
- `--dataset-id`：覆盖默认数据集 ID
- `--notify`：Bright Data 的 notify 参数
- `--include-errors`：是否包含 item 级错误
- `--insecure`：关闭 TLS 证书校验（仅在必要时使用）

### `scripts/download_snapshot.py`

用于下载 Bright Data snapshot。

常用参数：

- `--snapshot-id`：要下载的 snapshot id
- `--format`：导出格式，可重复传入多个
- `--output-dir`：导出目录
- `--insecure`：关闭 TLS 证书校验（仅在必要时使用）

支持格式：

- `json`
- `csv`
- `ndjson`
- `jsonl`

### `scripts/build_price_report.py`

用于把导出的原始数据生成更易读的价格报告。

特点：

- 支持输入 `json`、`csv`、`ndjson`、`jsonl`
- 对常见字段做归一化映射
- 保留原始价格文本和解析后的数值价格
- 可按 `zh-CN` / `en` 生成界面
- 当可解析出价格时，会按价格升序展示

## 在 Codex 中作为 Skill 使用

如果你要把它作为本地 skill 使用，可放到：

```bash
~/.codex/skills/ebay-product-search
```

然后在 Codex 中直接使用类似提示：

```text
Use $ebay-product-search to search eBay by keyword, export structured results, and build an HTML price report.
```

skill 元信息位于：

- `SKILL.md`
- `agents/openai.yaml`

## 字段归一化

价格报告脚本会优先匹配这些逻辑字段：

- `title`
- `price_text`
- `currency`
- `shipping`
- `condition`
- `seller`
- `item_url`
- `image_url`
- `keyword`
- `source`

具体映射规则见：

- `references/field_mapping.md`

完整工作流说明见：

- `references/workflow.md`

## 示例产物

- 示例 HTML 报告：`assets/sample-price-report.html`

## 推荐交付方式

在实际项目中，建议每次运行都单独放在一个目录下，例如：

```text
run/
├── search-response.json
├── exports/
│   ├── SNAPSHOT_ID.json
│   └── SNAPSHOT_ID.csv
└── reports/
    ├── price-report.html
    └── price-report.md
```

这样更方便审计 snapshot、复查字段映射，以及保留原始导出数据。

## License

MIT
