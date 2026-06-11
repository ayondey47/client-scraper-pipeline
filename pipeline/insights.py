"""Generate the written INSIGHTS.md memo from the clean dataset."""
from datetime import date
from pathlib import Path

import pandas as pd


def write_insights(df: pd.DataFrame, path) -> str:
    skills = df["skills"].str.split(", ").explode()
    skills = skills[skills.ne("")].value_counts()
    top10 = skills.head(10)
    salaried = df.dropna(subset=["salary_min", "salary_max"])
    coverage = len(salaried) / len(df) if len(df) else 0
    mid = (salaried["salary_min"] + salaried["salary_max"]) / 2

    lines = [
        "# Job Market Insights",
        f"\n*Generated {date.today().isoformat()} · {len(df)} unique listings "
        f"from {df['source'].nunique()} public sources*\n",
        "## Headline numbers",
        f"- **{len(df)}** unique postings after dedupe ({', '.join(sorted(df['source'].unique()))})",
        f"- **{df['remote'].mean():.0%}** explicitly remote-friendly",
        f"- Salary disclosed on **{coverage:.0%}** of postings"
        + (f"; midpoint median **${mid.median():,.0f}**" if len(mid) else ""),
        "\n## Top skills in demand",
    ]
    total_with_skills = (df["skills"].ne("")).sum()
    for skill, count in top10.items():
        lines.append(f"- **{skill}** — {count} mentions ({count / max(total_with_skills, 1):.0%} of skill-tagged postings)")

    lines.append("\n## Takeaways")
    if len(top10):
        lines.append(f"1. **{top10.index[0]}** is the single most requested skill "
                     f"({top10.iloc[0]} mentions) — lead with it in applications and proposals.")
    if len(mid):
        lines.append(f"2. Disclosed salaries cluster around **${mid.median():,.0f}** (midpoint median); "
                     f"only {coverage:.0%} of postings disclose, so treat ranges as a floor for negotiation.")
    lines.append(f"3. {df['remote'].mean():.0%} of postings are remote-friendly — "
                 "geography is not the constraint; skill match is.")

    text = "\n".join(lines) + "\n"
    Path(path).write_text(text, encoding="utf-8")
    return text
