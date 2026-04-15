# Field Mapping

Use this reference when exported Bright Data rows do not use the exact keys expected by the reporting script.

## Preferred Normalized Fields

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

## Built-In Key Matching

The report script already tries these aliases:

- `title`: `title`, `name`, `product_title`
- `price_text`: `price`, `current_price`, `sale_price`, `item_price`
- `currency`: `currency`, `price_currency`
- `shipping`: `shipping`, `shipping_price`, `shipping_cost`
- `condition`: `condition`, `item_condition`
- `seller`: `seller`, `seller_name`, `seller_username`, `store_name`
- `item_url`: `url`, `item_url`, `product_url`, `link`
- `image_url`: `image`, `image_url`, `thumbnail`, `main_image`
- `keyword`: `keyword`, `search_keyword`, `query`
- `source`: `source`, `marketplace`, `site`

## Adjustment Rule

If the Bright Data schema changes:

1. Inspect the raw export first.
2. Extend `PREFERRED_KEYS` in `scripts/build_price_report.py`.
3. Keep raw values intact; only add new aliases or parsing rules.
4. Prefer leaving a blank normalized field over inventing values.
