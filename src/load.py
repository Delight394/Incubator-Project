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


def get_watermark(wh_conn, table: str):
    """Latest updated_at we have successfully loaded, or None on the first run."""
    row = wh_conn.execute(
        text("select last_successful_updated_at from etl.watermark where table_name = :t"),
        {"t": table},
    ).fetchone()
    return row[0] if row else None


def save_watermark(wh_conn, table: str, value, run_time):
    wh_conn.execute(
        text("""
            insert into etl.watermark (table_name, last_successful_updated_at, last_run_at)
            values (:t, :v, :r)
            on conflict (table_name) do update
            set last_successful_updated_at = excluded.last_successful_updated_at,
                last_run_at = excluded.last_run_at
        """),
        {"t": table, "v": value, "r": run_time},
    )


def write_run_log(wh_engine, table, load_type, started, status,
                  rows_read, rows_loaded, error, logger):
    """
    One row per table per attempt, in its own transaction.
    Safe: if the warehouse itself is down, this logs a warning to the log file
    instead of raising and hiding the real error.
    """
    try:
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
    except Exception as exc:
        logger.warning(
            f"[{table}] could not write to etl.pipeline_run_log "
            f"(warehouse unreachable?): {str(exc)[:150]}"
        )


def load_table(source_engine, wh_engine, table: str, mode: str, logger) -> int:
    """Load one table, 'full' or 'incremental'. Re-raises the original error on failure."""
    primary_key = PRIMARY_KEYS[table]
    started = datetime.now(timezone.utc)   # also the upper cap for incremental reads
    rows_read = 0
    rows_loaded = 0
    status = "success"
    error = None

    logger.info(f"[{table}] {mode} load started")

    try:
        # One warehouse transaction: data + watermark commit together or not at all.
        with source_engine.connect() as src, wh_engine.begin() as wh:
            since = None
            until = None
            if mode == "incremental":
                since = get_watermark(wh, table)
                until = started
                logger.info(f"[{table}] reading rows updated from {since} up to {until}")

            result = open_table_stream(src, table, primary_key, since, until)
            columns = list(result.keys())
            upsert = build_upsert(table, columns, primary_key)

            max_seen = since
            for part in result.partitions(CHUNK_SIZE):
                records = [dict(row._mapping) for row in part]
                rows_read += len(records)
                wh.execute(upsert, records)
                rows_loaded += len(records)

                if mode == "incremental":
                    seen = [r["updated_at"] for r in records if r["updated_at"] is not None]
                    if seen:
                        chunk_max = max(seen)
                        max_seen = chunk_max if max_seen is None else max(max_seen, chunk_max)

                logger.info(f"[{table}] chunk loaded ({rows_loaded} rows so far)")

            if mode == "incremental":
                save_watermark(wh, table, max_seen, started)
                logger.info(f"[{table}] watermark is now {max_seen}")

        logger.info(f"[{table}] {mode} load finished: read={rows_read}, loaded={rows_loaded}")
        return rows_loaded

    except Exception as exc:
        status = "failed"
        error = str(exc)[:1000]
        rows_loaded = 0   # transaction rolled back: nothing written, watermark not moved
        logger.error(f"[{table}] FAILED: {error[:200]}")
        raise             # keep the original error so the retry logic can judge it

    finally:
        write_run_log(wh_engine, table, mode, started, status,
                      rows_read, rows_loaded, error, logger)