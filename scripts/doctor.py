import importlib.util
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import DUCKDB_PATH, SNOWFLAKE_CONFIG, validate_local_config


def check(name: str, ok: bool, detail: str) -> None:
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}: {detail}")


def main() -> None:
    check("python", sys.version_info >= (3, 11), f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    check("virtualenv", sys.prefix != sys.base_prefix, f"prefix={sys.prefix}")
    check("duckdb", importlib.util.find_spec("duckdb") is not None, "importable" if importlib.util.find_spec("duckdb") else "missing")
    check("pandas", importlib.util.find_spec("pandas") is not None, "importable" if importlib.util.find_spec("pandas") else "missing")
    check("pyarrow", importlib.util.find_spec("pyarrow") is not None, "importable" if importlib.util.find_spec("pyarrow") else "missing")
    check("pytest", importlib.util.find_spec("pytest") is not None, "importable" if importlib.util.find_spec("pytest") else "missing")
    dbt_in_venv = (PROJECT_ROOT / ".venv/bin/dbt").exists()
    dbt_available = dbt_in_venv or shutil.which("dbt") is not None
    check("dbt", dbt_available, "available" if dbt_available else "optional/missing")
    check("prefect", importlib.util.find_spec("prefect") is not None, "available" if importlib.util.find_spec("prefect") else "optional/missing")
    check("docker", shutil.which("docker") is not None, "available" if shutil.which("docker") else "optional/missing")
    try:
        validate_local_config()
        check("local configuration", True, "valid")
    except Exception as exc:
        check("local configuration", False, str(exc))
    check("warehouse path", DUCKDB_PATH.parent.exists(), str(DUCKDB_PATH))
    check("snowflake", SNOWFLAKE_CONFIG.is_configured, "configured" if SNOWFLAKE_CONFIG.is_configured else "not configured; local pipeline remains available")


if __name__ == "__main__":
    main()
