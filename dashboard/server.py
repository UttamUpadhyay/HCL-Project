"""Lightweight HTTP server for the Personal Expense Tracker interactive dashboard."""

from __future__ import annotations

import csv
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"


def _read_csv_records(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_dashboard_payload() -> dict[str, object]:
    """Load processed CSVs and data-quality JSON for the frontend dashboard."""
    quality_path = REPORTS_DIR / "data_quality_report.json"
    quality = json.loads(quality_path.read_text(encoding="utf-8")) if quality_path.exists() else {}

    return {
        "expenses": _read_csv_records(PROCESSED_DIR / "cleaned_expenses.csv"),
        "budgets": _read_csv_records(PROCESSED_DIR / "pbi_budgets.csv"),
        "monthly_summary": _read_csv_records(PROCESSED_DIR / "monthly_summary.csv"),
        "category_summary": _read_csv_records(PROCESSED_DIR / "category_summary.csv"),
        "budget_comparison": _read_csv_records(PROCESSED_DIR / "budget_comparison.csv"),
        "payment_summary": _read_csv_records(PROCESSED_DIR / "payment_method_summary.csv"),
        "dim_months": _read_csv_records(PROCESSED_DIR / "dim_months.csv"),
        "dim_categories": _read_csv_records(PROCESSED_DIR / "dim_categories.csv"),
        "quality": quality,
    }


class DashboardHandler(BaseHTTPRequestHandler):
    """Serve static dashboard assets and the /api/dashboard-data JSON endpoint."""

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        route = parsed.path

        if route == "/api/dashboard-data":
            payload = json.dumps(load_dashboard_payload()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return

        if route in ("/", ""):
            target = DASHBOARD_DIR / "index.html"
        else:
            rel = route.lstrip("/")
            target = (DASHBOARD_DIR / rel).resolve()
            if DASHBOARD_DIR not in target.parents and target != DASHBOARD_DIR:
                self.send_error(403, "Forbidden")
                return

        if not target.is_file():
            self.send_error(404, "Not Found")
            return

        content_type, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:
        return


def serve(host: str = "127.0.0.1", port: int = 8050) -> None:
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    print(f"Personal Expense Tracker Dashboard running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down dashboard server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
