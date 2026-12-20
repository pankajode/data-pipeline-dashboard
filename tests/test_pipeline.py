"""Unit + integration tests (stdlib unittest, no network, temp dirs)."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import metrics                      # noqa: E402
from pipeline.config import Config                # noqa: E402
from pipeline.extract import read_api_json, read_csv  # noqa: E402
from pipeline.load import connect                 # noqa: E402
from pipeline.run import run_pipeline             # noqa: E402
from pipeline.transform import build_dimensions, daily_sales, transform_order  # noqa: E402
from pipeline.validate import validate_orders     # noqa: E402

GOOD = {"order_id": "ORD-1", "order_date": "2026-01-15", "customer_id": "CUST-1",
        "customer_email": "a@example.com", "country": "United States",
        "product": "Yoga Mat", "category": "fitness", "quantity": "2",
        "unit_price": "30.00", "discount_pct": "10", "status": "completed"}


class TestValidate(unittest.TestCase):
    def test_good_row_passes(self):
        valid, quarantined, _ = validate_orders([GOOD])
        self.assertEqual((len(valid), len(quarantined)), (1, 0))

    def test_dirty_rows_quarantined_with_reasons(self):
        bad_email = {**GOOD, "order_id": "ORD-2", "customer_email": "nope"}
        duplicate = dict(GOOD)
        negative = {**GOOD, "order_id": "ORD-3", "quantity": "-1"}
        valid, quarantined, quality = validate_orders([GOOD, bad_email, duplicate, negative])
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(quarantined), 3)
        issues = [i for q in quarantined for i in q["_issues"]]
        self.assertIn("customer_email:invalid_format", issues)
        self.assertIn("order_id:duplicate", issues)
        self.assertTrue(any(i.startswith("quantity:") for i in issues))
        self.assertEqual({q["check"] for q in quality},
                         {"required_fields", "types_and_ranges", "formats", "unique_order_id"})


class TestTransform(unittest.TestCase):
    def test_revenue_and_normalisation(self):
        order = transform_order(GOOD)
        self.assertEqual(order["country"], "US")
        self.assertEqual(order["category"], "Fitness")
        self.assertEqual(order["gross_amount"], 60.0)
        self.assertEqual(order["revenue"], 54.0)  # 10% discount applied

    def test_refund_recognises_zero_revenue(self):
        order = transform_order({**GOOD, "status": "refunded"})
        self.assertEqual(order["revenue"], 0.0)
        self.assertEqual(order["gross_amount"], 60.0)  # still auditable

    def test_dimensions_and_daily_aggregate(self):
        orders = [transform_order(GOOD),
                  transform_order({**GOOD, "order_id": "ORD-9", "order_date": "2026-01-16"})]
        customers, products = build_dimensions(orders)
        self.assertEqual(customers[0]["orders"], 2)
        self.assertEqual(products[0]["units_sold"], 4)
        self.assertEqual([d["revenue"] for d in daily_sales(orders)], [54.0, 54.0])


class TestEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.orders_csv = root / "orders.csv"
        rows = [GOOD, {**GOOD, "order_id": "ORD-2", "customer_email": "bad"}]
        with self.orders_csv.open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(GOOD))
            writer.writeheader()
            writer.writerows(rows)
        self.events_json = root / "events.json"
        self.events_json.write_text(json.dumps({"results": [
            {"event_id": "EVT-1", "event_type": "page_view",
             "product": "Yoga Mat", "occurred_at": "2026-01-15"}]}))
        self.config = Config(orders_csv=self.orders_csv, events_json=self.events_json,
                             database=root / "warehouse.db", quality_threshold=0.4)

    def tearDown(self):
        self.tmp.cleanup()

    def test_extract_readers(self):
        self.assertEqual(len(read_csv(self.orders_csv)), 2)
        self.assertEqual(read_api_json(self.events_json)[0]["event_id"], "EVT-1")

    def test_run_loads_quarantines_and_is_idempotent(self):
        first = run_pipeline(self.config)
        self.assertEqual((first["rows_loaded"], first["rows_quarantined"]), (1, 1))
        self.assertEqual(first["status"], "success")
        run_pipeline(self.config)  # re-run must not duplicate facts
        conn = connect(self.config.database)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0], 1)
        summary = metrics.summary(conn)
        self.assertEqual(summary["revenue"], 54.0)
        self.assertEqual(summary["last_run"]["run_id"], 2)
        self.assertEqual(len(metrics.quality(conn)), 4)
        self.assertEqual(len(metrics.quarantine(conn)), 2)  # one per run, kept for audit
        conn.close()

    def test_quality_gate_fails_on_dirty_data(self):
        strict = Config(orders_csv=self.config.orders_csv,
                        events_json=self.config.events_json,
                        database=self.config.database, quality_threshold=0.99)
        self.assertEqual(run_pipeline(strict)["status"], "quality_gate_failed")


if __name__ == "__main__":
    unittest.main()
