import openpyxl

from pipeline.insights import write_insights
from pipeline.report import build_excel, build_preview_pngs


def test_build_excel_creates_sheets(tmp_path, sample_df):
    path = tmp_path / "report.xlsx"
    build_excel(sample_df, path)
    wb = openpyxl.load_workbook(path)
    assert {"Summary", "Top Skills", "Salaries", "Listings"} <= set(wb.sheetnames)


def test_build_excel_listings_row_count(tmp_path, sample_df):
    path = tmp_path / "report.xlsx"
    build_excel(sample_df, path)
    ws = openpyxl.load_workbook(path)["Listings"]
    assert ws.max_row == len(sample_df) + 1  # header + data


def test_insights_mentions_top_skill_and_coverage(tmp_path, sample_df):
    text = write_insights(sample_df, tmp_path / "INSIGHTS.md")
    assert "Top skills" in text
    assert "%" in text
    assert (tmp_path / "INSIGHTS.md").exists()


def test_preview_pngs_created(tmp_path, sample_df):
    paths = build_preview_pngs(sample_df, tmp_path)
    assert len(paths) == 2
    for p in paths:
        assert p.exists() and p.stat().st_size > 1000
