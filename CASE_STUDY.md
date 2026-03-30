# Case Study: OT Network Anomaly Detection Dashboard

## Executive summary
Operational Technology (OT) networks (PLCs, HMIs, engineering workstations) are difficult to monitor with traditional signature-based security controls because “normal” traffic is highly environment-specific. This project implements a lightweight anomaly detection workflow that can ingest OT network flow/log CSVs, extract simple behavioral features, and flag unusual events using unsupervised machine learning. It includes an internal-tool “enterprise hardening” layer with authentication, role-based access, persistent run history, and audit logging.

## Problem
- **Goal**: Detect suspicious/rare OT network communications (e.g., scanning, unusual ports, extreme packet sizes, bursty behavior) without needing labeled attack data.\n+- **Constraints**:\n+  - OT environments often lack labels and have strict change control.\n+  - A practical solution must be easy to explain to engineers and security teams.\n+  - Analysts need repeatability (run history, parameters, and artifacts).

## Dataset & input
- **Input format**: CSV logs derived from PCAP or telemetry.\n+- **Expected fields** (best effort):\n+  - `src_ip`, `dst_ip`, `packet_size` (required)\n+  - `timestamp`, `src_port`, `dst_port`, `protocol` (optional)\n+- **Synthetic data**: The repo includes a generator that simulates PLC↔HMI communications with injected anomalies for demonstrations and testing.

## Approach
### Feature extraction (fast + explainable)
The system computes simple, interpretable statistics per row, such as:
- **Frequency features**: `src_count`, `dst_count`, `pair_count`, `src_unique_dsts`, `dst_unique_srcs`\n+- **Protocol/port features**: `src_port`, `dst_port`, `is_tcp`, `is_udp`\n+- **Size features**: `packet_size`, `log_packet_size`\n+- **Timing** (when timestamps exist): `iat_seconds`, `hour`, `dayofweek`

These are designed to answer analyst-friendly questions like:\n- “Is this a new IP pair?”\n- “Is this source suddenly talking to many devices?”\n- “Is the packet size/port unusual for this environment?”

### Modeling (unsupervised)
Two unsupervised options are supported:
- **Isolation Forest (default)**: Scales well and is a strong baseline for tabular anomaly detection.\n+- **One-Class SVM**: Useful for tighter “normal-only” boundaries on smaller datasets.

The app scores each row and labels it **Normal** or **Anomalous** using a percentile-based cut aligned with the configured expected anomaly rate (contamination/nu).

## Product/UI
The Streamlit app provides:
- **Login + RBAC**: Admin/Analyst/Viewer roles.\n+- **Upload or generate data**: Upload size limits and basic schema checks.\n+- **Anomaly results**: Table of top anomalies and simple charts (score distribution, top talkers, packet size vs score).\n+- **Run history**: Each scoring run is saved with parameters, dataset fingerprint, anomaly counts, and downloadable artifacts.\n+- **Audit events**: Login/run creation/upload errors are recorded.

## “Enterprise hardening” decisions (single-machine internal tool)
To make the demo closer to real enterprise expectations while staying lightweight:
- **Persistence via SQLite**: Stores users, runs, artifacts, and audit events.\n+- **Artifacts on disk**: Scored CSV saved per run in `.otad/artifacts/…`.\n+- **Reproducibility**: Dataset fingerprinting (hash) and parameter capture.\n+- **Operational logging**: Rotating logs with JSON lines for easier later ingestion.

## Validation & safety
- **File size limits**: Blocks overly large uploads.\n+- **Hard row limits**: Prevents runaway memory usage.\n+- **Data quality report**: Null fractions and packet size stats.\n+- **Sanitization**: Non-numeric/negative packet sizes are handled safely for modeling.

## Example anomalies this can surface
- External IPs contacting OT devices\n+- Unusual destination ports (possible scanning)\n+- Extremely large packet sizes (exfiltration/misconfiguration)\n+- A host suddenly communicating with many new peers (lateral movement or engineering activity)

## Results (demo expectations)
In synthetic mode, injected anomalies are typically ranked with the lowest anomaly scores and appear in the “Top anomalies” table. In real datasets, the model highlights “rare patterns” that should be triaged by an analyst and validated against OT engineering context.

## Limitations
- Unsupervised anomaly detection flags **rare** behavior, not necessarily **malicious** behavior.\n+- Feature set is intentionally simple; deep protocol semantics (Modbus/DNP3 function codes, etc.) are not parsed.\n+- One-Class SVM can be sensitive to scaling and parameter choice.

## Future improvements
- Protocol-aware parsing (e.g., Modbus function codes, IEC-104 types)\n+- Baselines per asset group/zone (PLCs vs HMIs vs engineering)\n+- Drift monitoring across time windows\n+- Background processing for very large datasets\n+- Enterprise auth (SSO/LDAP/Entra ID) if deployed beyond a single machine

## How to run
See `README.md`. The app also provides a **Download sample CSV** button for quick demos.

