from datetime import datetime, timezone

from sqlalchemy import text

from src.config import CHUNK_SIZE, PRIMARY_KEYS
from src.extract import open_table_stream


def build_upsert(table: str, columns: list[str], primary_key: str):
    """INSERT ... ON CONFLICT DO UPDATE: re-running never creates duplicates."""
    col_list = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    updates = ", ".join(f"{c} = excluded.{c}" for c in columns if c != primary_key)
    return text(
        f"insert into staging.{table} ({col_list}) values ({placeholders}) "
        f"on conflict ({primary_key}) do update set {updates}, _loaded_at = now()"
    )


def write_run_log(wh_engine, table, load_type, started, status,
                  rows_read, rows_loaded, error):
    """Record one row per table per run. Uses its own transaction so a failed
    load is still logged."""
    with wh_engine.begin() as conn:
        conn.execute(
            text("""
                insert into etl.pipeline_run_log
                    (table_name, load_type, started_at, finished_at,
                     status, rows_read, rows_loaded, error_message)
                values
                    (:table_name, :load_type, :started_at, :finished_at,
                     :status, :rows_read, :rows_loaded, :error_message)
            """),
            {
                "table_name": table,
                "load_type": load_type,
                "started_at": started,
                "finished_at": datetime.now(timezone.utc),
                "status": status,
                "rows_read": rows_read,
                "rows_loaded": rows_loaded,
                "error_message": error,
            },
        )


def full_load_table(source_engine, wh_engine, table: str, logger) -> int:
    """Copy one whole source table into staging. Returns rows loaded."""
    primary_key = PRIMARY_KEYS[table]
    started = datetime.now(timezone.utc)
    rows_read = 0
    rows_loaded = 0
    status = "success"
    error = None

    logger.info(f"[{table}] full load started")

    try:
        # Context managers guarantee both connections are closed.
        # wh_engine.begin() = one transaction: all chunks commit together,
        # or nothing is written if something fails.
        with source_engine.connect() as src, wh_engine.begin() as wh:
            result = open_table_stream(src, table, primary_key)
            columns = list(result.keys())
            upsert = build_upsert(table, columns, primary_key)

            for part in result.partitions(CHUNK_SIZE):
                records = [dict(row._mapping) for row in part]
                rows_read += len(records)
                wh.execute(upsert, records)
                rows_loaded += len(records)
                logger.info(f"[{table}] chunk loaded ({rows_loaded} rows so far)")

        logger.info(f"[{table}] full load finished: read={rows_read}, loaded={rows_loaded}")

    except Exception as exc:
        status = "failed"
        error = str(exc)[:1000]
        rows_loaded = 0          # transaction rolled back, nothing was written
        logger.error(f"[{table}] FAILED: {error}")

    finally:
        write_run_log(wh_engine, table, "full", started, status,
                      rows_read, rows_loaded, error)

    if status == "failed":
        raise RuntimeError(f"Load failed for {table}: {error}")
    return rows_loaded