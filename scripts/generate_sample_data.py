"""Generate deterministic sample data (seeded) — no downloads, no keys.

~4% of rows are deliberately dirty (bad email, duplicate id, negative
quantity, unknown status, future date) so validation, quarantine, and
the quality gate are visible on the very first run.
"""
from __future__ import annotations

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS = [
    ("Wireless Headphones", "Electronics", 79.99), ("Mechanical Keyboard", "Electronics", 129.00),
    ("USB-C Hub", "Electronics", 49.50), ("Standing Desk", "Furniture", 399.00),
    ("Ergonomic Chair", "Furniture", 249.99), ("Notebook Set", "Stationery", 18.25),
    ("Gel Pens 12-Pack", "Stationery", 12.99), ("Yoga Mat", "Fitness", 34.95),
    ("Dumbbell Pair", "Fitness", 59.00), ("Water Bottle", "Fitness", 22.50),
]
COUNTRIES = ["US", "United States", "India", "CA", "UK", "US", "US"]


def main(rows: int = 240) -> None:
    rng = random.Random(42)
    start = date.today() - timedelta(days=89)
    customers = [(f"CUST-{i:03d}", f"customer{i}@example.com") for i in range(1, 61)]
    orders = []
    for i in range(1, rows + 1):
        product, category, price = rng.choice(PRODUCTS)
        customer_id, email = rng.choice(customers)
        orders.append({
            "order_id": f"ORD-{1000 + i}",
            "order_date": (start + timedelta(days=rng.randrange(90))).isoformat(),
            "customer_id": customer_id, "customer_email": email,
            "country": rng.choice(COUNTRIES), "product": product, "category": category,
            "quantity": rng.choice([1, 1, 1, 2, 2, 3]),
            "unit_price": price, "discount_pct": rng.choice([0, 0, 0, 5, 10, 15]),
            "status": rng.choices(["completed", "pending", "refunded", "cancelled"],
                                  weights=[82, 8, 6, 4])[0],
        })
    # Deliberately dirty rows to exercise data-quality checks.
    orders[10]["customer_email"] = "not-an-email"
    orders[25]["order_id"] = orders[24]["order_id"]          # duplicate
    orders[40]["quantity"] = -2                               # invalid quantity
    orders[55]["status"] = "shipped-ish"                      # unknown status
    orders[70]["order_date"] = (date.today() + timedelta(days=30)).isoformat()  # future
    orders[85]["unit_price"] = ""                             # missing price
    orders[100]["discount_pct"] = 150                         # out of range
    orders[120]["customer_email"] = ""                        # missing email

    out_csv = ROOT / "data" / "sample" / "sales_orders.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(orders[0]))
        writer.writeheader()
        writer.writerows(orders)

    events = [{"event_id": f"EVT-{i:04d}",
               "event_type": rng.choice(["page_view", "add_to_cart", "checkout_start"]),
               "product": rng.choice(PRODUCTS)[0],
               "occurred_at": (start + timedelta(days=rng.randrange(90))).isoformat()}
              for i in range(1, 121)]
    (ROOT / "data" / "sample" / "product_events.json").write_text(
        json.dumps({"page": 1, "total": len(events), "results": events}, indent=2),
        encoding="utf-8")
    print(f"Wrote {len(orders)} orders and {len(events)} events to {out_csv.parent}")


if __name__ == "__main__":
    main()
