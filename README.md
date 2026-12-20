# Data Pipeline Dashboard

![CI](https://github.com/pankajode/data-pipeline-dashboard/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Docker](https://img.shields.io/badge/docker-ready-2496ED)
![License](https://img.shields.io/badge/license-MIT-green)

A production-style **ETL pipeline + analytics dashboard** in pure Python
(standard library only — no installs, no API keys, works fully offline).
It ingests sales orders (CSV) and product events (API-shaped JSON),
validates them with data-quality checks, quarantines bad rows instead of
dropping them, loads a star-schema warehouse in SQLite, and serves a
dashboard with revenue KPIs, trends, and quality reporting.

![Dashboard](docs/dashboard.svg)

## Quick start

```bash
python -m pipeline.run     # extract → validate → transform → load
python server.py           # dashboard at http://localhost:8000
```

Sample run output:

```json
{ "run_id": 1, "status": "success", "rows_read": 240, "rows_loaded": 232,
  "rows_quarantined": 8, "events_loaded": 120, "quality_score": 0.9667 }
```

The sample data deliberately contains ~3% dirty rows (bad email, duplicate
order id, negative quantity, unknown status, future date…) so validation,
quarantine, and the quality gate are visible on the first run. Regenerate
it deterministically any time: `python scripts/generate_sample_data.py`.

With Docker:

```bash
docker compose up --build                       # pipeline + dashboard
docker compose --profile scheduled up           # + hourly scheduled ETL
```

## How it works

```mermaid
flowchart LR
    A[sales_orders.csv] --> C[Extract]
    B[product_events.json<br/>API-shaped] --> C
    C --> D[Validate<br/>quality checks]
    D -->|valid| E[Transform<br/>normalise + enrich]
    D -->|invalid| Q[(quarantine<br/>with reasons)]
    E --> F[(SQLite warehouse<br/>star schema)]
    F --> G[JSON API]
    G --> H[Dashboard]
    S[Scheduler<br/>interval / cron] -.-> C
```

- **Validation** — required fields, types & ranges, email/date/status
  formats, duplicate order ids. Every check's pass/fail counts are stored
  per run (`data_quality_results`).
- **Quality gate** — if the valid-row share drops below
  `QUALITY_THRESHOLD` (default 90%), the run fails loudly with a
  non-zero exit code for CI/schedulers.
- **Transform** — country/category/status normalisation, discount-aware
  revenue (only `completed` orders recognise revenue; refunds stay
  auditable), customer segmentation, daily aggregates.
- **Load** — idempotent upserts on `order_id` in a single transaction;
  re-running never duplicates facts. Every run is recorded in
  `pipeline_runs` for observability.
- **Warehouse** — `fact_orders`, `dim_customers`, `dim_products`,
  `daily_sales`, `product_events`, `quarantine` (see `sql/schema.sql`;
  analytical queries in `sql/queries.sql`).
- **Dashboard** — KPI cards, daily-revenue chart, top products,
  category/country breakdowns, quality checks, quarantined rows.
  Vanilla HTML/CSS/JS + canvas chart, no CDN.

## API

| Endpoint | Returns |
|---|---|
| `GET /health` | service + warehouse status |
| `GET /api/summary` | revenue, orders, AOV, customers, refunds, latest run |
| `GET /api/daily` | daily orders / units / revenue |
| `GET /api/top-products` | products ranked by revenue |
| `GET /api/by-category`, `/api/by-country` | revenue breakdowns |
| `GET /api/quality` | latest run's data-quality check results |
| `GET /api/quarantine` | recently quarantined rows with issue codes |

## Scheduling

```bash
python scripts/schedule.py --once            # single run
python scripts/schedule.py --interval 3600   # every hour, graceful SIGTERM
# or cron:  0 * * * *  cd /app && python -m pipeline.run
```

## Tests & CI

```bash
python -m unittest discover -s tests -v
```

8 tests cover validation/quarantine reasons, revenue rules, dimensions,
extract readers, end-to-end load, idempotent re-runs, and the quality
gate. GitHub Actions runs tests on Python 3.11/3.12, executes the
pipeline, and verifies idempotency.

## Configuration

All optional (see `.env.example`): `ORDERS_CSV`, `EVENTS_JSON`,
`DATABASE_PATH`, `QUALITY_THRESHOLD`, `HOST`, `PORT`.

## Project layout

```
pipeline/    extract · validate · transform · load · run · metrics · config
dashboard/   index.html · app.js · styles.css
sql/         schema.sql · queries.sql
scripts/     generate_sample_data.py · schedule.py
data/sample/ sales_orders.csv · product_events.json
tests/       test_pipeline.py
docs/        architecture.md · dashboard.svg
server.py    dashboard + JSON API (stdlib http.server)
```

## Roadmap

- [ ] Incremental loads with watermarks (only new/changed orders)
- [ ] Postgres target via the same load interface
- [ ] dbt-style SQL models for dimensions/aggregates
- [ ] Alerting webhook when the quality gate fails

## Author

**Pankaj Ode** — [GitHub](https://github.com/pankajode) ·
[LinkedIn](https://www.linkedin.com/in/pankajode/)

MIT licensed.
