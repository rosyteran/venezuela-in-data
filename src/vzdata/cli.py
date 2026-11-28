"""Command line: `uv run vzdata fetch | build | all`."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from .charts import render_all
from .fetch import fetch_all
from .transform import build_all

ROOT = Path.cwd()
RAW, PROCESSED, CHARTS = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "charts"


def retrieval_year() -> int:
    stamp = RAW / "RETRIEVED.txt"
    return date.fromisoformat(stamp.read_text().strip()).year if stamp.exists() else date.today().year


def main() -> None:
    parser = argparse.ArgumentParser(prog="vzdata", description="Venezuela's economy in data")
    parser.add_argument("step", choices=["fetch", "build", "all"], help="fetch raw data, build tables and charts, or both")
    args = parser.parse_args()

    if args.step in ("fetch", "all"):
        print("Fetching raw data")
        fetch_all(RAW)
    if args.step in ("build", "all"):
        print("Building tables")
        # IMF values from the retrieval year onward are projections, not outcomes.
        tables = build_all(RAW, PROCESSED, first_projection_year=retrieval_year())
        print("Drawing charts")
        for path in render_all(tables, CHARTS):
            print(f"  {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
