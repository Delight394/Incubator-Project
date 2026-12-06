from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from src.config import SOURCE_DB, WAREHOUSE_DB


def _make_engine(cfg):
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=cfg["user"],
        password=cfg["password"],
        host=cfg["host"],
        port=int(cfg["port"]),
        database=cfg["name"],
    )
    return create_engine(
        url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 10},   # never hang on a dead server
    )


def get_source_engine():
    return _make_engine(SOURCE_DB)


def get_warehouse_engine():
    return _make_engine(WAREHOUSE_DB)