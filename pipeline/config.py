"""Pipeline configuration from environment variables with offline defaults."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Config:
    orders_csv: Path = ROOT / "data" / "sample" / "sales_orders.csv"
    events_json: Path = ROOT / "data" / "sample" / "product_events.json"
    database: Path = ROOT / "data" / "warehouse.db"
    quality_threshold: float = 0.90  # minimum share of rows that must pass
    host: str = "0.0.0.0"
    port: int = 8000

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            orders_csv=Path(os.getenv("ORDERS_CSV", cls.orders_csv)),
            events_json=Path(os.getenv("EVENTS_JSON", cls.events_json)),
            database=Path(os.getenv("DATABASE_PATH", cls.database)),
            quality_threshold=float(os.getenv("QUALITY_THRESHOLD", cls.quality_threshold)),
            host=os.getenv("HOST", cls.host),
            port=int(os.getenv("PORT", cls.port)),
        )
