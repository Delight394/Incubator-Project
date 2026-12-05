from sqlalchemy import text
from src.db import source_engine

engine = source_engine()
with engine.connect() as conn:
    print(conn.execute(text("select count(*) from shop.customers")).scalar())
engine.dispose()