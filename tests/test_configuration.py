import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.common import config
from src.generators import cli
from src.generators.cli import build_parser
from src.generators.config import GeneratorConfig
from src.ingestion.pipeline import logger as ingestion_logger


@pytest.fixture(autouse=True)
def isolate_runtime_configuration(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(config, "DUCKDB_PATH", tmp_path / "warehouse" / "financial.duckdb")
    monkeypatch.setattr(config, "DATA_RAW_DIR", tmp_path / "data" / "raw")
    monkeypatch.setattr(config, "DATA_PROCESSED_DIR", tmp_path / "data" / "processed")
    monkeypatch.setattr(config, "DATA_REJECTED_DIR", tmp_path / "data" / "rejected")
    monkeypatch.setattr(config, "APPLICATION_ENV", "test")
    monkeypatch.setattr(config, "PIPELINE_LOG_LEVEL", "INFO")
    monkeypatch.setattr(config, "FAKER_SEED", 42)
    monkeypatch.setattr(config, "WAREHOUSE_BACKEND", "duckdb")
    monkeypatch.setattr(config, "PREFECT_API_URL", None)
    monkeypatch.setattr(
        config,
        "SNOWFLAKE_CONFIG",
        config.SnowflakeConfig(
            account="",
            user="",
            role="",
            warehouse="",
            database="",
            schema="ANALYTICS",
            authenticator="SNOWFLAKE_JWT",
            private_key_path="",
        ),
    )


def test_local_configuration_accepts_defaults_and_prepares_writable_paths():
    config.validate_local_config()
    config._prepare_runtime_directories()

    assert config.DATA_RAW_DIR.is_dir()
    assert config.DATA_PROCESSED_DIR.is_dir()
    assert config.DATA_REJECTED_DIR.is_dir()
    assert config.DUCKDB_PATH.parent.is_dir()


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("APPLICATION_ENV", "qa", "APPLICATION_ENV"),
        ("PIPELINE_LOG_LEVEL", "TRACE", "PIPELINE_LOG_LEVEL"),
        ("WAREHOUSE_BACKEND", "snowflake", "WAREHOUSE_BACKEND"),
    ],
)
def test_local_configuration_rejects_unsupported_values(monkeypatch, name, value, message):
    monkeypatch.setattr(config, name, value)
    with pytest.raises(ValueError, match=message):
        config.validate_local_config()


@pytest.mark.parametrize("value", ["not-a-url", "ftp://prefect.example/api", "http:///api", "http://[bad"])
def test_prefect_api_url_must_be_valid_http(value, monkeypatch):
    monkeypatch.setattr(config, "PREFECT_API_URL", value)
    with pytest.raises(ValueError, match="PREFECT_API_URL"):
        config.validate_local_config()


def test_valid_prefect_api_url_is_accepted(monkeypatch):
    monkeypatch.setattr(config, "PREFECT_API_URL", "https://prefect.example/api")
    config.validate_local_config()


def test_snowflake_settings_must_be_complete_when_partially_configured(monkeypatch):
    monkeypatch.setattr(
        config,
        "SNOWFLAKE_CONFIG",
        config.SnowflakeConfig(
            account="account",
            user="",
            role="",
            warehouse="",
            database="",
            schema="ANALYTICS",
            authenticator="SNOWFLAKE_JWT",
            private_key_path="",
        ),
    )
    with pytest.raises(ValueError, match="Incomplete Snowflake configuration"):
        config.validate_local_config()


def test_snowflake_private_key_must_be_absolute_and_present(monkeypatch, tmp_path):
    def set_snowflake_key(path: str) -> None:
        monkeypatch.setattr(
            config,
            "SNOWFLAKE_CONFIG",
            config.SnowflakeConfig(
                account="account",
                user="user",
                role="role",
                warehouse="warehouse",
                database="database",
                schema="ANALYTICS",
                authenticator="SNOWFLAKE_JWT",
                private_key_path=path,
            ),
        )

    set_snowflake_key("relative/key.pem")
    with pytest.raises(ValueError, match="absolute path"):
        config.validate_local_config()

    missing_key = tmp_path / "missing-key.pem"
    set_snowflake_key(str(missing_key))
    with pytest.raises(ValueError, match="not a file"):
        config.validate_local_config()

    missing_key.touch()
    monkeypatch.setattr(config.os, "access", lambda *_: False)
    with pytest.raises(ValueError, match="not readable"):
        config.validate_local_config()


def test_snowflake_jwt_configuration_is_accepted(monkeypatch, tmp_path):
    key_path = tmp_path / "private-key.pem"
    key_path.write_text("test-only key")
    monkeypatch.setattr(
        config,
        "SNOWFLAKE_CONFIG",
        config.SnowflakeConfig(
            account="account",
            user="user",
            role="role",
            warehouse="warehouse",
            database="database",
            schema="ANALYTICS",
            authenticator="SNOWFLAKE_JWT",
            private_key_path=str(key_path),
        ),
    )
    config.validate_local_config()


def test_snowflake_rejects_unsupported_authenticator(monkeypatch, tmp_path):
    key_path = tmp_path / "private-key.pem"
    key_path.touch()
    monkeypatch.setattr(
        config,
        "SNOWFLAKE_CONFIG",
        config.SnowflakeConfig(
            account="account",
            user="user",
            role="role",
            warehouse="warehouse",
            database="database",
            schema="ANALYTICS",
            authenticator="externalbrowser",
            private_key_path=str(key_path),
        ),
    )
    with pytest.raises(ValueError, match="SNOWFLAKE_JWT"):
        config.validate_local_config()


def test_paths_must_have_expected_types(monkeypatch, tmp_path):
    raw_path = tmp_path / "raw-file"
    raw_path.touch()
    monkeypatch.setattr(config, "DATA_RAW_DIR", raw_path)
    with pytest.raises(ValueError, match="DATA_RAW_DIR"):
        config.validate_local_config()

    monkeypatch.setattr(config, "DATA_RAW_DIR", tmp_path / "data" / "raw")
    database_path = tmp_path / "database-directory"
    database_path.mkdir()
    monkeypatch.setattr(config, "DUCKDB_PATH", database_path)
    with pytest.raises(ValueError, match="DUCKDB_PATH"):
        config.validate_local_config()

    monkeypatch.setattr(config, "DUCKDB_PATH", tmp_path / "existing.duckdb")
    config.DUCKDB_PATH.touch()
    monkeypatch.setattr(config.os, "access", lambda *_: False)
    with pytest.raises(ValueError, match="not writable"):
        config.validate_local_config()


def test_project_root_must_exist(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path / "missing")
    with pytest.raises(ValueError, match="PROJECT_ROOT"):
        config.validate_local_config()

def test_invalid_configuration_does_not_create_runtime_directories(monkeypatch, tmp_path):
    raw_path = tmp_path / "must-not-exist"
    monkeypatch.setattr(config, "DATA_RAW_DIR", raw_path)
    monkeypatch.setattr(config, "PIPELINE_LOG_LEVEL", "TRACE")

    with pytest.raises(ValueError, match="PIPELINE_LOG_LEVEL"):
        config._prepare_runtime_directories()
    assert not raw_path.exists()


def test_unwritable_runtime_directory_has_clear_error(monkeypatch):
    def fail_probe(*args, **kwargs):
        raise OSError("read-only filesystem")

    monkeypatch.setattr(config.tempfile, "TemporaryFile", fail_probe)
    with pytest.raises(ValueError, match="Runtime directory is not writable"):
        config._prepare_runtime_directories()


def test_seed_and_generator_defaults_use_configuration():
    with pytest.raises(ValueError, match="FAKER_SEED"):
        config._parse_seed("not-an-integer")
    with pytest.raises(ValueError, match="zero or greater"):
        config._parse_seed("-1")

    assert GeneratorConfig().seed == config.FAKER_SEED
    args = build_parser().parse_args(["generate"])
    assert args.seed == config.FAKER_SEED


def test_seed_environment_reaches_new_cli_process(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from src.generators.config import GeneratorConfig; "
                "from src.generators.cli import build_parser; "
                "print(GeneratorConfig().seed, "
                "build_parser().parse_args(['generate']).seed)"
            ),
        ],
        cwd=project_root,
        env={
            **os.environ,
            "APPLICATION_ENV": "test",
            "FAKER_SEED": "77",
            "PROJECT_ROOT": str(tmp_path),
        },
        capture_output=True,
        text=True,
        check=True,
    )
    assert completed.stdout.strip() == "77 77"


def test_ingestion_logger_uses_configured_log_level():
    assert ingestion_logger.level == logging.getLevelName(config.PIPELINE_LOG_LEVEL)


def test_configured_relative_paths_resolve_under_project_root(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_RAW_DIR", "relative/raw")
    assert config._configured_path("DATA_RAW_DIR", "fallback", tmp_path) == (
        tmp_path / "relative" / "raw"
    ).resolve()

    monkeypatch.setenv("DATA_RAW_DIR", str(tmp_path / "absolute" / "raw"))
    assert config._configured_path("DATA_RAW_DIR", "fallback", tmp_path) == (
        tmp_path / "absolute" / "raw"
    ).resolve()


def test_configured_empty_path_is_rejected(monkeypatch):
    monkeypatch.setenv("DATA_RAW_DIR", " ")
    with pytest.raises(ValueError, match="DATA_RAW_DIR"):
        config._configured_path("DATA_RAW_DIR", "fallback")


def test_dotenv_is_skipped_in_tests_and_loaded_in_other_environments(monkeypatch):
    calls = []
    monkeypatch.setattr(config, "load_dotenv", lambda: calls.append("loaded"))
    monkeypatch.setenv("APPLICATION_ENV", "test")
    config._load_environment()
    assert calls == []

    monkeypatch.setenv("APPLICATION_ENV", "development")
    config._load_environment()
    assert calls == ["loaded"]


def test_generator_runs_command_reads_valid_manifests_and_skips_invalid_json(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(cli, "DATA_RAW_DIR", tmp_path)
    root = tmp_path / "generated"
    valid_manifest = root / "run_id=valid" / "manifests" / "manifest.json"
    invalid_manifest = root / "run_id=invalid" / "manifests" / "manifest.json"
    valid_manifest.parent.mkdir(parents=True)
    invalid_manifest.parent.mkdir(parents=True)
    valid_manifest.write_text('{"run_id": "valid"}')
    invalid_manifest.write_text("{invalid json")

    assert cli.main(["runs"]) == 0
    assert '"run_id": "valid"' in capsys.readouterr().out


def test_snowflake_dotenv_loader_respects_test_environment(monkeypatch):
    from src.snowflake import config as snowflake_config

    calls = []
    monkeypatch.setattr(snowflake_config, "load_dotenv", lambda: calls.append("loaded"))
    monkeypatch.setenv("APPLICATION_ENV", "test")
    snowflake_config._load_environment()
    assert calls == []
    monkeypatch.setenv("APPLICATION_ENV", "production")
    snowflake_config._load_environment()
    assert calls == ["loaded"]
