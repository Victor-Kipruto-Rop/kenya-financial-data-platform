import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import duckdb

from src.common.config import DUCKDB_PATH
from src.warehouse.database import warehouse_access_lock


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-path", default=str(DUCKDB_PATH))
    args = parser.parse_args()
    with (
        warehouse_access_lock(args.db_path),
        duckdb.connect(args.db_path, read_only=True) as connection,
    ):
        for table in (
            "bronze.transactions",
            "bronze.rejected_transactions",
            "silver.transactions",
            "gold.fact_transactions",
            "gold.daily_transaction_summary",
        ):
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {count}")


if __name__ == "__main__":
    main()
