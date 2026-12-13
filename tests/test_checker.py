import json
from pathlib import Path

from search_strategy_checker import check_strategies
from search_strategy_checker.cli import main

EXAMPLE = Path(__file__).parent.parent / "examples" / "strategies.json"


def msgs(report):
    return " | ".join(f.message for f in report.findings)


def test_example_passes_no_errors():
    r = check_strategies(json.loads(EXAMPLE.read_text()))
    assert r.errors == 0, msgs(r)
    # CENTRAL legitimately omits the trial-design concept (Trials collection)
    assert r.concept_matrix["population"]["central"] is True
    assert r.concept_matrix["study design"]["central"] is False


def test_unbalanced_parentheses_and_quotes():
    r = check_strategies({"strategies": {"pubmed": '("diabetes"[tiab] AND "cgm[tiab]'}})
    assert r.errors >= 2


def test_missing_concept_is_error():
    r = check_strategies({
        "concepts": {"population": ["type 2 diabetes"], "intervention": ["insulin pump"]},
        "strategies": {"pubmed": '"type 2 diabetes"[tiab] AND randomized[tiab]'}})
    assert any("insulin pump" in f.message or "intervention" in f.message
               for f in r.findings if f.severity == "error")


def test_unknown_field_tag_warns():
    r = check_strategies({"strategies": {"pubmed": "diabetes[zz] AND randomized[tiab]"}})
    assert any("zz" in f.message for f in r.findings)


def test_no_heading_warns_pubmed():
    r = check_strategies({"strategies": {"pubmed": "diabetes[tiab] AND randomized[tiab]"}})
    assert any(f.category == "subject headings" for f in r.findings)


def test_no_trial_hedge_warns_embase():
    r = check_strategies({"strategies": {"embase": "'diabetes'/exp AND 'cgm':ti,ab"}})
    assert any("trial-hedge" in f.message for f in r.findings)


def test_central_no_hedge_is_info():
    r = check_strategies({"strategies": {
        "central": "MeSH descriptor: [Diabetes] explode all trees OR diabetes:ti,ab,kw"}})
    assert any(f.severity == "info" and "CENTRAL" in f.message for f in r.findings)


def test_undefined_line_reference():
    r = check_strategies({"strategies": {"pubmed": ["diabetes[tiab]", "#1 AND #9"]}})
    assert any("undefined line 9" in f.message for f in r.findings)


def test_cinahl_s_refs_ok():
    r = check_strategies({"strategies": {"cinahl": [
        '(MH "Diabetes Mellitus, Type 2+")', "TI randomized", "S1 AND S2"]}})
    assert not any("undefined" in f.message for f in r.findings)


def test_truncation_in_quotes_and_short_stem():
    r = check_strategies({"strategies": {"pubmed": '"diabet*"[tiab] OR ab*[tiab]'}})
    assert any("quoted phrase" in f.message for f in r.findings)
    assert any("short truncation" in f.message for f in r.findings)


def test_inconsistent_language_limit():
    r = check_strategies({"strategies": {
        "pubmed": "diabetes[tiab] AND english[la] AND randomized[tiab]",
        "wos": "TS=(diabetes AND randomized)"}})
    assert any("Language limit" in f.message for f in r.findings)


def test_not_operator_caution():
    r = check_strategies({"strategies": {"pubmed": "diabetes[tiab] NOT animals[MeSH Terms]"}})
    assert any("NOT operator" in f.message for f in r.findings)


def test_double_boolean_error():
    r = check_strategies({"strategies": {"pubmed": "diabetes[tiab] AND OR cgm[tiab]"}})
    assert r.errors >= 1


def test_report_formats():
    r = check_strategies(json.loads(EXAMPLE.read_text()))
    md = r.to_markdown()
    assert "PRESS-style checklist" in md and "Concept consistency" in md
    d = r.to_dict()
    assert d["passed"] is True and d["press_checklist"]


def test_cli_example_and_failure_exit(tmp_path):
    assert main(["check", str(EXAMPLE)]) == 0
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"strategies": {"pubmed": "(diabetes[tiab]"}}))
    assert main(["check", str(bad)]) == 1
    assert main(["check", str(bad), "--no-fail", "--format", "json"]) == 0


def test_cli_directory_mode(tmp_path):
    (tmp_path / "pubmed.txt").write_text(
        '"Diabetes Mellitus, Type 2"[MeSH Terms] AND randomized[tiab]\n')
    assert main(["check", str(tmp_path)]) == 0
