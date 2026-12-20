"""Load stage: idempotent upserts into the SQLite warehouse.

Re-running the pipeline never duplicates facts: orders upsert on
order_id, dimensions and aggregates are rebuilt from the fact set,
and every run is recorded in pipeline_runs for observability.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"


def connect(database: Path) -> sqlite3.Connection:
    database.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(database)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    return conn


def _upsert(conn, table, rows, key):
    if not rows:
        return
    cols = list(rows[0])
    placeholders = ", ".join("?" * len(cols))
    updates = ", ".join(f"{c}=excluded.{c}" for c in cols if c != key)
    conn.executemany(
        f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders}) "
        f"ON CONFLICT({key}) DO UPDATE SET {updates}",
        [[row[c] for c in cols] for row in rows],
    )


def load_all(conn, *, orders, customers, products, daily, events,
             quarantined, quality, run_id) -> None:
    with conn:  # single transaction: all-or-nothing load
        _upsert(conn, "fact_orders", orders, "order_id")
        _upsert(conn, "dim_customers", customers, "customer_id")
        _upsert(conn, "dim_products", products, "product")
        _upsert(conn, "daily_sales", daily, "order_date")
        _upsert(conn, "product_events", events, "event_id")
        conn.executemany(
            "INSERT INTO quarantine (run_id, order_id, issues, raw_row) VALUES (?,?,?,?)",
            [(run_id, str(q.get("order_id", "")), json.dumps(q["_issues"]),
              json.dumps({k: v for k, v in q.items() if k != "_issues"}))
             for q in quarantined],
        )
        conn.executemany(
            "INSERT INTO data_quality_results (run_id, check_name, passed, failed) "
            "VALUES (?,?,?,?)",
            [(run_id, q["check"], q["passed"], q["failed"]) for q in quality],
        )
