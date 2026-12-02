import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _load_environment() -> None:
    if os.getenv("APPLICATION_ENV", "").strip().lower() != "test":
        load_dotenv()


_load_environment()


@dataclass(frozen=True)
class SnowflakeConfig:
    account: str
    user: str
    authenticator: str
    private_key_path: str
    role: str
    warehouse: str
    database: str
    schema: str

    @classmethod
    def from_environment(cls) -> "SnowflakeConfig":
        return cls(
            account=os.getenv("SNOWFLAKE_ACCOUNT", ""),
            user=os.getenv("SNOWFLAKE_USER", ""),
            authenticator=os.getenv("SNOWFLAKE_AUTHENTICATOR", "").strip() or "SNOWFLAKE_JWT",
            private_key_path=os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH", ""),
            role=os.getenv("SNOWFLAKE_ROLE", ""),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", ""),
            database=os.getenv("SNOWFLAKE_DATABASE", ""),
            schema=os.getenv("SNOWFLAKE_SCHEMA", "").strip() or "ANALYTICS",
        )

    def is_complete(self) -> bool:
        required = (self.account, self.user, self.role, self.warehouse, self.database)
        return (
            all(required)
            and bool(self.private_key_path)
            and Path(self.private_key_path).is_absolute()
            and self.authenticator.upper() == "SNOWFLAKE_JWT"
        )
