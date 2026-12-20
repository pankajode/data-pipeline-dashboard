"""Read-side SQL for the dashboard API (see sql/queries.sql)."""
from __future__ import annotations

import sqlite3
from pathlib import Path


def _rows(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def summary(conn: sqlite3.Connection) -> dict:
    row = conn.execute("""
        SELECT COUNT(*) AS orders,
               COALESCE(SUM(revenue), 0) AS revenue,
               COALESCE(AVG(CASE WHEN status='completed' THEN revenue END), 0) AS avg_order_value,
               COUNT(DISTINCT customer_id) AS customers,
               SUM(status='refunded') AS refunds
        FROM fact_orders""").fetchone()
    last_run = conn.execute(
        "SELECT * FROM pipeline_runs ORDER BY run_id DESC LIMIT 1").fetchone()
    return {**dict(row), "revenue": round(row["revenue"], 2),
            "avg_order_value": round(row["avg_order_value"], 2),
            "last_run": dict(last_run) if last_run else None}


def daily(conn): return _rows(conn, "SELECT * FROM daily_sales ORDER BY order_date")


def top_products(conn, limit=5):
    return _rows(conn, "SELECT * FROM dim_products ORDER BY revenue DESC LIMIT ?", (limit,))


def revenue_by_category(conn):
    return _rows(conn, """SELECT category, COUNT(*) AS orders,
                          ROUND(SUM(revenue), 2) AS revenue
                          FROM fact_orders GROUP BY category ORDER BY revenue DESC""")


def revenue_by_country(conn):
    return _rows(conn, """SELECT country, COUNT(*) AS orders,
                          ROUND(SUM(revenue), 2) AS revenue
                          FROM fact_orders GROUP BY country ORDER BY revenue DESC""")


def quality(conn):
    return _rows(conn, """SELECT check_name, passed, failed FROM data_quality_results
                          WHERE run_id = (SELECT MAX(run_id) FROM data_quality_results)
                          ORDER BY check_name""")


def quarantine(conn, limit=20):
    return _rows(conn, "SELECT order_id, issues FROM quarantine ORDER BY id DESC LIMIT ?",
                 (limit,))


def open_readonly(database: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn
