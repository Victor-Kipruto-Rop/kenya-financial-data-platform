from pathlib import Path

from src.validation.quality import record_quality_check
from src.warehouse.database import Warehouse


class QualityGateError(RuntimeError):
    """Raised before Gold publication when Silver validity is below 100 percent."""


def refresh_silver(db_path: Path | str) -> int:
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT OR REPLACE INTO silver.transactions
               SELECT transaction_id, transaction_type, sender, receiver, amount, fee,
                      currency, transaction_status, transaction_timestamp, source_system,
                      ingestion_timestamp, source_filename, raw_source_payload,
                      FALSE,
                      CASE
                        WHEN transaction_id IS NULL OR amount <= 0 OR fee < 0
                             OR currency IS NULL OR transaction_timestamp IS NULL
                             OR LOWER(transaction_status) NOT IN ('completed','failed','reversed','pending')
                        THEN 'invalid'
                        ELSE 'valid'
                      END
               FROM bronze.transactions"""
        )
        count = connection.execute(
            "SELECT COUNT(*) FROM silver.transactions"
        ).fetchone()[0]
        invalid_count = connection.execute(
            "SELECT COUNT(*) FROM silver.transactions WHERE validation_status='invalid'"
        ).fetchone()[0]
    record_quality_check(
        warehouse.db_path,
        dataset_name="silver.transactions",
        check_name="silver_validation_status",
        dimension="validity",
        records_evaluated=count,
        records_failed=invalid_count,
        boundary="bronze_to_silver",
    )
    return count


def refresh_gold(db_path: Path | str) -> dict[str, int]:
    warehouse = Warehouse(db_path)
    silver_count = refresh_silver(db_path)
    with warehouse.connect() as connection:
        invalid_count = connection.execute(
            "SELECT COUNT(*) FROM silver.transactions WHERE validation_status='invalid'"
        ).fetchone()[0]
    if invalid_count:
        raise QualityGateError(
            f"Quality gate failed: {invalid_count} of {silver_count} Silver "
            "transactions are invalid; Gold publication was blocked"
        )
    with warehouse.connect() as connection:
        connection.execute("DELETE FROM gold.fact_transactions")
        connection.execute(
            """INSERT INTO gold.fact_transactions
               SELECT transaction_id, transaction_type, sender, receiver, amount, fee,
                      currency, transaction_status, transaction_timestamp, source_system,
                      ingestion_timestamp, source_filename
               FROM silver.transactions
               WHERE validation_status = 'valid'"""
        )
        connection.execute(
            """INSERT OR REPLACE INTO gold.dim_transaction_types
               SELECT DISTINCT transaction_type,
                      CASE
                        WHEN LOWER(transaction_type) IN ('customer deposit','deposit') THEN 'funding'
                        WHEN LOWER(transaction_type) IN ('withdrawal') THEN 'cash'
                        WHEN LOWER(transaction_type) IN ('send money','customer to business','merchant payment') THEN 'payment'
                        ELSE 'other'
                      END
               FROM silver.transactions
               WHERE transaction_type IS NOT NULL"""
        )
        connection.execute(
            """INSERT OR REPLACE INTO gold.dim_source_systems
               SELECT DISTINCT source_system, 'Synthetic source system'
               FROM silver.transactions
               WHERE source_system IS NOT NULL"""
        )
        connection.execute(
            """DELETE FROM gold.daily_transaction_summary"""
        )
        connection.execute(
            """INSERT INTO gold.daily_transaction_summary
               SELECT CAST(transaction_timestamp AS DATE),
                      currency,
                      transaction_status,
                      COUNT(*),
                      CAST(SUM(amount) AS DECIMAL(38,2)),
                      CAST(SUM(fee) AS DECIMAL(38,2))
               FROM silver.transactions
               WHERE validation_status = 'valid'
               GROUP BY 1, 2, 3"""
        )
        fact_count = connection.execute("SELECT COUNT(*) FROM gold.fact_transactions").fetchone()[0]
        summary_count = connection.execute("SELECT COUNT(*) FROM gold.daily_transaction_summary").fetchone()[0]
    return {"fact_transactions": fact_count, "daily_summaries": summary_count}

