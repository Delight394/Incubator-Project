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