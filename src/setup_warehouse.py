from pathlib import Path

from src.db import warehouse_engine

DDL_FILE = Path(__file__).resolve().parent.parent / "sql" / "warehouse_ddl.sql"


def main():
    sql = DDL_FILE.read_text(encoding="utf-8")
    engine = warehouse_engine()
    with engine.begin() as conn:   # begin() = one transaction, commits on success
        conn.exec_driver_sql(sql)
    engine.dispose()
    print("Warehouse DDL applied successfully.")


if __name__ == "__main__":
    main()