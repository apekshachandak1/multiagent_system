"""
database/db.py
Handles PostgreSQL connection and query execution.
"""

import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Return a new PostgreSQL connection using env vars."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME", "ragdb"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def execute_query(sql: str) -> list[dict]:
    """
    Execute a SELECT SQL query and return rows as list of dicts.
    Raises on any DB error.
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            rows = cur.fetchall()
            return [dict(r) for r in rows]
    finally:
        conn.close()


def get_full_schema() -> dict:
    """
    Introspect the database and return a dict:
    { table_name: [{ column, type, nullable, fk_ref }] }
    """
    sql = """
    SELECT
        c.table_name,
        c.column_name,
        c.data_type,
        c.is_nullable,
        kcu.constraint_name,
        ccu.table_name  AS foreign_table,
        ccu.column_name AS foreign_column
    FROM information_schema.columns c
    LEFT JOIN information_schema.key_column_usage kcu
        ON c.table_name  = kcu.table_name
       AND c.column_name = kcu.column_name
       AND c.table_schema = kcu.table_schema
    LEFT JOIN information_schema.referential_constraints rc
        ON kcu.constraint_name = rc.constraint_name
       AND kcu.table_schema    = rc.constraint_schema
    LEFT JOIN information_schema.constraint_column_usage ccu
        ON rc.unique_constraint_name = ccu.constraint_name
    WHERE c.table_schema = 'public'
      AND c.table_name NOT LIKE 'v_%'
    ORDER BY c.table_name, c.ordinal_position;
    """
    rows = execute_query(sql)
    schema: dict = {}
    for row in rows:
        tbl = row["table_name"]
        if tbl not in schema:
            schema[tbl] = []
        col_info = {
            "column": row["column_name"],
            "type": row["data_type"],
            "nullable": row["is_nullable"],
        }
        if row["foreign_table"]:
            col_info["references"] = f"{row['foreign_table']}.{row['foreign_column']}"
        schema[tbl].append(col_info)
    return schema
