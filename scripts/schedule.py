"""Tiny scheduler: run the pipeline on an interval (cron alternative).

Examples:
    python scripts/schedule.py --once
    python scripts/schedule.py --interval 3600      # every hour
    # or real cron:  0 * * * *  cd /app && python -m pipeline.run
"""
from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.config import Config          # noqa: E402
from pipeline.run import run_pipeline       # noqa: E402

_stop = False


def _handle_signal(signum, frame):  # graceful shutdown for Docker/systemd
    global _stop
    _stop = True


def main() -> int:
    parser = argparse.ArgumentParser(description="Schedule pipeline runs.")
    parser.add_argument("--interval", type=int, default=3600, help="seconds between runs")
    parser.add_argument("--once", action="store_true", help="run once and exit")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)
    config = Config.from_env()
    while not _stop:
        result = run_pipeline(config)
        print(f"run {result['run_id']}: {result['status']} "
              f"loaded={result['rows_loaded']} quarantined={result['rows_quarantined']} "
              f"quality={result['quality_score']}", flush=True)
        if args.once:
            return 0 if result["status"] == "success" else 1
        for _ in range(args.interval):
            if _stop:
                break
            time.sleep(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
