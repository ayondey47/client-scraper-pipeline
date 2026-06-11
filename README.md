# Client Scraper Pipeline — a data engagement, end to end

> A worked example of what I deliver on a paid data-acquisition project: public data in,
> a clean dataset, a formatted Excel report, and a written insights memo out.

**The client problem.** A recruiting agency (composite client) wants to know what skills the
remote job market is actually asking for and what salaries are being disclosed — but the data
lives scattered across job boards, and nobody has time to read 200 postings.

**What was delivered.**

| Deliverable | File | What the client does with it |
|---|---|---|
| Clean dataset | [`output/jobs_dataset.csv`](output/jobs_dataset.csv) | feeds their CRM / further analysis |
| Excel market report | [`output/market_report.xlsx`](output/market_report.xlsx) | shares with leadership — Summary, Top Skills (chart), Salaries (chart), filterable Listings |
| Written memo | [`output/INSIGHTS.md`](output/INSIGHTS.md) | the "so what" — top skills, salary medians, honest coverage caveats |

![Most-requested skills](docs/img/top_skills.png)
![Salary distribution](docs/img/salary_distribution.png)

## Quickstart

```bash
pip install -r requirements.txt

# Offline demo — runs instantly on bundled fixtures, no network needed
python -m pipeline run --offline

# Live mode — pulls current data from both public APIs
python -m pipeline run --source all --limit 100
```

All outputs land in `output/`. Tests: `pytest -q` (19 tests, all offline).

## How it works

```
RemoteOK public API ──┐
                      ├──> normalize (pandas) ──> jobs_dataset.csv
HN "Who is hiring"  ──┘      · dedupe (company+title)      market_report.xlsx
   (Algolia API)             · salary parsing ($120k-$150k, "USD 100,000 - 130,000")
                             · skill extraction (60-keyword curated list)
                             · remote-flag + location cleanup        INSIGHTS.md
```

- `pipeline/fetch_remoteok.py`, `pipeline/fetch_hn.py` — source adapters; every adapter has an
  offline fixture mode so demos and tests never depend on a third-party API being up
- `pipeline/clean.py` — normalization: best-effort salary range parsing, whole-word skill
  matching, newest-wins dedupe
- `pipeline/report.py` — xlsxwriter workbook with charts, formatted headers, autofilter
- `pipeline/insights.py` — the memo, generated from the data (including honest salary-coverage %)

## Data ethics & legality

- Sources are **explicitly public APIs** (RemoteOK's published API, Hacker News via Algolia) —
  no ToS-violating HTML scraping, no auth bypass, no personal data collection.
- Requests carry an identifying User-Agent and a single fetch per run — no hammering.
- Salary figures are reported with their coverage rate; sparse fields are never silently
  extrapolated.

## What an engagement like this includes

| Scope | Typical price |
|---|---|
| One source, CSV dataset delivery | $500 |
| Multi-source pipeline + formatted Excel report | $1,000–1,500 |
| The above + written insights memo + re-run handoff (this repo) | $1,500–2,000 |

Want a version pointed at your data source? → [github.com/ayondey47](https://github.com/ayondey47)
