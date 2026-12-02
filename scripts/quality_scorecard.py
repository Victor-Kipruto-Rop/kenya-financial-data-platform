import argparse
import json
from pathlib import Path

from src.common.config import DUCKDB_PATH
from src.validation.report import build_quality_scorecard, write_quality_scorecard


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a warehouse data quality scorecard.")
    parser.add_argument("--db-path", type=Path, default=DUCKDB_PATH)
    parser.add_argument("--dataset")
    parser.add_argument("--freshness-sla-hours", type=float, default=24)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)

    if args.output:
        scorecard = write_quality_scorecard(
            args.db_path,
            args.output,
            dataset_name=args.dataset,
            freshness_sla_hours=args.freshness_sla_hours,
        )
        print(f"Quality scorecard written to {args.output}")
    else:
        scorecard = build_quality_scorecard(
            args.db_path,
            dataset_name=args.dataset,
            freshness_sla_hours=args.freshness_sla_hours,
        )
        print(json.dumps(scorecard, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
