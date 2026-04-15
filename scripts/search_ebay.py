#!/usr/bin/env python3
"""Create a Bright Data eBay scrape job from one or more keywords."""

from __future__ import annotations

import argparse
import json
import os
import ssl
import sys
from pathlib import Path
from urllib import error, parse, request

API_URL = "https://api.brightdata.com/datasets/v3/scrape"
DEFAULT_DATASET_ID = "gd_ltr9mjt81n0zzdk1fb"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Submit an eBay keyword scrape request to Bright Data."
    )
    parser.add_argument(
        "--keyword",
        dest="keywords",
        action="append",
        required=True,
        help="Keyword to search. Repeat for multiple keywords.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path to save the raw JSON response.",
    )
    parser.add_argument(
        "--limit-per-input",
        type=int,
        default=100,
        help="Maximum number of items to fetch per keyword. Defaults to 100.",
    )
    parser.add_argument(
        "--dataset-id",
        default=os.environ.get("BRIGHTDATA_EBAY_DATASET_ID", DEFAULT_DATASET_ID),
        help="Bright Data dataset id. Defaults to BRIGHTDATA_EBAY_DATASET_ID or the built-in eBay dataset id.",
    )
    parser.add_argument(
        "--notify",
        choices=("true", "false"),
        default="false",
        help="Bright Data notify flag.",
    )
    parser.add_argument(
        "--include-errors",
        choices=("true", "false"),
        default="true",
        help="Whether Bright Data should include item-level errors in the response.",
    )
    parser.add_argument(
        "--type",
        default="discover_new",
        help="Bright Data scrape type parameter.",
    )
    parser.add_argument(
        "--discover-by",
        default="keywords",
        help="Bright Data discover_by parameter.",
    )
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="Disable TLS certificate verification for this request.",
    )
    return parser.parse_args()


def require_token() -> str:
    token = os.environ.get("BRIGHTDATA_TOKEN")
    if not token:
        raise SystemExit("BRIGHTDATA_TOKEN is required.")
    return token


def build_payload(keywords: list[str]) -> dict[str, list[dict[str, str]]]:
    return {"input": [{"keywords": keyword} for keyword in keywords]}


def extract_snapshot_ids(payload: object) -> list[str]:
    snapshot_ids: list[str] = []

    def visit(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in {"snapshot_id", "snapshotId", "id"} and isinstance(value, str):
                    if value.startswith("s_") or value.startswith("SNAP") or "snap" in key.lower():
                        snapshot_ids.append(value)
                visit(value)
        elif isinstance(node, list):
            for item in node:
                visit(item)

    visit(payload)
    seen: set[str] = set()
    ordered: list[str] = []
    for value in snapshot_ids:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


def save_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.limit_per_input <= 0:
        raise SystemExit("--limit-per-input must be greater than 0.")
    token = require_token()
    payload = build_payload(args.keywords)
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    params = {
        "dataset_id": args.dataset_id,
        "notify": args.notify,
        "include_errors": args.include_errors,
        "type": args.type,
        "discover_by": args.discover_by,
        "limit_per_input": str(args.limit_per_input),
    }

    url = f"{API_URL}?{parse.urlencode(params)}"
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=body, headers=headers, method="POST")
    context = ssl._create_unverified_context() if args.insecure else None
    try:
        with request.urlopen(req, timeout=120, context=context) as response:
            data = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {detail}") from exc
    except error.URLError as exc:
        raise SystemExit(f"Request failed: {exc.reason}") from exc

    if args.output:
        save_json(args.output, data)

    snapshot_ids = extract_snapshot_ids(data)
    summary = {
        "keywords": args.keywords,
        "dataset_id": args.dataset_id,
        "limit_per_input": args.limit_per_input,
        "snapshot_ids": snapshot_ids,
        "saved_to": str(args.output) if args.output else None,
    }
    json.dump(summary, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
