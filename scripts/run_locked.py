from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import DUCKDB_PATH
from src.warehouse.database import warehouse_access_lock


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a command while holding the platform DuckDB access lock."
    )
    parser.add_argument("--db-path", type=Path, default=DUCKDB_PATH)
    parser.add_argument("--cwd", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("a command is required after --")

    with warehouse_access_lock(args.db_path):
        return subprocess.run(command, check=False, cwd=args.cwd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
