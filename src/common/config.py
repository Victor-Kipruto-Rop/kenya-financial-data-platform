import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


def _load_environment() -> None:
    if os.getenv("APPLICATION_ENV", "").strip().lower() != "test":
        load_dotenv()


_load_environment()

APPLICATION_ENVIRONMENTS = frozenset({"local", "development", "test", "staging", "production"})
LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


def _configured_path(name: str, default: str, project_root: Path | None = None) -> Path:
    value = os.getenv(name, default).strip()
    if not value:
        raise ValueError(f"{name} must not be empty")
    path = Path(value).expanduser()
    if not path.is_absolute() and project_root is not None:
        path = project_root / path
    return path.resolve()


def _parse_seed(value: str) -> int:
    try:
        seed = int(value)
    except ValueError as exc:
        raise ValueError("FAKER_SEED must be an integer") from exc
    if seed < 0:
        raise ValueError("FAKER_SEED must be zero or greater")
    return seed


PROJECT_ROOT = _configured_path("PROJECT_ROOT", ".")
DUCKDB_PATH = _configured_path(
    "DUCKDB_PATH", "warehouse/database/financial.duckdb", PROJECT_ROOT
)
DATA_RAW_DIR = _configured_path("DATA_RAW_DIR", "data/raw", PROJECT_ROOT)
DATA_PROCESSED_DIR = _configured_path("DATA_PROCESSED_DIR", "data/processed", PROJECT_ROOT)
DATA_REJECTED_DIR = _configured_path("DATA_REJECTED_DIR", "data/rejected", PROJECT_ROOT)
PIPELINE_LOG_LEVEL = os.getenv("PIPELINE_LOG_LEVEL", "INFO").strip().upper()
FAKER_SEED = _parse_seed(os.getenv("FAKER_SEED", "42").strip())

APPLICATION_ENV = os.getenv("APPLICATION_ENV", "local").strip().lower()
WAREHOUSE_BACKEND = os.getenv("WAREHOUSE_BACKEND", "duckdb").strip().lower()
PREFECT_API_URL = os.getenv("PREFECT_API_URL", "").strip() or None


@dataclass(frozen=True)
class SnowflakeConfig:
    account: str = os.getenv("SNOWFLAKE_ACCOUNT", "").strip()
    user: str = os.getenv("SNOWFLAKE_USER", "").strip()
    role: str = os.getenv("SNOWFLAKE_ROLE", "").strip()
    warehouse: str = os.getenv("SNOWFLAKE_WAREHOUSE", "").strip()
    database: str = os.getenv("SNOWFLAKE_DATABASE", "").strip()
    schema: str = os.getenv("SNOWFLAKE_SCHEMA", "ANALYTICS").strip() or "ANALYTICS"
    authenticator: str = os.getenv("SNOWFLAKE_AUTHENTICATOR", "").strip() or "SNOWFLAKE_JWT"
    private_key_path: str = os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH", "").strip()

    @property
    def is_configured(self) -> bool:
        return all(
            (
                self.account,
                self.user,
                self.role,
                self.warehouse,
                self.database,
                self.private_key_path,
            )
        )


SNOWFLAKE_CONFIG = SnowflakeConfig()


def _validate_snowflake_config() -> None:
    fields = {
        "SNOWFLAKE_ACCOUNT": SNOWFLAKE_CONFIG.account,
        "SNOWFLAKE_USER": SNOWFLAKE_CONFIG.user,
        "SNOWFLAKE_ROLE": SNOWFLAKE_CONFIG.role,
        "SNOWFLAKE_WAREHOUSE": SNOWFLAKE_CONFIG.warehouse,
        "SNOWFLAKE_DATABASE": SNOWFLAKE_CONFIG.database,
        "SNOWFLAKE_PRIVATE_KEY_PATH": SNOWFLAKE_CONFIG.private_key_path,
    }
    if not any(fields.values()):
        return

    missing = [name for name, value in fields.items() if not value]
    if missing:
        raise ValueError(f"Incomplete Snowflake configuration; set: {', '.join(missing)}")
    if SNOWFLAKE_CONFIG.authenticator.upper() != "SNOWFLAKE_JWT":
        raise ValueError("The Snowflake loader currently supports SNOWFLAKE_JWT authentication only")

    key_path = Path(SNOWFLAKE_CONFIG.private_key_path).expanduser()
    if not key_path.is_absolute():
        raise ValueError("SNOWFLAKE_PRIVATE_KEY_PATH must be an absolute path")
    if not key_path.is_file():
        raise ValueError(f"Snowflake private key is not a file: {key_path}")
    if not os.access(key_path, os.R_OK):
        raise ValueError(f"Snowflake private key is not readable: {key_path}")


def validate_local_config() -> None:
    if APPLICATION_ENV not in APPLICATION_ENVIRONMENTS:
        allowed = ", ".join(sorted(APPLICATION_ENVIRONMENTS))
        raise ValueError(f"APPLICATION_ENV must be one of {allowed}, got {APPLICATION_ENV!r}")
    if PIPELINE_LOG_LEVEL not in LOG_LEVELS:
        allowed = ", ".join(sorted(LOG_LEVELS))
        raise ValueError(f"PIPELINE_LOG_LEVEL must be one of {allowed}, got {PIPELINE_LOG_LEVEL!r}")
    if WAREHOUSE_BACKEND != "duckdb":
        raise ValueError(
            "WAREHOUSE_BACKEND must be 'duckdb'; the end-to-end pipeline does not yet "
            "support selecting Snowflake as its warehouse backend"
        )
    if PREFECT_API_URL:
        try:
            parsed_url = urlsplit(PREFECT_API_URL)
            valid_url = parsed_url.scheme in {"http", "https"} and bool(parsed_url.hostname)
        except ValueError:
            valid_url = False
        if not valid_url:
            raise ValueError("PREFECT_API_URL must be a valid http:// or https:// URL")
    if not PROJECT_ROOT.is_dir():
        raise ValueError(f"PROJECT_ROOT is not an existing directory: {PROJECT_ROOT}")

    for name, directory in (
        ("DATA_RAW_DIR", DATA_RAW_DIR),
        ("DATA_PROCESSED_DIR", DATA_PROCESSED_DIR),
        ("DATA_REJECTED_DIR", DATA_REJECTED_DIR),
    ):
        if directory.exists() and not directory.is_dir():
            raise ValueError(f"{name} must point to a directory: {directory}")
    if DUCKDB_PATH.exists() and not DUCKDB_PATH.is_file():
        raise ValueError(f"DUCKDB_PATH must point to a file: {DUCKDB_PATH}")
    if DUCKDB_PATH.exists() and not os.access(DUCKDB_PATH, os.W_OK):
        raise ValueError(f"DUCKDB_PATH is not writable: {DUCKDB_PATH}")

    _validate_snowflake_config()


def _prepare_runtime_directories() -> None:
    validate_local_config()
    directories = dict.fromkeys(
        (DATA_RAW_DIR, DATA_PROCESSED_DIR, DATA_REJECTED_DIR, DUCKDB_PATH.parent)
    )
    for directory in directories:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryFile(mode="w+b", dir=directory) as probe:
                probe.write(b"\0")
                probe.flush()
        except OSError as exc:
            raise ValueError(f"Runtime directory is not writable: {directory}") from exc


_prepare_runtime_directories()
