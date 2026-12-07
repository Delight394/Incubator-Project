from sqlalchemy import text
from src.db import get_source_engine

engine = get_source_engine()

tables = ["categories", "customers", "addresses", "products",
          "orders", "order_items", "payments"]

with engine.connect() as conn:
    for t in tables:
        count = conn.execute(text(f"select count(*) from shop.{t};")).scalar()
        print(f"{t}: {count}")

engine.dispose()