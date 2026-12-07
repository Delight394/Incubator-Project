import sys
from sqlalchemy import text
from src.db import get_warehouse_engine

if len(sys.argv) != 3:
    sys.exit("Usage: python reset_watermark.py <table> <YYYY-MM-DD>")

table, date_value = sys.argv[1], sys.argv[2]

engine = get_warehouse_engine()
with engine.begin() as conn:
    result = conn.execute(
        text("""
            update etl.watermark
            set last_successful_updated_at = cast(:d as timestamptz)
            where table_name = :t
        """),
        {"d": date_value, "t": table},
    )
    print(f"Updated {result.rowcount} watermark row(s): {table} -> {date_value}")
engine.dispose()