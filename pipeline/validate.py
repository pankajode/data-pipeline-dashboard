"""Validation and data-quality checks.

Every check is a small pure function returning a list of issue strings.
Rows with any issue are quarantined (never silently dropped) and every
check outcome is recorded so the dashboard can show quality over time.
"""
from __future__ import annotations

import re
from datetime import date

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_STATUSES = {"completed", "pending", "refunded", "cancelled"}
REQUIRED_FIELDS = [
    "order_id", "order_date", "customer_id", "customer_email",
    "country", "product", "category", "quantity", "unit_price", "status",
]


def _is_number(value) -> bool:
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def check_required(row: dict) -> list[str]:
    return [f"missing:{f}" for f in REQUIRED_FIELDS if not str(row.get(f, "")).strip()]


def check_types_and_ranges(row: dict) -> list[str]:
    issues = []
    if not _is_number(row.get("quantity")) or float(row["quantity"]) <= 0:
        issues.append("quantity:not_positive_number")
    elif float(row["quantity"]) != int(float(row["quantity"])):
        issues.append("quantity:not_integer")
    if not _is_number(row.get("unit_price")) or float(row["unit_price"]) < 0:
        issues.append("unit_price:negative_or_invalid")
    discount = row.get("discount_pct") or 0
    if not _is_number(discount) or not 0 <= float(discount) <= 100:
        issues.append("discount_pct:out_of_range_0_100")
    return issues


def check_formats(row: dict) -> list[str]:
    issues = []
    if row.get("customer_email") and not EMAIL_RE.match(str(row["customer_email"])):
        issues.append("customer_email:invalid_format")
    try:
        parsed = date.fromisoformat(str(row.get("order_date", "")))
        if parsed > date.today():
            issues.append("order_date:in_future")
    except ValueError:
        issues.append("order_date:invalid_iso_date")
    if str(row.get("status", "")).strip().lower() not in VALID_STATUSES:
        issues.append("status:unknown_value")
    return issues


ROW_CHECKS = {
    "required_fields": check_required,
    "types_and_ranges": check_types_and_ranges,
    "formats": check_formats,
}


def validate_orders(rows: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Return (valid_rows, quarantined_rows, check_results).

    quarantined rows carry an ``_issues`` list; check_results summarises
    pass/fail counts per named check for the quality report.
    """
    valid, quarantined = [], []
    stats = {name: {"check": name, "passed": 0, "failed": 0} for name in ROW_CHECKS}
    stats["unique_order_id"] = {"check": "unique_order_id", "passed": 0, "failed": 0}
    seen_ids: set[str] = set()

    for row in rows:
        issues: list[str] = []
        for name, fn in ROW_CHECKS.items():
            found = fn(row)
            stats[name]["failed" if found else "passed"] += 1
            issues.extend(found)
        order_id = str(row.get("order_id", "")).strip()
        if order_id and order_id in seen_ids:
            issues.append("order_id:duplicate")
            stats["unique_order_id"]["failed"] += 1
        else:
            stats["unique_order_id"]["passed"] += 1
            seen_ids.add(order_id)
        if issues:
            quarantined.append({**row, "_issues": issues})
        else:
            valid.append(row)
    return valid, quarantined, list(stats.values())
