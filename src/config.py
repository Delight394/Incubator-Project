import os
from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()

SOURCE_DB = {
    "host": os.getenv("SOURCE_DB_HOST"),
    "port": os.getenv("SOURCE_DB_PORT"),
    "name": os.getenv("SOURCE_DB_NAME"),
    "user": os.getenv("SOURCE_DB_USER"),
    "password": os.getenv("SOURCE_DB_PASSWORD"),
}

WAREHOUSE_DB = {
    "host": os.getenv("WAREHOUSE_DB_HOST"),
    "port": os.getenv("WAREHOUSE_DB_PORT"),
    "name": os.getenv("WAREHOUSE_DB_NAME"),
    "user": os.getenv("WAREHOUSE_DB_USER"),
    "password": os.getenv("WAREHOUSE_DB_PASSWORD"),
}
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

# Retry settings
RETRY_ATTEMPTS = 3
RETRY_WAIT_SECONDS = 5   # wait = 5s after attempt 1, 10s after attempt 2