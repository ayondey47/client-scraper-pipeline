from pipeline.fetch_hn import fetch_hn, parse_hn_comment
from pipeline.fetch_remoteok import fetch_remoteok


def test_remoteok_offline_returns_records_and_skips_legal_notice():
    recs = fetch_remoteok(offline=True)
    assert len(recs) > 10
    assert all("position" in r for r in recs)
    assert all(r["source"] == "remoteok" for r in recs)


def test_remoteok_limit():
    assert len(fetch_remoteok(offline=True, limit=5)) == 5


def test_hn_offline_parses_pipe_fields():
    recs = fetch_hn(offline=True)
    assert len(recs) > 10
    assert any(r.get("company") for r in recs)
    assert all(r["source"] == "hn" for r in recs)


def test_hn_comment_parser_extracts_fields():
    rec = parse_hn_comment({
        "id": 1,
        "created_at": "2026-06-01T09:00:00Z",
        "text": "Acme Corp | Data Engineer | Remote - US | $120k-$150k<p>Build pipelines.</p>",
    })
    assert rec["company"] == "Acme Corp"
    assert rec["position"] == "Data Engineer"
    assert rec["location"] == "Remote - US"
    assert "$120k-$150k" in rec["salary_text"]
    assert "<p>" not in rec["description"]


def test_hn_comment_parser_handles_no_pipes():
    rec = parse_hn_comment({"id": 2, "created_at": "2026-06-01T09:00:00Z",
                            "text": "We're hiring a Python dev."})
    assert rec["company"] == ""
    assert "Python dev" in rec["description"]
