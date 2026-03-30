import pandas as pd

from otad.validation import validate_dataframe


def test_validate_dataframe_ok_minimal():
    df = pd.DataFrame({"src_ip": ["a"], "dst_ip": ["b"], "packet_size": [10]})
    res = validate_dataframe(df, max_rows_hard_limit=100)
    assert res.ok is True
    assert res.errors == []


def test_validate_dataframe_missing_required():
    df = pd.DataFrame({"src_ip": ["a"], "packet_size": [10]})
    res = validate_dataframe(df, max_rows_hard_limit=100)
    assert res.ok is False
    assert any("Missing required columns" in e for e in res.errors)

