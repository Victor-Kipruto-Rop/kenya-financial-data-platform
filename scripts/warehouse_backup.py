from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import DUCKDB_PATH
from src.warehouse.backup import backup_database, restore_database


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or restore a verified DuckDB snapshot.")
    subparsers = parser.add_subparsers(dest="action", required=True)
    backup = subparsers.add_parser("backup")
    backup.add_argument("--db-path", type=Path, default=DUCKDB_PATH)
    backup.add_argument("--backup-path", type=Path, required=True)
    restore = subparsers.add_parser("restore")
    restore.add_argument("--backup-path", type=Path, required=True)
    restore.add_argument("--db-path", type=Path, required=True)
    args = parser.parse_args()

    if args.action == "backup":
        result = backup_database(args.db_path, args.backup_path)
    else:
        result = restore_database(args.backup_path, args.db_path)
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
