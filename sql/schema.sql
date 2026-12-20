-- Star-schema warehouse (SQLite). Safe to re-run: loads use upserts.
CREATE TABLE IF NOT EXISTS fact_orders (
    order_id       TEXT PRIMARY KEY,
    order_date     TEXT NOT NULL,
    year           INTEGER NOT NULL,
    month          INTEGER NOT NULL,
    weekday        TEXT NOT NULL,
    customer_id    TEXT NOT NULL,
    customer_email TEXT NOT NULL,
    country        TEXT NOT NULL,
    product        TEXT NOT NULL,
    category       TEXT NOT NULL,
    quantity       INTEGER NOT NULL,
    unit_price     REAL NOT NULL,
    discount_pct   REAL NOT NULL DEFAULT 0,
    gross_amount   REAL NOT NULL,
    revenue        REAL NOT NULL,
    status         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_date ON fact_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_customer ON fact_orders(customer_id);

CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id      TEXT PRIMARY KEY,
    email            TEXT NOT NULL,
    country          TEXT NOT NULL,
    orders           INTEGER NOT NULL,
    lifetime_revenue REAL NOT NULL,
    first_order      TEXT NOT NULL,
    last_order       TEXT NOT NULL,
    segment          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_products (
    product    TEXT PRIMARY KEY,
    category   TEXT NOT NULL,
    units_sold INTEGER NOT NULL,
    revenue    REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_sales (
    order_date TEXT PRIMARY KEY,
    orders     INTEGER NOT NULL,
    units      INTEGER NOT NULL,
    revenue    REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS product_events (
    event_id   TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    product    TEXT NOT NULL,
    occurred_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quarantine (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id     INTEGER NOT NULL,
    order_id   TEXT,
    issues     TEXT NOT NULL,
    raw_row    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS data_quality_results (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id    INTEGER NOT NULL,
    check_name TEXT NOT NULL,
    passed    INTEGER NOT NULL,
    failed    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at      TEXT NOT NULL,
    finished_at     TEXT,
    rows_read       INTEGER NOT NULL DEFAULT 0,
    rows_loaded     INTEGER NOT NULL DEFAULT 0,
    rows_quarantined INTEGER NOT NULL DEFAULT 0,
    quality_score   REAL,
    status          TEXT NOT NULL DEFAULT 'running'
);
