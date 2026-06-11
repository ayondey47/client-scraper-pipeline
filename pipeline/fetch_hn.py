"""Fetch job postings from the latest Hacker News "Who is hiring" thread via the Algolia API."""
import html
import json
import re
from pathlib import Path

import requests

SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"
ITEM_URL = "https://hn.algolia.com/api/v1/items/{id}"
FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "hn_sample.json"
HEADERS = {"User-Agent": "client-scraper-pipeline/1.0 (portfolio demo; contact: github.com/ayondey47)"}

_TAG_RE = re.compile(r"<[^>]+>")
_SALARY_HINT = re.compile(r"[$€£]|\d{2,3}\s*k\b|\d{2,3},\d{3}", re.IGNORECASE)


def _strip_html(text: str) -> str:
    return _TAG_RE.sub(" ", html.unescape(text or "")).strip()


def parse_hn_comment(comment: dict) -> dict:
    """Parse one 'Who is hiring' comment. Convention: Company | Role | Location | Salary | ..."""
    raw = comment.get("text") or ""
    first_line = _strip_html(raw.split("<p>")[0])
    parts = [p.strip() for p in first_line.split("|")]

    company = position = location = salary_text = ""
    if len(parts) >= 2:
        company, position = parts[0], parts[1]
        for extra in parts[2:]:
            if _SALARY_HINT.search(extra) and not salary_text:
                salary_text = extra
            elif not location:
                location = extra
    return {
        "id": comment.get("id"),
        "company": company,
        "position": position,
        "location": location,
        "salary_text": salary_text,
        "description": _strip_html(raw),
        "date": comment.get("created_at", ""),
        "url": f"https://news.ycombinator.com/item?id={comment.get('id')}",
        "source": "hn",
    }


def _latest_hiring_thread_id() -> int:
    resp = requests.get(SEARCH_URL, headers=HEADERS, timeout=30,
                        params={"tags": "story,author_whoishiring", "query": "Ask HN: Who is hiring"})
    resp.raise_for_status()
    hits = [h for h in resp.json().get("hits", []) if "who is hiring" in (h.get("title") or "").lower()]
    if not hits:
        raise RuntimeError("No 'Who is hiring' thread found")
    return int(hits[0]["objectID"])


def fetch_hn(offline: bool = False, limit: int | None = None) -> list[dict]:
    """Return parsed job records from the latest hiring thread (or the bundled fixture)."""
    if offline:
        comments = json.loads(FIXTURE.read_text(encoding="utf-8"))
    else:
        try:
            thread_id = _latest_hiring_thread_id()
            resp = requests.get(ITEM_URL.format(id=thread_id), headers=HEADERS, timeout=30)
            resp.raise_for_status()
            comments = [c for c in resp.json().get("children", []) if c.get("text")]
        except (requests.RequestException, ValueError) as exc:
            raise RuntimeError(
                f"HN fetch failed ({exc}). Re-run with --offline to use the bundled fixture."
            ) from exc

    records = [parse_hn_comment(c) for c in comments]
    return records[:limit] if limit else records
