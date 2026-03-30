import pandas as pd

from otad.runs import dataset_fingerprint


def test_dataset_fingerprint_stable_for_same_df():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    assert dataset_fingerprint(df) == dataset_fingerprint(df)

