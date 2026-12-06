from sqlalchemy import text


def open_table_stream(source_conn, table: str, primary_key: str):
    """
    Start a streaming read of shop.<table>.
    stream_results=True uses a server-side cursor, so rows are fetched
    in chunks instead of being loaded into memory all at once.
    Returns the result object; the caller reads it with .partitions(n).
    """
    query = text(f"select * from shop.{table} order by {primary_key}")
    return source_conn.execute(query, execution_options={"stream_results": True})