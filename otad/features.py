from __future__ import annotations

import pandas as pd
import numpy as np


def _safe_series(df: pd.DataFrame, col: str, default=None) -> pd.Series:
    if col in df.columns:
        return df[col]
    return pd.Series([default] * len(df), index=df.index)


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    ts = _safe_series(df, "timestamp")
    if ts.notna().any():
        ts = pd.to_datetime(ts, errors="coerce", utc=True)
        df["hour"] = ts.dt.hour.astype("float64")
        df["dayofweek"] = ts.dt.dayofweek.astype("float64")
        # inter-arrival time (global, within provided ordering)
        df["iat_seconds"] = ts.diff().dt.total_seconds().astype("float64")
        df["iat_seconds"] = df["iat_seconds"].fillna(0.0).clip(lower=0.0)
    else:
        df["hour"] = 0.0
        df["dayofweek"] = 0.0
        df["iat_seconds"] = 0.0
    return df


def add_frequency_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    src = _safe_series(df, "src_ip", "")
    dst = _safe_series(df, "dst_ip", "")
    proto = _safe_series(df, "protocol", "")

    df["pair"] = (src.astype(str) + "->" + dst.astype(str)).astype(str)

    df["src_count"] = src.map(src.value_counts(dropna=False)).astype("float64")
    df["dst_count"] = dst.map(dst.value_counts(dropna=False)).astype("float64")
    df["pair_count"] = df["pair"].map(df["pair"].value_counts(dropna=False)).astype("float64")
    df["proto_count"] = proto.map(proto.value_counts(dropna=False)).astype("float64")

    # How “chatty” is this src/dst in terms of unique peers
    df["src_unique_dsts"] = src.map(df.groupby(src, dropna=False)["dst_ip"].nunique(dropna=False) if "dst_ip" in df.columns else 0).astype("float64")
    df["dst_unique_srcs"] = dst.map(df.groupby(dst, dropna=False)["src_ip"].nunique(dropna=False) if "src_ip" in df.columns else 0).astype("float64")

    return df


def build_feature_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns (X, enriched_df).
    X is numeric features only; enriched_df contains helper columns for display.
    """
    enriched = df.copy()
    enriched = add_time_features(enriched)
    enriched = add_frequency_features(enriched)

    pkt = _safe_series(enriched, "packet_size", 0)
    pkt = pd.to_numeric(pkt, errors="coerce").fillna(0.0).astype("float64")
    enriched["packet_size"] = pkt
    enriched["log_packet_size"] = np.log1p(pkt).astype("float64")

    # Ports can be missing; keep numeric with fill
    for c in ["src_port", "dst_port"]:
        if c in enriched.columns:
            enriched[c] = pd.to_numeric(enriched[c], errors="coerce").fillna(-1).astype("float64")
        else:
            enriched[c] = -1.0

    # Protocol as simple categorical indicator (TCP/UDP/OTHER)
    proto = _safe_series(enriched, "protocol", "").astype(str).str.upper()
    enriched["is_tcp"] = (proto == "TCP").astype("float64")
    enriched["is_udp"] = (proto == "UDP").astype("float64")
    enriched["is_other_proto"] = (~proto.isin(["TCP", "UDP"])).astype("float64")

    feature_cols = [
        "packet_size",
        "log_packet_size",
        "src_port",
        "dst_port",
        "src_count",
        "dst_count",
        "pair_count",
        "proto_count",
        "src_unique_dsts",
        "dst_unique_srcs",
        "iat_seconds",
        "hour",
        "dayofweek",
        "is_tcp",
        "is_udp",
        "is_other_proto",
    ]

    X = enriched[feature_cols].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return X, enriched

