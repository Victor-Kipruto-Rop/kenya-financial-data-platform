from decimal import Decimal
from pathlib import Path

from src.common.config import DUCKDB_PATH
from src.warehouse.database import Warehouse


def financial_summary_by_currency(
    db_path: Path | str = DUCKDB_PATH,
) -> list[tuple[str, int, Decimal, Decimal]]:
    warehouse = Warehouse(db_path)
    with warehouse.connect() as connection:
        rows = connection.execute(
            """SELECT currency, COUNT(*), COALESCE(SUM(amount), 0),
                      COALESCE(SUM(fee), 0)
               FROM gold.fact_transactions
               GROUP BY currency
               ORDER BY currency"""
        ).fetchall()
    return [
        (str(currency), int(count), Decimal(value), Decimal(fees))
        for currency, count, value, fees in rows
    ]
