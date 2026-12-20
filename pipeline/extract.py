"""Extract stage: read CSV files and API-shaped JSON payloads from disk.

The JSON source mimics a paginated REST API response
({"page": 1, "results": [...]}) so swapping the file read for an HTTP
call later does not change downstream stages.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def read_api_json(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):  # paginated API envelope
        return list(payload.get("results", []))
    return list(payload)
