"""Build the client-facing Excel workbook and README preview charts."""
from datetime import date
from pathlib import Path

import pandas as pd

HEADER_FMT = {"bold": True, "bg_color": "#1F4E79", "font_color": "white", "border": 1}
MONEY_FMT = {"num_format": "$#,##0"}


def _skill_counts(df: pd.DataFrame) -> pd.Series:
    exploded = df["skills"].str.split(", ").explode()
    return exploded[exploded.ne("")].value_counts()


def _salary_by_bucket(df: pd.DataFrame) -> pd.DataFrame:
    """Median salary grouped by role-title keyword bucket."""
    buckets = {"data": "Data", "engineer": "Engineering", "analyst": "Analytics",
               "developer": "Development", "machine learning": "ML", "devops": "DevOps"}
    rows = []
    salaried = df.dropna(subset=["salary_min", "salary_max"])
    for kw, label in buckets.items():
        match = salaried[salaried["title"].str.contains(kw, case=False)]
        if len(match):
            rows.append({"Role bucket": label, "Postings": len(match),
                         "Median min": int(match["salary_min"].median()),
                         "Median max": int(match["salary_max"].median())})
    return pd.DataFrame(rows)


def build_excel(df: pd.DataFrame, path) -> None:
    path = Path(path)
    skills = _skill_counts(df)
    salary_cov = df["salary_min"].notna().mean()

    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        wb = writer.book
        header = wb.add_format(HEADER_FMT)
        money = wb.add_format(MONEY_FMT)

        # Summary
        summary = pd.DataFrame({
            "Metric": ["Total listings", "Sources", "Remote share", "Salary coverage", "Generated"],
            "Value": [len(df), ", ".join(sorted(df["source"].unique())),
                      f"{df['remote'].mean():.0%}", f"{salary_cov:.0%}", date.today().isoformat()],
        })
        summary.to_excel(writer, sheet_name="Summary", index=False)
        ws = writer.sheets["Summary"]
        for col, name in enumerate(summary.columns):
            ws.write(0, col, name, header)
        ws.set_column(0, 1, 28)

        # Top Skills + bar chart
        top = skills.head(15).rename_axis("Skill").reset_index(name="Mentions")
        top.to_excel(writer, sheet_name="Top Skills", index=False)
        ws = writer.sheets["Top Skills"]
        for col, name in enumerate(top.columns):
            ws.write(0, col, name, header)
        ws.set_column(0, 0, 22)
        chart = wb.add_chart({"type": "bar"})
        chart.add_series({
            "categories": ["Top Skills", 1, 0, len(top), 0],
            "values": ["Top Skills", 1, 1, len(top), 1],
            "name": "Mentions",
        })
        chart.set_title({"name": "Most-requested skills"})
        ws.insert_chart("D2", chart, {"x_scale": 1.4, "y_scale": 1.6})

        # Salaries + column chart
        sal = _salary_by_bucket(df)
        sal.to_excel(writer, sheet_name="Salaries", index=False)
        ws = writer.sheets["Salaries"]
        for col, name in enumerate(sal.columns):
            ws.write(0, col, name, header)
        ws.set_column(2, 3, 14, money)
        if len(sal):
            chart = wb.add_chart({"type": "column"})
            for col, label in ((2, "Median min"), (3, "Median max")):
                chart.add_series({
                    "categories": ["Salaries", 1, 0, len(sal), 0],
                    "values": ["Salaries", 1, col, len(sal), col],
                    "name": label,
                })
            chart.set_title({"name": "Median salary by role bucket"})
            ws.insert_chart("F2", chart, {"x_scale": 1.3, "y_scale": 1.4})

        # Listings (full data)
        listings = df.copy()
        listings["posted_at"] = listings["posted_at"].dt.tz_localize(None)
        listings.to_excel(writer, sheet_name="Listings", index=False)
        ws = writer.sheets["Listings"]
        for col, name in enumerate(listings.columns):
            ws.write(0, col, name, header)
        ws.autofilter(0, 0, len(listings), len(listings.columns) - 1)
        ws.set_column(0, 2, 26)
        ws.set_column(6, 6, 40)
        ws.freeze_panes(1, 0)


def build_preview_pngs(df: pd.DataFrame, out_dir) -> list[Path]:
    """Two README preview charts: top skills bar + salary distribution."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    fig, ax = plt.subplots(figsize=(8, 5))
    _skill_counts(df).head(12).sort_values().plot.barh(ax=ax, color="#1F4E79")
    ax.set_title("Most-requested skills")
    ax.set_xlabel("Mentions")
    fig.tight_layout()
    p = out_dir / "top_skills.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(p)

    fig, ax = plt.subplots(figsize=(8, 5))
    salaried = df.dropna(subset=["salary_min", "salary_max"])
    mid = (salaried["salary_min"] + salaried["salary_max"]) / 2
    ax.hist(mid / 1000, bins=12, color="#2E7D32", edgecolor="white")
    ax.set_title("Salary distribution (range midpoints)")
    ax.set_xlabel("Salary ($k)")
    ax.set_ylabel("Postings")
    fig.tight_layout()
    p = out_dir / "salary_distribution.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(p)
    return paths
