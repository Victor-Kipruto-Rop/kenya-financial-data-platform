import argparse
import sys
from pathlib import Path
import json

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.reconciliation.engine import ReconciliationEngine
from src.warehouse.database import Warehouse


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile silver transactions against an independent source")
    parser.add_argument("--db-path", type=Path, default=PROJECT_ROOT / "warehouse/database/financial.duckdb")
    parser.add_argument("--source-a", default="silver")
    parser.add_argument("--source-b", default="independent")
    parser.add_argument("--source-b-file", type=Path)
    parser.add_argument("--time-window-seconds", type=int, default=300)
    args = parser.parse_args()

    warehouse = Warehouse(args.db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        rows = connection.execute(
            "SELECT transaction_id, amount, currency, transaction_timestamp "
            "FROM silver.transactions WHERE validation_status='valid'"
        ).fetchall()
    source_a = [
        {
            "transaction_id": row[0],
            "amount": row[1],
            "currency": row[2],
            "transaction_timestamp": row[3],
        }
        for row in rows
    ]
    if args.source_b_file:
        source_b_path = args.source_b_file.resolve()
        suffix = source_b_path.suffix.lower()
        if suffix == ".csv":
            frame = pd.read_csv(source_b_path)
        elif suffix == ".jsonl":
            frame = pd.read_json(source_b_path, lines=True)
        elif suffix == ".json":
            frame = pd.read_json(source_b_path)
        elif suffix == ".parquet":
            frame = pd.read_parquet(source_b_path)
        else:
            raise ValueError(f"Unsupported reconciliation source format: {suffix}")
        source_b = frame.where(pd.notna(frame), None).to_dict(orient="records")
    else:
        source_b = source_a

    report = ReconciliationEngine(args.db_path).reconcile(
        source_a,
        source_b,
        source_a_name=args.source_a,
        source_b_name=args.source_b,
        time_window_seconds=args.time_window_seconds,
    )
    print(report)


if __name__ == "__main__":
    main()
