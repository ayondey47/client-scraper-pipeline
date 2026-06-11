from pipeline.clean import extract_skills, normalize, parse_salary
from pipeline.fetch_hn import fetch_hn
from pipeline.fetch_remoteok import fetch_remoteok

EXPECTED_COLUMNS = ["title", "company", "location", "remote", "salary_min",
                    "salary_max", "skills", "source", "posted_at", "url"]


def all_records():
    return fetch_remoteok(offline=True) + fetch_hn(offline=True)


def test_parse_salary_range_k():
    assert parse_salary("$120k-$150k") == (120000, 150000)


def test_parse_salary_full_numbers():
    assert parse_salary("USD 100,000 - 130,000") == (100000, 130000)


def test_parse_salary_single_value():
    assert parse_salary("up to $95k") == (95000, 95000)


def test_parse_salary_none():
    assert parse_salary("competitive pay") == (None, None)
    assert parse_salary("") == (None, None)


def test_extract_skills_matches_known_keywords():
    skills = extract_skills("We use Python, PostgreSQL and AWS daily")
    assert {"python", "postgresql", "aws"} <= set(skills)


def test_extract_skills_no_partial_word_matches():
    # 'r' must not match inside 'render'; 'go' must not match inside 'good'
    assert extract_skills("render good results") == []


def test_normalize_has_expected_columns():
    df = normalize(all_records())
    for col in EXPECTED_COLUMNS:
        assert col in df.columns, f"missing column {col}"


def test_normalize_dedupes_company_title_pairs():
    df = normalize(all_records())
    keys = df["company"].str.lower() + "||" + df["title"].str.lower()
    assert keys.is_unique


def test_normalize_remote_flag():
    df = normalize(fetch_remoteok(offline=True))
    assert df.loc[df["location"].str.contains("remote", case=False), "remote"].all()


def test_normalize_salary_filled_from_text():
    recs = [{"company": "X", "position": "Dev", "location": "Remote",
             "salary_text": "$100k-$120k", "description": "", "date": "2026-06-01T00:00:00Z",
             "url": "https://example.com/1", "source": "hn"}]
    df = normalize(recs)
    assert df.iloc[0]["salary_min"] == 100000 and df.iloc[0]["salary_max"] == 120000
