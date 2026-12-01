from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from hashlib import sha256

import duckdb

from src.common.config import DUCKDB_PATH


class Warehouse:
    def __init__(self, db_path: Path | str = DUCKDB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[duckdb.DuckDBPyConnection]:
        connection = duckdb.connect(str(self.db_path))
        try:
            yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        sql_path = Path(__file__).parents[2] / "warehouse" / "sql" / "init.sql"
        with self.connect() as connection:
            connection.execute(sql_path.read_text())
            migration_dir = sql_path.parents[1] / "migrations"
            if migration_dir.exists():
                for migration in sorted(migration_dir.glob("*.sql")):
                    checksum = sha256(migration.read_bytes()).hexdigest()
                    existing = connection.execute(
                        "SELECT checksum FROM metadata.schema_migrations WHERE migration_name=?",
                        [migration.name],
                    ).fetchone()
                    if existing and existing[0] == checksum:
                        continue
                    if existing:
                        raise RuntimeError(
                            f"Migration {migration.name} changed after it was applied"
                        )
                    connection.execute(migration.read_text())
                    connection.execute(
                        "INSERT INTO metadata.schema_migrations (migration_name, applied_at, checksum) "
                        "VALUES (?, current_timestamp, ?)",
                        [migration.name, checksum],
                    )
