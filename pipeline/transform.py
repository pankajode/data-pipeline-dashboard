"""Transform stage: normalise, enrich, and model valid rows.

Produces a small star schema: fact_orders plus dim_customers and
dim_products, and a daily_sales aggregate for the dashboard.
Only completed orders count toward revenue; refunded/cancelled orders
are kept in the fact table with zero recognised revenue so refunds stay
auditable instead of disappearing.
"""
from __future__ import annotations

from datetime import date

COUNTRY_ALIASES = {"usa": "US", "united states": "US", "u.s.": "US",
                   "india": "IN", "canada": "CA", "uk": "GB", "united kingdom": "GB"}


def normalise_country(value: str) -> str:
    text = str(value).strip()
    return COUNTRY_ALIASES.get(text.lower(), text.upper()[:2])


def transform_order(row: dict) -> dict:
    quantity = int(float(row["quantity"]))
    unit_price = round(float(row["unit_price"]), 2)
    discount_pct = float(row.get("discount_pct") or 0)
    gross = round(quantity * unit_price, 2)
    net = round(gross * (1 - discount_pct / 100), 2)
    status = str(row["status"]).strip().lower()
    order_date = date.fromisoformat(str(row["order_date"]))
    return {
        "order_id": str(row["order_id"]).strip(),
        "order_date": order_date.isoformat(),
        "year": order_date.year,
        "month": order_date.month,
        "weekday": order_date.strftime("%A"),
        "customer_id": str(row["customer_id"]).strip(),
        "customer_email": str(row["customer_email"]).strip().lower(),
        "country": normalise_country(row["country"]),
        "product": str(row["product"]).strip(),
        "category": str(row["category"]).strip().title(),
        "quantity": quantity,
        "unit_price": unit_price,
        "discount_pct": discount_pct,
        "gross_amount": gross,
        "revenue": net if status == "completed" else 0.0,
        "status": status,
    }


def build_dimensions(orders: list[dict]) -> tuple[list[dict], list[dict]]:
    customers, products = {}, {}
    for o in orders:
        c = customers.setdefault(o["customer_id"], {
            "customer_id": o["customer_id"], "email": o["customer_email"],
            "country": o["country"], "orders": 0, "lifetime_revenue": 0.0,
            "first_order": o["order_date"], "last_order": o["order_date"]})
        c["orders"] += 1
        c["lifetime_revenue"] = round(c["lifetime_revenue"] + o["revenue"], 2)
        c["first_order"] = min(c["first_order"], o["order_date"])
        c["last_order"] = max(c["last_order"], o["order_date"])
        p = products.setdefault(o["product"], {
            "product": o["product"], "category": o["category"],
            "units_sold": 0, "revenue": 0.0})
        if o["status"] == "completed":
            p["units_sold"] += o["quantity"]
            p["revenue"] = round(p["revenue"] + o["revenue"], 2)
    for c in customers.values():  # simple RFM-style segment
        c["segment"] = ("champion" if c["lifetime_revenue"] >= 1000 else
                        "loyal" if c["orders"] >= 3 else "new")
    return list(customers.values()), list(products.values())


def daily_sales(orders: list[dict]) -> list[dict]:
    by_day: dict[str, dict] = {}
    for o in orders:
        d = by_day.setdefault(o["order_date"], {
            "order_date": o["order_date"], "orders": 0, "units": 0, "revenue": 0.0})
        d["orders"] += 1
        if o["status"] == "completed":
            d["units"] += o["quantity"]
            d["revenue"] = round(d["revenue"] + o["revenue"], 2)
    return [by_day[k] for k in sorted(by_day)]
