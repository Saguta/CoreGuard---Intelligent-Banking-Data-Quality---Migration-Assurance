"""End-to-end accuracy against generator ground truth."""

import pytest

from coreguard.evaluate import evaluate, read_truth
from coreguard.generate import ALL_DEFECTS, generate
from coreguard.pipeline import run_pipeline


def _run(spark, config, data):
    files = [p.as_posix() for p in (data / "target" / "files").iterdir()]
    return run_pipeline(spark, data.as_posix(), config, "TEST", files)


def _found(tables):
    return {(r.rule_code, r.entity_key) for r in tables["quality_exceptions"].collect()}


def test_every_defect_type_has_a_rule(config):
    assert set(ALL_DEFECTS) == set(config["rules"])


@pytest.mark.parametrize("seed", [42, 7, 2024])
def test_injected_defects_are_found_exactly(spark, config, tmp_path, seed):
    generate(tmp_path, seed=seed)
    tables = _run(spark, config, tmp_path)
    result = evaluate(_found(tables), read_truth(tmp_path / "ground_truth" / "defects.csv"))
    assert result["missed"] == [] and result["unexpected"] == []
    overall = tables["migration_quality_score"].filter("dimension = 'OVERALL'").first()
    assert overall.sign_off_status == "BLOCKED"


def test_clean_migration_raises_nothing(spark, config, tmp_path):
    generate(tmp_path, seed=3, defects=False)
    tables = _run(spark, config, tmp_path)
    assert _found(tables) == set()
    overall = tables["migration_quality_score"].filter("dimension = 'OVERALL'").first()
    assert (overall.sign_off_status, overall.customer_pass_rate) == ("READY_FOR_REVIEW", 1.0)


def test_unexpected_columns_stop_the_run(spark, config, tmp_path):
    generate(tmp_path, defects=False)
    (tmp_path / "target" / "customers.csv").write_text("wrong,header\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="target/customers.csv"):
        _run(spark, config, tmp_path)


def test_blank_or_garbled_values_do_not_pass_silently(spark, config, tmp_path):
    generate(tmp_path, seed=3, defects=False)
    customers = tmp_path / "target" / "customers.csv"
    lines = customers.read_text(encoding="utf-8").splitlines()
    fields = lines[1].split(",")
    fields[4] = ""  # customer_category
    lines[1] = ",".join(fields)
    customers.write_text("\n".join(lines) + "\n", encoding="utf-8")
    documents = tmp_path / "target" / "documents.csv"
    lines = documents.read_text(encoding="utf-8").splitlines()
    fields = lines[1].split(",")
    fields[2], fields[4], fields[5] = "", "", "not-a-date"  # doc_type, sha256, issue_date
    lines[1] = ",".join(fields)
    documents.write_text("\n".join(lines) + "\n", encoding="utf-8")

    found = _found(_run(spark, config, tmp_path))
    assert {rule for rule, _ in found} == {
        "CUSTOMER_TYPE_INCORRECT", "DOC_MISCLASSIFIED", "CHECKSUM_MISMATCH", "DOC_INVALID_DATE"}
