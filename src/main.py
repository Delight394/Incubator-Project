import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text

from src.config import LOAD_MODES, PRIMARY_KEYS
from src.db import get_source_engine, get_warehouse_engine
from src.load import load_table, write_run_log
from src.logger import get_logger
from src.retry import with_retries


def check_connection(engine):
    with engine.connect() as conn:
        conn.execute(text("select 1"))


def main() -> int:
    logger = get_logger()
    run_started = datetime.now(timezone.utc)
    logger.info("=" * 50)
    logger.info("Pipeline run started")

    source_engine = get_source_engine()
    wh_engine = get_warehouse_engine()

    succeeded, failed = [], []

    try:
        # Pre-flight: fail once, clearly, instead of failing on every table
        try:
            with_retries(lambda: check_connection(source_engine), logger, "source connection")
            with_retries(lambda: check_connection(wh_engine), logger, "warehouse connection")
        except Exception as exc:
            logger.error(f"Pre-flight check failed. Run aborted: {str(exc)[:200]}")
            write_run_log(wh_engine, "_pipeline", "preflight", run_started, "failed",
                          0, 0, str(exc)[:1000], logger)
            return 1

        for table in PRIMARY_KEYS:
            try:
                with_retries(
                    lambda t=table: load_table(source_engine, wh_engine, t, LOAD_MODES[t], logger),
                    logger,
                    f"load {table}",
                )
                succeeded.append(table)
            except Exception:
                failed.append(table)   # already logged; continue with the next table
    finally:
        source_engine.dispose()
        wh_engine.dispose()

    logger.info(f"Pipeline run finished: {len(succeeded)} succeeded, {len(failed)} failed")
    if failed:
        logger.error(f"Failed tables: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())