# Failure and recovery demo

Run on 2026-12-06 against the real pipeline (`python src/main.py`).

| Experiment | What I broke | Expected | What happened |
|---|---|---|---|
| A | Wrong `SOURCE_DB_PASSWORD` | Fail fast, no retry | `permanent error, not retrying` at 15:19:08. Run aborted by the pre-flight check. `etl.pipeline_run_log` row 43 (`_pipeline`, `preflight`, `failed`). Watermarks unchanged |
| B | `WAREHOUSE_DB_PORT=5433` (nothing listening) | 3 attempts, waits of 5s and 10s | Attempt 1 failed at 15:21:36, attempt 2 at 15:21:45, gave up at 15:21:59. The run log table could not be written because the warehouse was down, so the failure exists only in `logs/pipeline_20261206.log` |
| C | Restored the correct port | Normal run | 7 tables succeeded, staging counts match the source, watermarks identical to before the failures |

## Why retries differ by error type

- Temporary errors (connection refused, timeouts) are retried 3 times, waiting 5s then 10s.
  The gap between warnings is the wait plus about 4s for the failed attempt itself on Windows.
- Permanent errors (wrong password, permission denied, missing database) are not retried.
  Repeating them cannot succeed and could trigger lockouts on the shared source server.

## How recovery works

Data and watermark are written in one transaction per table. A failed run rolls back both,
so the next run resumes from the last successful watermark. Upserts make any re-read safe.

## Where to look when a run fails

1. Console output or `logs/pipeline_<date>.log`: full detail, including retries
2. `python -m tests.show_log.py`: the `etl.pipeline_run_log` table (status, rows, error)
3. Exit code: `1` means failure (`echo $LASTEXITCODE` in PowerShell)