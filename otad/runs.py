from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def dataset_fingerprint(df: pd.DataFrame) -> str:
    """
    Stable-ish hash for run reproducibility.
    Uses column names + pandas row-wise hashing.
    """
    h = hashlib.sha256()
    cols = list(df.columns)
    h.update(json.dumps(cols, ensure_ascii=False).encode("utf-8"))
    # Hash values without materializing full CSV
    values_hash = pd.util.hash_pandas_object(df, index=True).to_numpy(dtype="uint64", copy=False)
    h.update(values_hash.tobytes())
    return h.hexdigest()


@dataclass(frozen=True)
class ArtifactPaths:
    run_dir: Path
    scored_csv: Path


def prepare_run_dir(base_dir: Path, run_id: int) -> ArtifactPaths:
    run_dir = Path(base_dir) / "artifacts" / f"run_{int(run_id)}"
    run_dir.mkdir(parents=True, exist_ok=True)
    scored_csv = run_dir / "scored_ot_traffic.csv"
    return ArtifactPaths(run_dir=run_dir, scored_csv=scored_csv)


def score_stats(scores: np.ndarray) -> dict[str, float]:
    s = np.asarray(scores, dtype="float64")
    if s.size == 0:
        return {}
    return {
        "min": float(np.min(s)),
        "p05": float(np.quantile(s, 0.05)),
        "p50": float(np.quantile(s, 0.50)),
        "p95": float(np.quantile(s, 0.95)),
        "max": float(np.max(s)),
    }

