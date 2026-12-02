import os
from pathlib import Path

from src.snowflake.config import SnowflakeConfig


def snowflake_load_sql(table_name: str = "FACT_TRANSACTIONS") -> str:
    return f"""
CREATE SCHEMA IF NOT EXISTS RAW;
CREATE SCHEMA IF NOT EXISTS STAGING;
CREATE SCHEMA IF NOT EXISTS ANALYTICS;

CREATE TABLE IF NOT EXISTS RAW.{table_name} (
    transaction_id VARCHAR PRIMARY KEY,
    transaction_type VARCHAR,
    sender VARCHAR,
    receiver VARCHAR,
    amount DECIMAL(18,2),
    fee DECIMAL(18,2),
    currency VARCHAR,
    transaction_status VARCHAR,
    transaction_timestamp TIMESTAMP_NTZ,
    source_system VARCHAR,
    ingestion_timestamp TIMESTAMP_NTZ,
    source_filename VARCHAR
);

CREATE OR REPLACE TEMP TABLE STAGED_TRANSACTIONS AS
SELECT * FROM RAW.{table_name} WHERE 1 = 0;

MERGE INTO RAW.{table_name} target
USING STAGED_TRANSACTIONS source
ON target.transaction_id = source.transaction_id
WHEN MATCHED THEN UPDATE SET
    transaction_type=source.transaction_type,
    sender=source.sender,
    receiver=source.receiver,
    amount=source.amount,
    fee=source.fee,
    currency=source.currency,
    transaction_status=source.transaction_status,
    transaction_timestamp=source.transaction_timestamp,
    source_system=source.source_system,
    ingestion_timestamp=source.ingestion_timestamp,
    source_filename=source.source_filename
WHEN NOT MATCHED THEN INSERT (
    transaction_id, transaction_type, sender, receiver, amount, fee, currency,
    transaction_status, transaction_timestamp, source_system, ingestion_timestamp, source_filename
) VALUES (
    source.transaction_id, source.transaction_type, source.sender, source.receiver,
    source.amount, source.fee, source.currency, source.transaction_status,
    source.transaction_timestamp, source.source_system, source.ingestion_timestamp, source.source_filename
);
"""


def load_status() -> dict:
    config = SnowflakeConfig.from_environment()
    return {
        "configured": config.is_complete(),
        "database": config.database or None,
        "schema": config.schema,
        "message": "Snowflake live load unavailable: credentials not configured"
        if not config.is_complete()
        else "Snowflake configuration is present",
    }


class SnowflakeNotConfiguredError(RuntimeError):
    pass


def connect():
    config = SnowflakeConfig.from_environment()
    if not config.is_complete():
        raise SnowflakeNotConfiguredError(
            "Snowflake is not configured; set account, user, role, warehouse, database, "
            "and private key path"
        )
    key_path = Path(config.private_key_path)
    if not key_path.is_file():
        raise FileNotFoundError(f"Snowflake private key not found: {key_path}")
    if not os.access(key_path, os.R_OK):
        raise PermissionError(f"Snowflake private key is not readable: {key_path}")
    try:
        import snowflake.connector
    except ImportError as exc:
        raise RuntimeError("Install the cloud extra: pip install -e '.[cloud]'") from exc
    return snowflake.connector.connect(
        account=config.account,
        user=config.user,
        authenticator=config.authenticator,
        private_key_file=str(key_path),
        role=config.role,
        warehouse=config.warehouse,
        database=config.database,
        schema=config.schema,
    )
