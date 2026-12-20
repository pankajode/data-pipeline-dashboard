"""Dashboard server: static HTML/JS + JSON API over the warehouse.

Standard library only. Run the pipeline first, then:
    python server.py            # http://localhost:8000
"""
from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from pipeline import metrics
from pipeline.config import Config

ROOT = Path(__file__).resolve().parent
DASHBOARD = ROOT / "dashboard"
CONFIG = Config.from_env()

API = {
    "/api/summary": metrics.summary,
    "/api/daily": metrics.daily,
    "/api/top-products": metrics.top_products,
    "/api/by-category": metrics.revenue_by_category,
    "/api/by-country": metrics.revenue_by_country,
    "/api/quality": metrics.quality,
    "/api/quarantine": metrics.quarantine,
}


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, content_type: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status: int = 200):
        self._send(json.dumps(payload).encode(), "application/json", status)

    def do_GET(self):  # noqa: N802 (http.server API)
        path = urlparse(self.path).path
        if path == "/health":
            return self._json({"status": "ok", "database_exists": CONFIG.database.exists()})
        if path in API:
            if not CONFIG.database.exists():
                return self._json({"error": "warehouse not built; run: python -m pipeline.run"}, 503)
            conn = metrics.open_readonly(CONFIG.database)
            try:
                return self._json(API[path](conn))
            finally:
                conn.close()
        file = DASHBOARD / ("index.html" if path == "/" else path.lstrip("/"))
        if file.is_file() and DASHBOARD in file.resolve().parents:
            return self._send(file.read_bytes(),
                              mimetypes.guess_type(file)[0] or "text/plain")
        return self._json({"error": "not found"}, 404)

    def log_message(self, *args):  # keep stdout clean
        pass


if __name__ == "__main__":
    print(f"Dashboard on http://{CONFIG.host}:{CONFIG.port} (db: {CONFIG.database})")
    ThreadingHTTPServer((CONFIG.host, CONFIG.port), Handler).serve_forever()
