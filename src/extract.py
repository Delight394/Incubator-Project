from sqlalchemy import text


def open_table_stream(source_conn, table: str, primary_key: str,
                      since=None, until=None):
    """
    Stream rows of shop.<table> using a server-side cursor.
    since: only rows with updated_at >= since (incremental)
    until: only rows with updated_at <= until (cap at run start time)
    With both None, the whole table is read (full load).
    """
    conditions = []
    params = {}
    if since is not None:
        conditions.append("updated_at >= :since")
        params["since"] = since
    if until is not None:
        conditions.append("updated_at <= :until")
        params["until"] = until

    where = f"where {' and '.join(conditions)}" if conditions else ""
    query = text(f"select * from shop.{table} {where} order by {primary_key}")
    return source_conn.execute(query, params, execution_options={"stream_results": True})