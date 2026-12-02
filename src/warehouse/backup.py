from __future__ import annotations

import os
import shutil
import tempfile
from contextlib import ExitStack
from pathlib import Path

import duckdb

from .database import warehouse_access_lock


def _validate_database(path: Path) -> None:
    with duckdb.connect(str(path), read_only=True) as connection:
        connection.execute("SELECT COUNT(*) FROM duckdb_tables()").fetchone()


def _atomic_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent
    )
    os.close(descriptor)
    temporary_path = Path(temporary_name)
    try:
        shutil.copy2(source, temporary_path)
        os.chmod(temporary_path, 0o600)
        _validate_database(temporary_path)
        with temporary_path.open("rb") as snapshot:
            os.fsync(snapshot.fileno())
        os.replace(temporary_path, destination)
        directory_fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        temporary_path.unlink(missing_ok=True)


def backup_database(db_path: Path | str, backup_path: Path | str) -> Path:
    """Create and verify an atomic snapshot of a DuckDB database."""
    source = Path(db_path).resolve()
    destination = Path(backup_path).resolve()
    if source == destination:
        raise ValueError("Backup destination must differ from the live database")
    if not source.is_file():
        raise FileNotFoundError(f"Warehouse database not found: {source}")

    with ExitStack() as locks:
        for path in sorted((source, destination), key=str):
            locks.enter_context(warehouse_access_lock(path))
        with duckdb.connect(str(source)) as connection:
            connection.execute("CHECKPOINT")
        _atomic_copy(source, destination)
    return destination


def restore_database(backup_path: Path | str, db_path: Path | str) -> Path:
    """Atomically restore a verified snapshot without mutating its source."""
    source = Path(backup_path).resolve()
    destination = Path(db_path).resolve()
    if source == destination:
        raise ValueError("Restore destination must differ from the backup")
    if not source.is_file():
        raise FileNotFoundError(f"Backup database not found: {source}")

    with ExitStack() as locks:
        for path in sorted((source, destination), key=str):
            locks.enter_context(warehouse_access_lock(path))
        _validate_database(source)
        _atomic_copy(source, destination)
    return destination
