from dataclasses import dataclass
import os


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
            authenticator=os.getenv("SNOWFLAKE_AUTHENTICATOR", "SNOWFLAKE_JWT"),
            private_key_path=os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH", ""),
            role=os.getenv("SNOWFLAKE_ROLE", ""),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", ""),
            database=os.getenv("SNOWFLAKE_DATABASE", ""),
            schema=os.getenv("SNOWFLAKE_SCHEMA", "ANALYTICS"),
        )

    def is_complete(self) -> bool:
        required = (self.account, self.user, self.role, self.warehouse, self.database)
        return all(required) and bool(self.private_key_path)
