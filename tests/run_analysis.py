import re
from pathlib import Path

from sqlalchemy import text

from src.db import get_warehouse_engine

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "analysis_queries.sql"
MAX_ROWS = 15


def main():
    content = SQL_FILE.read_text(encoding="utf-8")
    # re.split with 2 capture groups -> [preamble, id, title, body, id, title, body, ...]
    parts = re.split(r"(?m)^-- QUERY (\S+): (.*)$", content)

    engine = get_warehouse_engine()
    with engine.connect() as conn:
        for i in range(1, len(parts), 3):
            query_id, title, body = parts[i], parts[i + 1], parts[i + 2]
            print("\n" + "=" * 70)
            print(f"QUERY {query_id}: {title}")
            print("=" * 70)

            result = conn.execute(text(body))
            columns = list(result.keys())
            rows = result.fetchall()

            print(" | ".join(columns))
            print("-" * 70)
            for row in rows[:MAX_ROWS]:
                print(" | ".join("-" if v is None else str(v) for v in row))
            if len(rows) > MAX_ROWS:
                print(f"... {len(rows) - MAX_ROWS} more rows ({len(rows)} total)")
    engine.dispose()


if __name__ == "__main__":
    main()