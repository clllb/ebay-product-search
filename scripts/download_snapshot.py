#!/usr/bin/env python3
"""Download Bright Data snapshots in one or more formats."""

from __future__ import annotations

import argparse
import os
import ssl
from pathlib import Path
from urllib import error, parse, request

BASE_URL = "https://api.brightdata.com/datasets/v3/snapshot"
EXTENSIONS = {
    "json": "json",
    "csv": "csv",
    "ndjson": "ndjson",
    "jsonl": "jsonl",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download a Bright Data snapshot in structured formats."
    )
    parser.add_argument("--snapshot-id", required=True, help="Bright Data snapshot id.")
    parser.add_argument(
        "--format",
        dest="formats",
        action="append",
        choices=sorted(EXTENSIONS),
        required=True,
        help="Output format to download. Repeat to fetch multiple formats.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="Directory for downloaded files.",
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


def download_file(
    token: str,
    snapshot_id: str,
    fmt: str,
    output_dir: Path,
    insecure: bool = False,
) -> Path:
    params = {}
    if fmt != "json":
        params["format"] = fmt
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{snapshot_id}.{EXTENSIONS[fmt]}"
    headers = {"Authorization": f"Bearer {token}"}

    query = parse.urlencode(params)
    url = f"{BASE_URL}/{snapshot_id}"
    if query:
        url = f"{url}?{query}"
    req = request.Request(url, headers=headers, method="GET")

    try:
        with request.urlopen(
            req,
            timeout=120,
            context=ssl._create_unverified_context() if insecure else None,
        ) as response:
            with output_path.open("wb") as handle:
                while True:
                    chunk = response.read(8192)
                    if not chunk:
                        break
                    handle.write(chunk)
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {detail}") from exc
    except error.URLError as exc:
        raise SystemExit(f"Request failed: {exc.reason}") from exc
    return output_path


def main() -> int:
    args = parse_args()
    token = require_token()
    for fmt in args.formats:
        output_path = download_file(
            token, args.snapshot_id, fmt, args.output_dir, args.insecure
        )
        print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
