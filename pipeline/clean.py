"""Normalize raw fetcher records into a clean, deduplicated DataFrame."""
import re

import pandas as pd

# Curated skill keywords; multi-word entries are matched as phrases.
SKILL_KEYWORDS = [
    "python", "sql", "excel", "vba", "pandas", "numpy", "scikit-learn", "tensorflow",
    "pytorch", "machine learning", "data engineering", "etl", "airflow", "dbt",
    "postgresql", "mysql", "mongodb", "redis", "snowflake", "bigquery", "tableau",
    "power bi", "looker", "javascript", "typescript", "react", "node", "django",
    "flask", "fastapi", "graphql", "rest", "aws", "gcp", "azure", "docker",
    "kubernetes", "terraform", "linux", "git", "ci/cd", "golang", "java", "c++",
    "c#", "ruby", "rails", "php", "rust", "scala", "spark", "kafka", "hadoop",
    "selenium", "playwright", "scraping", "api", "finance", "accounting",
]

_SALARY_PAIR = re.compile(r"(\d{2,3}(?:,\d{3})?)\s*([kK])?")
_REMOTE_RE = re.compile(r"\bremote\b|\bworldwide\b|\banywhere\b", re.IGNORECASE)


def parse_salary(text: str) -> tuple[int | None, int | None]:
    """Best-effort salary range from freeform text like '$120k-$150k' or 'USD 100,000 - 130,000'."""
    if not text:
        return (None, None)
    values = []
    for num, k in _SALARY_PAIR.findall(text):
        value = int(num.replace(",", ""))
        if k:
            value *= 1000
        if 20_000 <= value <= 900_000:
            values.append(value)
    if not values:
        return (None, None)
    return (min(values), max(values))


def extract_skills(text: str) -> list[str]:
    """Case-insensitive whole-word/phrase matches against the curated keyword list."""
    if not text:
        return []
    lowered = text.lower()
    found = []
    for kw in SKILL_KEYWORDS:
        if re.search(rf"(?<![\w+#]){re.escape(kw)}(?![\w+#])", lowered):
            found.append(kw)
    return found


def _record_to_row(rec: dict) -> dict:
    salary_min = rec.get("salary_min") or None
    salary_max = rec.get("salary_max") or None
    if not salary_min and not salary_max:
        salary_min, salary_max = parse_salary(rec.get("salary_text", "") or rec.get("description", "")[:200])

    location = (rec.get("location") or "").strip()
    text_for_skills = " ".join([rec.get("description") or "", " ".join(rec.get("tags") or [])])
    return {
        "title": (rec.get("position") or "").strip(),
        "company": (rec.get("company") or "").strip(),
        "location": location or "Unspecified",
        "remote": bool(_REMOTE_RE.search(location)),
        "salary_min": salary_min,
        "salary_max": salary_max,
        "skills": ", ".join(extract_skills(text_for_skills)),
        "source": rec.get("source", ""),
        "posted_at": rec.get("date", ""),
        "url": rec.get("url", ""),
    }


def normalize(records: list[dict]) -> pd.DataFrame:
    """Raw records -> clean DataFrame: trimmed fields, parsed salaries, skills, deduped."""
    rows = [_record_to_row(r) for r in records]
    df = pd.DataFrame(rows)
    df = df[df["title"].ne("") | df["company"].ne("")]  # drop unusable rows
    df["posted_at"] = pd.to_datetime(df["posted_at"], errors="coerce", utc=True)
    df["dedupe_key"] = (df["company"].str.lower() + "||" + df["title"].str.lower())
    df = (df.sort_values("posted_at", ascending=False)
            .drop_duplicates(subset="dedupe_key", keep="first")
            .drop(columns="dedupe_key")
            .reset_index(drop=True))
    return df
