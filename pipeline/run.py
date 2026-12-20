"""Pipeline entry point: extract -> validate -> transform -> load.

Usage:  python -m pipeline.run [--orders PATH] [--events PATH] [--db PATH]
Exit code is non-zero when the data-quality score falls below the
configured threshold, so schedulers and CI fail loudly on bad data.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone

from .config import Config
from .extract import read_api_json, read_csv
from .load import connect, load_all
from .transform import build_dimensions, daily_sales, transform_order
from .validate import validate_orders


def run_pipeline(config: Config) -> dict:
    started = time.time()
    conn = connect(config.database)
    cursor = conn.execute(
        "INSERT INTO pipeline_runs (started_at) VALUES (?)",
        (datetime.now(timezone.utc).isoformat(),))
    run_id = cursor.lastrowid
    conn.commit()
    try:
        raw_orders = read_csv(config.orders_csv)
        raw_events = read_api_json(config.events_json)
        valid, quarantined, quality = validate_orders(raw_orders)
        orders = [transform_order(r) for r in valid]
        customers, products = build_dimensions(orders)
        events = [{"event_id": str(e["event_id"]), "event_type": str(e["event_type"]),
                   "product": str(e["product"]), "occurred_at": str(e["occurred_at"])}
                  for e in raw_events if e.get("event_id")]
        load_all(conn, orders=orders, customers=customers, products=products,
                 daily=daily_sales(orders), events=events,
                 quarantined=quarantined, quality=quality, run_id=run_id)
        score = round(len(valid) / len(raw_orders), 4) if raw_orders else 1.0
        status = "success" if score >= config.quality_threshold else "quality_gate_failed"
        conn.execute(
            "UPDATE pipeline_runs SET finished_at=?, rows_read=?, rows_loaded=?, "
            "rows_quarantined=?, quality_score=?, status=? WHERE run_id=?",
            (datetime.now(timezone.utc).isoformat(), len(raw_orders), len(orders),
             len(quarantined), score, status, run_id))
        conn.commit()
        return {"run_id": run_id, "status": status, "rows_read": len(raw_orders),
                "rows_loaded": len(orders), "rows_quarantined": len(quarantined),
                "events_loaded": len(events), "quality_score": score,
                "quality_checks": quality,
                "duration_seconds": round(time.time() - started, 3),
                "database": str(config.database)}
    except Exception:
        conn.execute("UPDATE pipeline_runs SET status='failed', finished_at=? WHERE run_id=?",
                     (datetime.now(timezone.utc).isoformat(), run_id))
        conn.commit()
        raise
    finally:
        conn.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the ETL pipeline once.")
    parser.add_argument("--orders"), parser.add_argument("--events")
    parser.add_argument("--db"), parser.add_argument("--threshold", type=float)
    args = parser.parse_args(argv)
    base = Config.from_env()
    from dataclasses import replace
    from pathlib import Path
    config = replace(
        base,
        orders_csv=Path(args.orders) if args.orders else base.orders_csv,
        events_json=Path(args.events) if args.events else base.events_json,
        database=Path(args.db) if args.db else base.database,
        quality_threshold=args.threshold if args.threshold is not None else base.quality_threshold)
    result = run_pipeline(config)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
