from src.warehouse.database import Warehouse


def test_warehouse_initialization(tmp_path):
    db_path = tmp_path / "warehouse.duckdb"
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        schemas = {
            row[0]
            for row in connection.execute(
                "SELECT schema_name FROM information_schema.schemata"
            ).fetchall()
        }
        table_count = connection.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema IN ('bronze', 'silver', 'gold')"
        ).fetchone()[0]
    assert {"bronze", "silver", "gold"} <= schemas
    assert table_count >= 7
