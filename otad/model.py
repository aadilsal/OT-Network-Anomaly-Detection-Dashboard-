from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


@dataclass(frozen=True)
class ModelResult:
    scores: np.ndarray
    is_anomaly: np.ndarray
    threshold: float
    model_name: str


def train_and_score(
    X: pd.DataFrame,
    model_type: str = "isolation_forest",
    contamination: float = 0.02,
    ocsvm_nu: float = 0.02,
    random_state: int = 42,
) -> tuple[Pipeline | IsolationForest, ModelResult]:
    """
    Returns (model, result).

    - For IsolationForest, threshold is based on the fitted model's decision_function
      and the requested contamination percentile.
    - For OneClassSVM, threshold is based on score_samples percentile similarly.
    """
    if len(X) < 20:
        raise ValueError("Need at least 20 rows to train a stable model.")

    model_type = (model_type or "").strip().lower()

    if model_type in {"isolation_forest", "iforest", "isoforest"}:
        model = IsolationForest(
            n_estimators=250,
            contamination=float(contamination),
            random_state=random_state,
            n_jobs=-1,
        )
        model.fit(X)
        # Higher = more normal, lower = more anomalous
        scores = model.decision_function(X)
        # Mark as anomaly using contamination percentile for a predictable cut
        q = np.quantile(scores, float(contamination))
        is_anom = scores <= q
        return model, ModelResult(scores=scores, is_anomaly=is_anom, threshold=float(q), model_name="Isolation Forest")

    if model_type in {"one_class_svm", "ocsvm", "svm"}:
        pipeline = Pipeline(
            steps=[
                ("scaler", StandardScaler(with_mean=True, with_std=True)),
                (
                    "ocsvm",
                    OneClassSVM(
                        kernel="rbf",
                        nu=float(ocsvm_nu),
                        gamma="scale",
                    ),
                ),
            ]
        )
        pipeline.fit(X)
        # Higher = more normal (sklearn)
        scores = pipeline.score_samples(X)
        q = np.quantile(scores, float(ocsvm_nu))
        is_anom = scores <= q
        return pipeline, ModelResult(scores=scores, is_anomaly=is_anom, threshold=float(q), model_name="One-Class SVM")

    raise ValueError(f"Unknown model_type: {model_type}")

