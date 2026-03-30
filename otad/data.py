from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import random
from typing import Iterable

import numpy as np
import pandas as pd


CANONICAL_COLUMNS = {
    "timestamp": {"timestamp", "time", "ts", "datetime"},
    "src_ip": {"src_ip", "source_ip", "src", "source", "ip_src", "srcaddr"},
    "dst_ip": {"dst_ip", "dest_ip", "destination_ip", "dst", "dest", "ip_dst", "dstaddr"},
    "src_port": {"src_port", "sport", "source_port", "tcp_srcport", "udp_srcport"},
    "dst_port": {"dst_port", "dport", "dest_port", "destination_port", "tcp_dstport", "udp_dstport"},
    "protocol": {"protocol", "proto", "l4_proto"},
    "packet_size": {"packet_size", "size", "length", "len", "bytes", "frame_len"},
}


def _lower_no_space(s: str) -> str:
    return "".join(str(s).strip().lower().split())


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Renames common variants to a canonical schema when possible.
    Leaves unmapped columns as-is.
    """
    col_map: dict[str, str] = {}
    reverse_lookup: dict[str, str] = {}
    for canonical, variants in CANONICAL_COLUMNS.items():
        for v in variants:
            reverse_lookup[_lower_no_space(v)] = canonical

    for c in df.columns:
        key = _lower_no_space(c)
        if key in reverse_lookup:
            col_map[c] = reverse_lookup[key]

    if col_map:
        df = df.rename(columns=col_map)
    return df


def coerce_types(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)

    for c in ["src_port", "dst_port"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    if "packet_size" in df.columns:
        df["packet_size"] = pd.to_numeric(df["packet_size"], errors="coerce")

    if "protocol" in df.columns:
        df["protocol"] = df["protocol"].astype(str).str.upper()

    for c in ["src_ip", "dst_ip"]:
        if c in df.columns:
            df[c] = df[c].astype(str)

    return df


@dataclass(frozen=True)
class SyntheticConfig:
    n_rows: int = 5000
    start_time: datetime = datetime(2026, 1, 1)
    step_ms_mean: int = 40
    step_ms_jitter: int = 30
    seed: int = 42
    anomaly_rate: float = 0.02


def _choice(rng: random.Random, items: Iterable[str]) -> str:
    items = list(items)
    return items[rng.randrange(0, len(items))]


def generate_synthetic_ot_traffic(cfg: SyntheticConfig = SyntheticConfig()) -> pd.DataFrame:
    """
    Generates PCAP-derived style log rows suitable for demos/interviews.
    Includes a small fraction of injected anomalies.
    """
    rng = random.Random(cfg.seed)
    np_rng = np.random.default_rng(cfg.seed)

    plc_ips = [f"10.0.0.{i}" for i in range(10, 21)]
    hmi_ips = [f"10.0.1.{i}" for i in range(10, 16)]
    eng_ips = [f"10.0.2.{i}" for i in range(10, 13)]
    external_ips = [f"172.16.0.{i}" for i in range(50, 70)]

    protocols = ["TCP", "UDP"]
    ot_ports = [502, 20000, 44818, 2404, 102]  # Modbus, DNP3, EtherNet/IP, IEC104, S7comm
    it_ports = [53, 80, 443, 123]

    ts = cfg.start_time
    rows = []

    for i in range(cfg.n_rows):
        ts += timedelta(
            milliseconds=max(
                1, int(cfg.step_ms_mean + rng.randint(-cfg.step_ms_jitter, cfg.step_ms_jitter))
            )
        )

        is_anom = rng.random() < cfg.anomaly_rate

        if not is_anom:
            # Mostly PLC <-> HMI traffic on OT ports, medium packet sizes
            if rng.random() < 0.7:
                src = _choice(rng, hmi_ips)
                dst = _choice(rng, plc_ips)
            else:
                src = _choice(rng, plc_ips)
                dst = _choice(rng, hmi_ips)

            proto = _choice(rng, protocols)
            dport = int(_choice(rng, ot_ports))
            sport = int(np_rng.integers(1024, 65535))
            size = int(np_rng.normal(loc=220, scale=70))
            size = int(np.clip(size, 60, 1200))
        else:
            # Injected anomalies:
            # - external scanning / unusual ports
            # - extreme packet sizes
            # - engineer workstation hitting many PLCs
            pattern = rng.random()
            if pattern < 0.4:
                src = _choice(rng, external_ips)
                dst = _choice(rng, plc_ips + hmi_ips)
                proto = _choice(rng, protocols)
                dport = int(np_rng.integers(1, 65535))
                sport = int(np_rng.integers(1, 65535))
                size = int(np_rng.choice([40, 60, 1500, 3000, 8000]))
            elif pattern < 0.7:
                src = _choice(rng, eng_ips)
                dst = _choice(rng, plc_ips)
                proto = "TCP"
                dport = int(_choice(rng, ot_ports))
                sport = int(np_rng.integers(1024, 65535))
                size = int(np_rng.normal(loc=900, scale=400))
                size = int(np.clip(size, 60, 9000))
            else:
                src = _choice(rng, hmi_ips)
                dst = _choice(rng, plc_ips)
                proto = _choice(rng, protocols)
                dport = int(_choice(rng, it_ports))
                sport = int(np_rng.integers(1024, 65535))
                size = int(np_rng.choice([60, 70, 80, 4000, 9000]))

        rows.append(
            {
                "timestamp": pd.Timestamp(ts, tz="UTC"),
                "src_ip": src,
                "dst_ip": dst,
                "src_port": sport,
                "dst_port": dport,
                "protocol": proto,
                "packet_size": size,
                "label_injected": int(is_anom),
            }
        )

    df = pd.DataFrame(rows)
    return df

