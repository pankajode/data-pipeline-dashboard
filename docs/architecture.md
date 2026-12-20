# Architecture

## Stages

| Stage | Module | Responsibility |
|---|---|---|
| Extract | `pipeline/extract.py` | Read orders CSV and API-shaped product-events JSON (paginated envelope) |
| Validate | `pipeline/validate.py` | Required fields, types/ranges, formats, duplicate ids; quarantine bad rows with reasons |
| Transform | `pipeline/transform.py` | Normalise country/category/status, compute revenue, build dimensions + daily aggregate |
| Load | `pipeline/load.py` | Idempotent upserts into SQLite star schema, one transaction |
| Serve | `server.py` + `pipeline/metrics.py` | JSON API + static dashboard |
| Schedule | `scripts/schedule.py` | Interval runner with graceful shutdown (or cron / Airflow in production) |

## Design decisions

- **Quarantine, never silently drop.** Bad rows land in `quarantine` with
  machine-readable issue codes (`customer_email:invalid_format`,
  `order_id:duplicate`, …) so source-system bugs are debuggable.
- **Quality gate.** Each run computes `valid / total`; below
  `QUALITY_THRESHOLD` (default 0.90) the run is marked
  `quality_gate_failed` and the CLI exits non-zero, so CI/schedulers alert.
- **Idempotent loads.** Facts upsert on `order_id`; re-running the same
  input produces the same warehouse. Dimensions/aggregates rebuild from facts.
- **Revenue recognition.** Only `completed` orders recognise revenue;
  refunded/cancelled orders stay in the fact table with `revenue = 0`
  and their gross amount intact for audit and refund-rate analysis.
- **Run observability.** `pipeline_runs` and `data_quality_results` record
  every run's counts, score, and per-check pass/fail — the dashboard reads
  the latest run from these tables.
- **Zero dependencies.** Python standard library only (`csv`, `json`,
  `sqlite3`, `http.server`, `unittest`), so it runs anywhere offline.

## Production swap-ins

| Here | Production |
|---|---|
| CSV / JSON files | S3 + REST APIs / Kafka |
| SQLite | Postgres / BigQuery / Snowflake |
| `scripts/schedule.py` | Airflow / Dagster / cron |
| Hand-rolled checks | Great Expectations / dbt tests |
| Static dashboard | Metabase / Looker / Grafana |
