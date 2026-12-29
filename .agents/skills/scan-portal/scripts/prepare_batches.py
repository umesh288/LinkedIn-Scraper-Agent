#!/usr/bin/env python3
"""Inspect, normalize, deduplicate, and batch raw_jobs.json for screening."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Normalize, deduplicate, and split raw_jobs.json into batches."
    )
    parser.add_argument(
        "--input",
        default="raw_jobs.json",
        help="Input JSON file from the scraper (default: raw_jobs.json).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=15,
        help="Number of jobs per batch file (default: 15).",
    )
    parser.add_argument(
        "--prefix",
        default="_batch_",
        help="Filename prefix for batch JSON files (default: _batch_).",
    )
    return parser.parse_args()


def first_non_empty(item: dict, keys: tuple[str, ...]) -> str:
    for key in keys:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)

    if not input_path.exists() or input_path.stat().st_size == 0:
        print(f"Error: {input_path} is missing or empty.", file=sys.stderr)
        return 1
    if args.batch_size <= 0:
        print("Error: --batch-size must be a positive integer.", file=sys.stderr)
        return 1

    raw = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        print(f"Error: {input_path} must contain a JSON list.", file=sys.stderr)
        return 1

    key_counts: Counter[str] = Counter()
    seen_urls: set[str] = set()
    deduped: list[dict[str, str]] = []
    dups = 0
    no_url = 0
    empty_desc = 0

    for item in raw:
        if not isinstance(item, dict):
            continue
        key_counts.update(item.keys())

        url = first_non_empty(item, ("jobUrl", "link", "url")).strip()
        if not url:
            no_url += 1
        elif url in seen_urls:
            dups += 1
            continue
        else:
            seen_urls.add(url)

        desc = first_non_empty(item, ("descriptionText", "description"))
        if not desc.strip():
            empty_desc += 1

        record = {
            "title": first_non_empty(item, ("title", "jobTitle")),
            "company": first_non_empty(item, ("companyName", "company")),
            "location": first_non_empty(item, ("location", "formattedLocation")),
            "description": desc,
            "url": url,
        }
        if item.get("id") is not None:
            record["id"] = str(item["id"])
        deduped.append(record)

    for stale in Path(".").glob(f"{args.prefix}*.json"):
        stale.unlink()

    num_batches = math.ceil(len(deduped) / args.batch_size) if deduped else 0
    batch_sizes: list[int] = []
    for i in range(num_batches):
        chunk = deduped[i * args.batch_size : (i + 1) * args.batch_size]
        out_path = Path(f"{args.prefix}{i}.json")
        out_path.write_text(
            json.dumps(chunk, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        batch_sizes.append(len(chunk))

    print(f"Total raw records: {len(raw)}")
    print(f"Keys found: {dict(key_counts)}")
    print(f"Duplicates removed: {dups}")
    print(f"Records without URL: {no_url}")
    print(f"Total deduplicated jobs: {len(deduped)}")
    print(f"Empty descriptions: {empty_desc}")
    if deduped and empty_desc == len(deduped):
        print(
            "Warning: All descriptions are empty — scrapeJobDetails was likely disabled.",
            file=sys.stderr,
        )
    print(
        f"Created {num_batches} batches "
        f"({args.prefix}0.json to {args.prefix}{max(num_batches - 1, 0)}.json)"
    )
    print(f"Batch sizes: {batch_sizes}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
