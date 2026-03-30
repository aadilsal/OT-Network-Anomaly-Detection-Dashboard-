from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = ("src_ip", "dst_ip", "packet_size")


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    errors: list[str]
    warnings: list[str]
    quality: dict[str, Any]


def data_quality_report(df: pd.DataFrame) -> dict[str, Any]:
    rep: dict[str, Any] = {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "null_fraction": {},
    }
    for c in df.columns:
        rep["null_fraction"][c] = float(pd.isna(df[c]).mean())

    if "packet_size" in df.columns:
        s = pd.to_numeric(df["packet_size"], errors="coerce")
        rep["packet_size"] = {
            "null_fraction": float(pd.isna(s).mean()),
            "min": None if s.dropna().empty else float(s.min()),
            "p50": None if s.dropna().empty else float(s.quantile(0.50)),
            "p95": None if s.dropna().empty else float(s.quantile(0.95)),
            "max": None if s.dropna().empty else float(s.max()),
            "negative_count": int((s < 0).sum(skipna=True)),
            "zero_count": int((s == 0).sum(skipna=True)),
        }
    return rep


def validate_dataframe(df: pd.DataFrame, *, max_rows_hard_limit: int) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    if len(df) == 0:
        errors.append("Dataset is empty.")
        return ValidationResult(ok=False, errors=errors, warnings=warnings, quality={"rows": 0})

    if len(df) > int(max_rows_hard_limit):
        errors.append(f"Dataset has {len(df):,} rows which exceeds the hard limit ({int(max_rows_hard_limit):,}).")

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        errors.append("Missing required columns: " + ", ".join(missing))

    if "packet_size" in df.columns:
        s = pd.to_numeric(df["packet_size"], errors="coerce")
        null_frac = float(pd.isna(s).mean())
        if null_frac > 0.2:
            warnings.append(f"`packet_size` has {null_frac:.0%} non-numeric/missing values (will be treated as 0).")
        if (s < 0).sum(skipna=True) > 0:
            warnings.append("`packet_size` contains negative values (will be treated as 0).")

    # Basic sanity: src/dst should not be overwhelmingly missing
    for c in ["src_ip", "dst_ip"]:
        if c in df.columns:
            null_frac = float(pd.isna(df[c]).mean())
            if null_frac > 0.05:
                warnings.append(f"`{c}` has {null_frac:.0%} missing values.")

    quality = data_quality_report(df)
    ok = len(errors) == 0
    return ValidationResult(ok=ok, errors=errors, warnings=warnings, quality=quality)


def sanitize_for_model(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "packet_size" in df.columns:
        s = pd.to_numeric(df["packet_size"], errors="coerce").fillna(0.0)
        s = s.clip(lower=0.0)
        df["packet_size"] = s

    for c in ["src_ip", "dst_ip"]:
        if c in df.columns:
            df[c] = df[c].astype(str)
    return df

