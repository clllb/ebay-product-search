---
name: ebay-product-search
description: 通过 Bright Data 搜索和采集 eBay 商品数据。适用于用户提供关键词后，需要抓取 eBay 商品列表、导出结构化 JSON、CSV、NDJSON、JSON Lines、Markdown 摘要，或生成可视化 HTML 价格报告进行比价、监控和整理的场景。
---

# eBay 商品搜索

当用户希望按关键词采集 eBay 商品、导出结构化数据、或生成可读的价格报告时，使用这个 skill。

## 快速开始

1. 先确认用户的搜索关键词、输出目录、最终需要的产物，以及是否指定每个关键词要抓取多少条结果。
2. 在当前 shell 中设置 `BRIGHTDATA_TOKEN`。只有当账号使用了不同的数据集时，才覆盖 `BRIGHTDATA_EBAY_DATASET_ID`。
3. 运行 `scripts/search_ebay.py` 发起 Bright Data 抓取任务，并记录返回的 snapshot id。
4. 运行 `scripts/download_snapshot.py` 导出一个或多个格式：
   `json`、`csv`、`ndjson`、`jsonl`。
5. 如果用户需要更直观的结果展示，运行 `scripts/build_price_report.py` 基于导出的数据生成 HTML 价格报告。
6. 返回生成的文件，并简要说明哪些字段是直接导出的，哪些字段是归一化整理后的。

## 如何选择输出格式

- 用户要继续做程序处理时，优先用 `json`。
- 用户要在表格软件里查看或筛选时，优先用 `csv`。
- 用户要一行一条记录、便于流式处理时，用 `ndjson` 或 `jsonl`。
- Markdown 只适合做摘要说明，不适合作为原始数据的唯一交付格式。
- 用户要做价格比对、快速浏览、发给非技术同事时，生成 HTML 报告。

## 如何理解用户说的“抓多少条”

- 如果用户明确说“只要 20 条”“每个关键词抓 50 条”“先限制 30 条看看”，就把这个数字映射为 `--limit-per-input`。
- 如果用户没有指定条数，默认使用 `100`。
- 这个限制是“每个关键词”的上限，不是所有关键词合计的总数。
- 如果用户要求的条数明显不合理，先提醒再继续。

## 脚本说明

### `scripts/search_ebay.py`

按一个或多个关键词创建 Bright Data 的 eBay 搜索任务。

示例：

```bash
BRIGHTDATA_TOKEN=... python3 scripts/search_ebay.py \
  --keyword "baby toys" \
  --keyword "shirts" \
  --limit-per-input 20 \
  --output run/search-response.json
```

行为：

- 从环境变量 `BRIGHTDATA_TOKEN` 读取 API token。
- 默认使用 eBay 数据集 `gd_ltr9mjt81n0zzdk1fb`。
- 通过 `discover_by=keywords` 发起搜索。
- 支持 `--limit-per-input` 控制每个关键词最多抓取多少条结果；默认 `100`。
- 当传入 `--output` 时，保存完整的接口响应 JSON。
- 在标准输出中打印简洁摘要，并尽量提取 snapshot id。

### `scripts/download_snapshot.py`

按 snapshot id 下载 Bright Data 导出结果。

示例：

```bash
BRIGHTDATA_TOKEN=... python3 scripts/download_snapshot.py \
  --snapshot-id SNAP_ID \
  --format json \
  --format csv \
  --output-dir run/exports
```

行为：

- 支持 `json`、`csv`、`ndjson`、`jsonl`。
- 按 `<snapshot-id>.<扩展名>` 命名导出文件。
- 使用流式写入，避免一次性把大文件全部读进内存。

### `scripts/build_price_report.py`

根据已导出的结果文件生成 HTML 价格报告，并可选生成 Markdown 摘要。

示例：

```bash
python3 scripts/build_price_report.py \
  --input run/exports/SNAP_ID.json \
  --html run/reports/price-report.html \
  --lang zh-CN \
  --markdown run/reports/price-report.md
```

行为：

- 支持 JSON 数组、CSV、NDJSON、JSONL 输入。
- 对常见 eBay 字段做尽力归一化匹配，详见 `references/field_mapping.md`。
- 当能解析出数字价格时，按价格升序排序。
- 默认生成中文界面的 HTML 报告；如需英文可传 `--lang en`。
- 在 HTML 报告中展示统计信息、价格表格和商品链接。
- 只有传入 `--markdown` 时才输出 Markdown 摘要。

## 处理与报告规则

- 保留原始导出文件，不要只留下二次整理后的报告。
- 优先采用“尽力归一化”，不要轻易丢弃记录；找不到字段时保留为空。
- 同时保留原始价格文本和解析后的数值价格。
- 报告中至少应尽量包含：标题、价格、币种、运费、商品状态、卖家、商品链接、图片链接，以及关键词或来源字段。
- 如果 Bright Data 的字段结构与预期不同，先查看原始导出数据，再扩展映射规则，不要直接改坏整体流程。

## 参考资料

- 在调整字段归一化逻辑前，先看 `references/field_mapping.md`。
- 如果需要快速回顾从关键词到最终报告的完整链路，查看 `references/workflow.md`。
