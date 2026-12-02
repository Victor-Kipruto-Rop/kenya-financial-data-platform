import pytest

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


def test_snowflake_authenticator_and_schema_use_safe_defaults(monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_AUTHENTICATOR", "")
    monkeypatch.setenv("SNOWFLAKE_SCHEMA", "")

    config = SnowflakeConfig.from_environment()

    assert config.authenticator == "SNOWFLAKE_JWT"
    assert config.schema == "ANALYTICS"


def test_snowflake_config_requires_absolute_key_path():
    config = SnowflakeConfig(
        account="acct",
        user="user",
        authenticator="SNOWFLAKE_JWT",
        private_key_path="key.pem",
        role="role",
        warehouse="warehouse",
        database="database",
        schema="ANALYTICS",
    )
    assert not config.is_complete()


def test_snowflake_connect_rejects_unreadable_key(monkeypatch, tmp_path):
    key_path = tmp_path / "key.pem"
    key_path.touch()
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "acct")
    monkeypatch.setenv("SNOWFLAKE_USER", "user")
    monkeypatch.setenv("SNOWFLAKE_AUTHENTICATOR", "SNOWFLAKE_JWT")
    monkeypatch.setenv("SNOWFLAKE_PRIVATE_KEY_PATH", str(key_path))
    monkeypatch.setenv("SNOWFLAKE_ROLE", "role")
    monkeypatch.setenv("SNOWFLAKE_WAREHOUSE", "warehouse")
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "database")
    monkeypatch.setattr("src.snowflake.loader.os.access", lambda *_: False)

    with pytest.raises(PermissionError, match="not readable"):
        connect()
