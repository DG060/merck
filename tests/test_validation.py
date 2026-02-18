import pytest
from app import validate_headers, validate_row


def test_headers_ok():
    validate_headers(["drug_name", "target", "efficacy"])


def test_headers_missing():
    with pytest.raises(ValueError):
        validate_headers(["drug_name", "target"])


def test_row_ok():
    r = validate_row({
        "drug_name": "DrugA",
        "target": "EGFR",
        "efficacy": "82"
    })
    assert r["efficacy"] == 82.0


def test_row_bad_eff():
    with pytest.raises(ValueError):
        validate_row({
            "drug_name": "DrugA",
            "target": "EGFR",
            "efficacy": "abc"
        })
