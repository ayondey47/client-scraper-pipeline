"""Command-line entry point: python -m pipeline run [--source ...] [--offline]"""
import argparse
import sys
from pathlib import Path

from pipeline.clean import normalize
from pipeline.fetch_hn import fetch_hn
from pipeline.fetch_remoteok import fetch_remoteok
from pipeline.insights import write_insights
from pipeline.report import build_excel, build_preview_pngs


def run(source: str, limit: int | None, offline: bool, outdir: str) -> int:
    records = []
    if source in ("remoteok", "all"):
        records += fetch_remoteok(offline=offline, limit=limit)
    if source in ("hn", "all"):
        records += fetch_hn(offline=offline, limit=limit)

    df = normalize(records)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)

    csv_path = out / "jobs_dataset.csv"
    df.to_csv(csv_path, index=False)
    xlsx_path = out / "market_report.xlsx"
    build_excel(df, xlsx_path)
    insights_path = out / "INSIGHTS.md"
    write_insights(df, insights_path)
    pngs = build_preview_pngs(df, Path("docs") / "img")

    mode = "offline fixtures" if offline else "live APIs"
    print(f"Fetched {len(records)} raw records from {mode} -> {len(df)} unique listings")
    for p in (csv_path, xlsx_path, insights_path, *pngs):
        print(f"  wrote {p}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="pipeline", description="Job market data pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    runp = sub.add_parser("run", help="Fetch, clean, and build all deliverables")
    runp.add_argument("--source", choices=["remoteok", "hn", "all"], default="all")
    runp.add_argument("--limit", type=int, default=None, help="Max records per source")
    runp.add_argument("--offline", action="store_true", help="Use bundled fixtures (no network)")
    runp.add_argument("--outdir", default="output")
    args = parser.parse_args(argv)

    try:
        return run(args.source, args.limit, args.offline, args.outdir)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
