"""Tests for the evaluation scripts added for L3, M3, E3-E6, E9. No API key."""

import csv
import json

import pytest

from evaluation import calibrate_bands, make_charts, measure_factcheck, rating_sheets, run_eval
from resume_maxxer import llm


@pytest.fixture
def no_llm(monkeypatch):
    monkeypatch.delenv("RESUME_MAXXER_LLM", raising=False)
    monkeypatch.setattr(llm, "_has_key", lambda: False)


def test_factcheck_set_is_balanced_and_rules_catch_numbers_and_names():
    items = measure_factcheck.load_items()
    assert len(items) >= 40
    assert sum(bool(i["planted"]) for i in items) == sum(not i["planted"] for i in items)
    report, _ = measure_factcheck.measure(items)
    assert report["catch_rate_by_kind"]["number"] == 1.0
    assert report["catch_rate_by_kind"]["named"] == 1.0
    assert report["false_alarm_rate"] == 0.0


def test_calibration_separates_matched_from_mismatched():
    matched, mismatched = calibrate_bands.pair_scores()
    threshold, j = calibrate_bands.best_threshold(matched, mismatched)
    assert j > 0.5
    assert 0 < threshold < max(matched)


def test_run_eval_writes_csv_and_manifest(no_llm, tmp_path):
    out = tmp_path / "repeat.csv"
    run_eval.main(["--out", str(out)])
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert len(rows) == 20 and rows[0]["provider"] == "none"
    manifest = json.loads((tmp_path / "repeat_manifest.json").read_text(encoding="utf-8"))
    assert manifest["cases"] == 20 and manifest["provider"] == "none"
    assert set(manifest["prompts_sha"]) >= {"system", "alignment_system"}


def test_charts_and_table(no_llm, tmp_path):
    out = tmp_path / "results.csv"
    run_eval.main(["--out", str(out)])
    make_charts.main([str(out)])
    table = (tmp_path / "charts" / "results_table.md").read_text(encoding="utf-8")
    assert "| clarity | 20 |" in table
    assert "no scorable rows" in table  # alignment is -1 without a key
    assert (tmp_path / "charts" / "clarity.png").exists()


def test_cohen_kappa():
    assert rating_sheets.cohen_kappa(list("yyny"), list("yyny")) == 1.0
    assert rating_sheets.cohen_kappa(list("yn"), list("ny")) < 0


def test_rating_sheets_round_trip(no_llm, tmp_path, monkeypatch):
    monkeypatch.setattr(rating_sheets, "RATINGS_DIR", tmp_path)
    rating_sheets.make(None)
    assert rating_sheets.agree() == {}  # nothing filled in yet

    for rater, offset in (("rater_a", 0), ("rater_b", 1)):
        path = tmp_path / f"clarity_{rater}.csv"
        rows = list(csv.reader(path.open(encoding="utf-8")))
        for i, row in enumerate(rows[1:]):
            row[-1] = str(1 + (i + offset) % 5)
        with path.open("w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(rows)
    report = rating_sheets.agree()
    assert report["clarity"]["raters"] == 2
    assert "rater_a~rater_b" in report["clarity"]["between_raters_spearman"]
