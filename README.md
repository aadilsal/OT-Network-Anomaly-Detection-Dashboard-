# OT Network Anomaly Detection Dashboard (Mini)

Lightweight Streamlit dashboard for OT/industrial network anomaly detection using unsupervised ML (default: Isolation Forest).

## What it does
- Upload OT network traffic logs (CSV) **or** generate a synthetic dataset
- Extracts basic features (packet size stats, flow frequency, unique src/dst counts, etc.)
- Trains an unsupervised model and scores rows as **Normal** or **Anomalous**
- Shows anomaly table + simple charts

## Case study
- `CASE_STUDY.md`

## Quickstart (Windows PowerShell)

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

### Alternative entrypoint

```bash
python -m otad
```

## Sample CSV
- In the app: use **"Download sample CSV"** in the sidebar, then upload it back.
- In the repo: `sample_data/sample_ot_traffic.csv`

## Expected CSV columns
The app works best if your CSV has some of these columns (case-insensitive; extras are ignored):
- `timestamp` (optional)
- `src_ip`, `dst_ip`
- `src_port`, `dst_port` (optional)
- `protocol` (optional)
- `packet_size` (or `bytes`, `length`)

If your data uses different names, you can rename columns in the CSV before uploading.

## Notes
- Unsupervised models don’t need labels; anomalies are based on “rare/unusual patterns” relative to the dataset.
- For demo purposes, the synthetic generator can inject anomalies (unusual packet sizes and bursty flows).

