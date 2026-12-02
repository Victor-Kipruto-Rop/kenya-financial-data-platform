import importlib.util
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def check(name: str, ok: bool, detail: str) -> None:
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}: {detail}")


def main() -> int:
    check(
        "python",
        sys.version_info >= (3, 11),
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    )
    check("virtualenv", sys.prefix != sys.base_prefix, f"prefix={sys.prefix}")
    for package in ("duckdb", "pandas", "pyarrow", "pytest"):
        available = importlib.util.find_spec(package) is not None
        check(package, available, "importable" if available else "missing")
    dbt_in_venv = (PROJECT_ROOT / ".venv/bin/dbt").exists()
    dbt_available = dbt_in_venv or shutil.which("dbt") is not None
    check("dbt", dbt_available, "available" if dbt_available else "optional/missing")
    for optional_tool in ("prefect", "docker"):
        available = (
            importlib.util.find_spec(optional_tool) is not None
            if optional_tool == "prefect"
            else shutil.which(optional_tool) is not None
        )
        check(optional_tool, available, "available" if available else "optional/missing")
    try:
        from src.common.config import (
            DUCKDB_PATH,
            SNOWFLAKE_CONFIG,
            validate_local_config,
        )

        validate_local_config()
        check("local configuration", True, "valid")
    except (ImportError, OSError, ValueError) as exc:
        check("local configuration", False, str(exc))
        return 1
    check("warehouse path", DUCKDB_PATH.parent.exists(), str(DUCKDB_PATH))
    check(
        "snowflake",
        SNOWFLAKE_CONFIG.is_configured,
        "configured" if SNOWFLAKE_CONFIG.is_configured else "not configured; local pipeline remains available",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
