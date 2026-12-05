import pandas as pd
from sqlalchemy import text
from src.db import source_engine

checks = {
    "null emails": "select count(*) from shop.customers where email is null",
    "dup emails": "select lower(trim(email)), count(*) from shop.customers group by 1 having count(*)>1",
    "status values": "select status, count(*) from shop.orders group by 1",
    "bad qty": "select count(*) from shop.order_items where quantity <= 0",
    "bad discount": "select count(*) from shop.order_items where discount_pct < 0 or discount_pct > 100",
}

engine = source_engine()
with engine.connect() as conn:
    for name, q in checks.items():
        print(name)
        print(pd.read_sql(text(q), conn))
        print()
engine.dispose()