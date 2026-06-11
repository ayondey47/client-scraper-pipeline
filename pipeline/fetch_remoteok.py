"""Fetch job listings from the RemoteOK public API (or the checked-in fixture)."""
import json
from pathlib import Path

import requests

API_URL = "https://remoteok.com/api"
FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "remoteok_sample.json"
HEADERS = {"User-Agent": "client-scraper-pipeline/1.0 (portfolio demo; contact: github.com/ayondey47)"}


def fetch_remoteok(offline: bool = False, limit: int | None = None) -> list[dict]:
    """Return raw job records. Element 0 of the API payload is a legal notice and is dropped."""
    if offline:
        payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    else:
        try:
            resp = requests.get(API_URL, headers=HEADERS, timeout=30)
            resp.raise_for_status()
            payload = resp.json()
        except (requests.RequestException, ValueError) as exc:
            raise RuntimeError(
                f"RemoteOK fetch failed ({exc}). Re-run with --offline to use the bundled fixture."
            ) from exc

    records = [r for r in payload if "position" in r]  # drops the legal-notice element
    for r in records:
        r["source"] = "remoteok"
    return records[:limit] if limit else records
