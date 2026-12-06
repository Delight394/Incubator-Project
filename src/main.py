import sys
from pathlib import Path

# Lets you run it as `python src/main.py` as well as `python -m src.main`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import PRIMARY_KEYS
from src.db import source_engine, warehouse_engine
from src.load import full_load_table
from src.logger import get_logger


def main() -> int:
    logger = get_logger()
    logger.info("=" * 50)
    logger.info("Pipeline run started")

    sourced_engine = source_engine()
    wh_engine = warehouse_engine()

    succeeded, failed = [], []

    try:
        for table in PRIMARY_KEYS:
            try:
                full_load_table(sourced_engine, wh_engine, table, logger)
                succeeded.append(table)
            except Exception:
                failed.append(table)   # already logged; continue with next table
    finally:
        sourced_engine.dispose()
        wh_engine.dispose()

    logger.info(f"Pipeline run finished: {len(succeeded)} succeeded, {len(failed)} failed")
    if failed:
        logger.error(f"Failed tables: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())