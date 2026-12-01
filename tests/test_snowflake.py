from src.snowflake.config import SnowflakeConfig
from src.snowflake.loader import (
    SnowflakeNotConfiguredError,
    connect,
    load_status,
    snowflake_load_sql,
)


def test_snowflake_status_is_explicitly_unconfigured(monkeypatch):
    for name in (
        "SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PRIVATE_KEY_PATH",
        "SNOWFLAKE_ROLE", "SNOWFLAKE_WAREHOUSE", "SNOWFLAKE_DATABASE",
    ):
        monkeypatch.delenv(name, raising=False)
    status = load_status()
    assert status["configured"] is False
    assert "unavailable" in status["message"]


def test_snowflake_load_sql_is_defined():
    sql = snowflake_load_sql()
    assert "MERGE INTO" in sql
    assert "CREATE SCHEMA IF NOT EXISTS RAW" in sql


def test_snowflake_connect_fails_clearly_when_unconfigured(monkeypatch):
    for name in (
        "SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PRIVATE_KEY_PATH",
        "SNOWFLAKE_ROLE", "SNOWFLAKE_WAREHOUSE", "SNOWFLAKE_DATABASE",
    ):
        monkeypatch.delenv(name, raising=False)
    try:
        connect()
        assert False, "connect should fail without credentials"
    except SnowflakeNotConfiguredError:
        pass
