from decimal import Decimal

from src.warehouse.analytics import financial_summary_by_currency
from src.warehouse.database import Warehouse


def test_financial_summary_keeps_currencies_separate(tmp_path):
    db_path = tmp_path / "financial_summary.duckdb"
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT INTO gold.fact_transactions
               (transaction_id, amount, fee, currency)
               VALUES ('KES-1', 100.00, 2.00, 'KES'),
                      ('KES-2', 50.00, 1.00, 'KES'),
                      ('USD-1', 10.00, 0.50, 'USD')"""
        )

    summary = financial_summary_by_currency(db_path)

    assert summary == [
        ("KES", 2, Decimal("150.00"), Decimal("3.00")),
        ("USD", 1, Decimal("10.00"), Decimal("0.50")),
    ]
