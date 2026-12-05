from sqlalchemy import create_engine
from .config import SOURCE_URL, WAREHOUSE_URL

def source_engine():
    return create_engine(SOURCE_URL, pool_pre_ping=True)

def warehouse_engine():
    return create_engine(WAREHOUSE_URL, pool_pre_ping=True)