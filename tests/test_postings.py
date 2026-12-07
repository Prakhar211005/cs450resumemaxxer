"""M1 and M2: the posting fetcher's cleaning and the TF-IDF comparison. No network, no key."""

import json

import joblib
import pytest

from evaluation import compare_tfidf
from evaluation.run_eval import SYNTHETIC_DIR, load_case
from resume_maxxer import fetch_postings, train

LONG = "Assist with data entry and reporting for a federal program office. " * 8


def descriptor(position_id="X1", title="Student Trainee (Data)", duties=None, summary=LONG):
    return {
        "PositionID": position_id,
        "PositionTitle": title,
        "OrganizationName": "Example Agency",
        "QualificationSummary": "<p>Currently enrolled in a bachelor&#39;s program.</p><ul><li>Excel</li></ul>",
        "UserArea": {"Details": {
            "JobSummary": summary,
            "MajorDuties": duties if duties is not None else ["Clean datasets", "Prepare weekly reports"],
            "Education": "Bachelor's degree in progress.",
            "KeyRequirements": ["U.S. citizenship"],
        }},
    }


def page(*descriptors):
    return {"SearchResult": {"SearchResultItems": [{"MatchedObjectDescriptor": d} for d in descriptors]}}


def test_clean_handles_html_lists_and_none():
    assert fetch_postings.clean(None) == ""
    assert fetch_postings.clean(["Clean datasets", "", "Write <b>reports</b>"]) == "Clean datasets\nWrite reports"
    assert fetch_postings.clean("<p>One&nbsp;thing</p><p>Two &amp; three</p>") == "One thing\nTwo & three"


def test_posting_text_gathers_the_fields_in_order():
    text = fetch_postings.posting_text(descriptor())
    assert text.startswith("Student Trainee (Data)\n\nExample Agency")
    for part in ("Clean datasets", "Prepare weekly reports", "bachelor's program", "Excel", "U.S. citizenship"):
        assert part in text
    assert "<p>" not in text


def test_collect_skips_short_and_duplicate_postings_and_stops_at_target():
    pages = [
        page(
            descriptor("A1"),
            descriptor("A2"),  # same text as A1, posted again
            descriptor("B1", title="Tiny", duties=[], summary="short"),
            descriptor("C1", title="Recent Graduate (Analyst)"),
            descriptor("D1", title="Intern (Statistics)"),
        )
    ]
    postings, counts = fetch_postings.collect(pages, target=10)
    assert sorted(postings) == ["usajobs_A1", "usajobs_C1", "usajobs_D1"]
    assert counts == {"results": 5, "too_short": 1, "duplicate": 1, "kept": 3}
    limited, _ = fetch_postings.collect(pages, target=2)
    assert len(limited) == 2


def test_write_saves_one_txt_per_posting_and_a_manifest(tmp_path):
    postings, counts = fetch_postings.collect([page(descriptor("A1"), descriptor("C1", title="Other"))], 10)
    manifest_path = fetch_postings.write(postings, counts, tmp_path)
    assert sorted(p.name for p in tmp_path.glob("*.txt")) == ["usajobs_A1.txt", "usajobs_C1.txt"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["counts"]["kept"] == 2 and "terms-of-service" in manifest["terms"]
    assert len(train.load_postings(tmp_path)) == 2  # train.py reads these files, and ignores the manifest


def test_fetch_needs_a_key(monkeypatch):
    monkeypatch.delenv("USAJOBS_API_KEY", raising=False)
    monkeypatch.delenv("USAJOBS_EMAIL", raising=False)
    with pytest.raises(SystemExit):
        fetch_postings.main([])


def test_compare_tfidf_scores_the_synthetic_cases_both_ways(tmp_path):
    jobs = [load_case(path)[0] for path in sorted(SYNTHETIC_DIR.glob("*.json"))]
    model = train.train(jobs, tmp_path / "tfidf.joblib")
    report = compare_tfidf.compare(joblib.load(model))
    assert len(report["cases"]) == 20
    for label in ("untrained", "trained"):
        assert 0 <= report[label]["mean_matched"] <= 1
        assert report[label]["mean_matched"] > report[label]["mean_mismatched"]
        assert -1 <= report[label]["youden_j"] <= 1


def test_compare_tfidf_needs_a_trained_model(tmp_path):
    with pytest.raises(SystemExit):
        compare_tfidf.main(["--model", str(tmp_path / "missing.joblib")])
