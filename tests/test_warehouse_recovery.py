import subprocess
import sys
import threading
import time
from pathlib import Path

import duckdb
import pytest

from src.warehouse.backup import backup_database, restore_database
from src.warehouse.database import Warehouse, warehouse_access_lock


def _insert_marker(db_path: Path, value: str) -> None:
    with Warehouse(db_path).connect() as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS marker(value VARCHAR)")
        connection.execute("INSERT INTO marker VALUES (?)", [value])


def _markers(db_path: Path) -> list[str]:
    with Warehouse(db_path).connect() as connection:
        return [row[0] for row in connection.execute("SELECT value FROM marker").fetchall()]


def test_backup_restore_is_verified_atomic_and_non_destructive(tmp_path):
    source = tmp_path / "live.duckdb"
    backup = tmp_path / "backups" / "snapshot.duckdb"
    restored = tmp_path / "recovery" / "restored.duckdb"
    Warehouse(source).initialize()
    _insert_marker(source, "before")

    assert backup_database(source, backup) == backup.resolve()
    _insert_marker(source, "after")
    assert _markers(source) == ["before", "after"]

    assert restore_database(backup, restored) == restored.resolve()
    assert _markers(restored) == ["before"]
    assert backup.stat().st_mode & 0o777 == 0o600


def test_backup_restore_reject_invalid_paths_and_corrupt_file(tmp_path):
    db_path = tmp_path / "db.duckdb"
    Warehouse(db_path).initialize()
    with pytest.raises(ValueError, match="differ"):
        backup_database(db_path, db_path)
    with pytest.raises(FileNotFoundError):
        backup_database(tmp_path / "missing.duckdb", tmp_path / "copy.duckdb")
    with pytest.raises(FileNotFoundError):
        restore_database(tmp_path / "missing-backup.duckdb", tmp_path / "recovered.duckdb")

    corrupt = tmp_path / "corrupt.duckdb"
    corrupt.write_text("not a database")
    with pytest.raises(duckdb.IOException):
        restore_database(corrupt, tmp_path / "restored.duckdb")
    with pytest.raises(ValueError, match="differ"):
        restore_database(db_path, db_path)


def test_warehouse_access_lock_serializes_threads(tmp_path):
    db_path = tmp_path / "locked.duckdb"
    attempted = threading.Event()
    acquired = threading.Event()

    def contender():
        attempted.set()
        with warehouse_access_lock(db_path):
            acquired.set()

    with warehouse_access_lock(db_path):
        thread = threading.Thread(target=contender)
        thread.start()
        assert attempted.wait(timeout=2)
        time.sleep(0.1)
        assert not acquired.is_set()
    thread.join(timeout=2)
    assert acquired.is_set()


def test_warehouse_access_lock_serializes_processes(tmp_path):
    db_path = tmp_path / "process-locked.duckdb"
    code = (
        "from src.warehouse.database import warehouse_access_lock\n"
        f"with warehouse_access_lock({str(db_path)!r}):\n"
        "    print('acquired', flush=True)\n"
    )
    with warehouse_access_lock(db_path):
        process = subprocess.Popen(
            [sys.executable, "-c", code],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(0.15)
        assert process.poll() is None
    stdout, stderr = process.communicate(timeout=5)
    assert process.returncode == 0, stderr
    assert "acquired" in stdout


def test_locked_command_runs_in_requested_directory_and_propagates_exit(tmp_path):
    script = Path(__file__).parents[1] / "scripts" / "run_locked.py"
    db_path = tmp_path / "locked-command.duckdb"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            "--db-path",
            str(db_path),
            "--cwd",
            str(tmp_path),
            "--",
            sys.executable,
            "-c",
            "import os; print(os.getcwd())",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert str(tmp_path) in result.stdout

    failed = subprocess.run(
        [sys.executable, str(script), "--db-path", str(db_path), "--", sys.executable, "-c", "raise SystemExit(7)"],
        check=False,
    )
    assert failed.returncode == 7


def test_backup_cli_creates_snapshot(tmp_path):
    source = tmp_path / "source.duckdb"
    destination = tmp_path / "snapshot.duckdb"
    Warehouse(source).initialize()
    script = Path(__file__).parents[1] / "scripts" / "warehouse_backup.py"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            "backup",
            "--db-path",
            str(source),
            "--backup-path",
            str(destination),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert destination.exists()
