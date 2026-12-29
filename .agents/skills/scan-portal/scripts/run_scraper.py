#!/usr/bin/env python3
"""Execute main1.ipynb to scrape fresh LinkedIn jobs into raw_jobs.json.

Prefers `python -m jupyter nbconvert --to notebook --execute --inplace` when
nbconvert is installed in the current Python environment so notebook outputs
stay up to date. Otherwise falls back to executing the notebook's code cells
directly using the resolved notebook path (so python-dotenv finds .env).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run main1.ipynb scraper.")
    parser.add_argument(
        "--notebook",
        default="main1.ipynb",
        help="Path to the scraper notebook (default: main1.ipynb).",
    )
    parser.add_argument(
        "--output",
        default="raw_jobs.json",
        help="Expected output JSON file (default: raw_jobs.json).",
    )
    parser.add_argument(
        "--no-nbconvert",
        action="store_true",
        help="Skip nbconvert and execute notebook code cells directly.",
    )
    return parser.parse_args()


def run_via_nbconvert(nb_path: Path) -> None:
    cmd = [
        sys.executable,
        "-m",
        "jupyter",
        "nbconvert",
        "--to",
        "notebook",
        "--execute",
        "--inplace",
        str(nb_path),
    ]
    print(f"Execution mode: nbconvert ({' '.join(cmd)})")
    subprocess.run(cmd, check=True)


def run_cells_directly(nb_path: Path) -> None:
    print(f"Execution mode: direct cell execution ({nb_path})")
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    for idx, cell in enumerate(nb.get("cells", [])):
        if cell.get("cell_type") == "code":
            source = "".join(cell.get("source", []))
            if not source.strip():
                continue
            code = compile(source, str(nb_path), "exec")
            exec(code, {"__name__": "__main__"})
            print(f"Executed code cell {idx} from {nb_path.name}")


def verify_output(output_path: Path) -> int:
    if not output_path.exists():
        raise FileNotFoundError(f"Expected output file not found: {output_path}")
    if output_path.stat().st_size == 0:
        raise ValueError(f"Output file is empty: {output_path}")

    data = json.loads(output_path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or len(data) == 0:
        raise ValueError(
            f"Output file must contain a non-empty JSON list: {output_path}"
        )

    print(
        f"Verified {output_path}: {len(data)} jobs "
        f"({output_path.stat().st_size} bytes)"
    )
    return len(data)


def main() -> int:
    args = parse_args()
    nb_path = Path(args.notebook).resolve()
    output_path = Path(args.output).resolve()

    if not nb_path.exists():
        print(f"Error: notebook not found: {nb_path}", file=sys.stderr)
        return 1

    has_nbconvert = (
        not args.no_nbconvert
        and importlib.util.find_spec("nbconvert") is not None
        and importlib.util.find_spec("jupyter") is not None
    )

    try:
        if has_nbconvert:
            run_via_nbconvert(nb_path)
        else:
            run_cells_directly(nb_path)
        verify_output(output_path)
    except Exception as exc:
        print(f"Scraper failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
