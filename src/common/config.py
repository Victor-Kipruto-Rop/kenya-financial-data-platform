from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(os.getenv("PROJECT_ROOT", ".")).resolve()
DUCKDB_PATH = PROJECT_ROOT / os.getenv("DUCKDB_PATH", "warehouse/database/financial.duckdb")
DATA_RAW_DIR = PROJECT_ROOT / os.getenv("DATA_RAW_DIR", "data/raw")
DATA_PROCESSED_DIR = PROJECT_ROOT / os.getenv("DATA_PROCESSED_DIR", "data/processed")
DATA_REJECTED_DIR = PROJECT_ROOT / os.getenv("DATA_REJECTED_DIR", "data/rejected")
PIPELINE_LOG_LEVEL = os.getenv("PIPELINE_LOG_LEVEL", "INFO")
FAKER_SEED = int(os.getenv("FAKER_SEED", "42"))

APPLICATION_ENV = os.getenv("APPLICATION_ENV", "local")
WAREHOUSE_BACKEND = os.getenv("WAREHOUSE_BACKEND", "duckdb").lower()
PREFECT_API_URL = os.getenv("PREFECT_API_URL")
PREFECT_WORK_POOL = os.getenv("PREFECT_WORK_POOL")


@dataclass(frozen=True)
class SnowflakeConfig:
    account: str = os.getenv("SNOWFLAKE_ACCOUNT", "")
    user: str = os.getenv("SNOWFLAKE_USER", "")
    role: str = os.getenv("SNOWFLAKE_ROLE", "")
    warehouse: str = os.getenv("SNOWFLAKE_WAREHOUSE", "")
    database: str = os.getenv("SNOWFLAKE_DATABASE", "")
    schema: str = os.getenv("SNOWFLAKE_SCHEMA", "ANALYTICS")
    authenticator: str = os.getenv("SNOWFLAKE_AUTHENTICATOR", "")
    private_key_path: str = os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH", "")

    @property
    def is_configured(self) -> bool:
        return bool(self.account and self.user and self.database and self.warehouse)


SNOWFLAKE_CONFIG = SnowflakeConfig()


def validate_local_config() -> None:
    if WAREHOUSE_BACKEND not in {"duckdb", "snowflake"}:
        raise ValueError(
            f"WAREHOUSE_BACKEND must be 'duckdb' or 'snowflake', got '{WAREHOUSE_BACKEND}'"
        )

for directory in (DATA_RAW_DIR, DATA_PROCESSED_DIR, DATA_REJECTED_DIR, DUCKDB_PATH.parent):
    directory.mkdir(parents=True, exist_ok=True)

