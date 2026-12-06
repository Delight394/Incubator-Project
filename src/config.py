import os
from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()

def _url(prefix: str) -> URL:
    return URL.create(
        "postgresql+psycopg2",
        username=os.environ[f"{prefix}_USER"],
        password=os.environ[f"{prefix}_PASSWORD"],
        host=os.environ[f"{prefix}_HOST"],
        port=int(os.environ[f"{prefix}_PORT"]),
        database=os.environ[f"{prefix}_NAME"],
    )

SOURCE_URL = _url("SOURCE_DB")
WAREHOUSE_URL = _url("WAREHOUSE_DB")

# --- Pipeline settings ---
CHUNK_SIZE = 1000

# Source table -> primary key (listed in load order)
PRIMARY_KEYS = {
    "categories": "category_id",
    "products": "product_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}

# Load strategy per table
LOAD_MODES = {
    "categories": "full",
    "products": "full",
    "customers": "full",
    "addresses": "full",
    "orders": "incremental",
    "order_items": "incremental",
    "payments": "incremental",
}