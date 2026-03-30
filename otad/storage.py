from __future__ import annotations

import json
import logging
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from otad.security import User, hash_password, verify_password


logger = logging.getLogger("otad.storage")


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  roles TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  created_by TEXT NOT NULL,
  source_type TEXT NOT NULL,               -- upload|synthetic
  dataset_name TEXT,
  dataset_hash TEXT NOT NULL,
  n_rows INTEGER NOT NULL,
  model_type TEXT NOT NULL,
  params_json TEXT NOT NULL,
  threshold REAL,
  anomaly_count INTEGER NOT NULL,
  anomaly_rate REAL NOT NULL,
  score_min REAL,
  score_p05 REAL,
  score_p50 REAL,
  score_p95 REAL,
  score_max REAL
);

CREATE TABLE IF NOT EXISTS artifacts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id INTEGER NOT NULL,
  kind TEXT NOT NULL,                      -- scored_csv|input_csv|model_pickle|notes
  path TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  FOREIGN KEY (run_id) REFERENCES runs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  username TEXT,
  action TEXT NOT NULL,
  details_json TEXT
);
"""


def _roles_to_str(roles: Iterable[str]) -> str:
  return ",".join([r.strip() for r in roles if r and r.strip()])


def _roles_from_str(s: str) -> tuple[str, ...]:
  parts = [p.strip() for p in (s or "").split(",")]
  return tuple([p for p in parts if p])


@dataclass(frozen=True)
class RunRecord:
    id: int
    created_at: str
    created_by: str
    source_type: str
    dataset_name: str | None
    dataset_hash: str
    n_rows: int
    model_type: str
    params: dict[str, Any]
    threshold: float | None
    anomaly_count: int
    anomaly_rate: float
    score_min: float | None
    score_p05: float | None
    score_p50: float | None
    score_p95: float | None
    score_max: float | None


class Storage:
    def __init__(self, sqlite_path: Path):
        self.sqlite_path = Path(sqlite_path)
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.sqlite_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)
        logger.info("db_initialized", extra={"sqlite_path": str(self.sqlite_path)})

    # --- Audit ---
    def audit(self, action: str, *, username: str | None = None, details: dict[str, Any] | None = None) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO audit_events(username, action, details_json) VALUES (?, ?, ?)",
                (username, action, json.dumps(details or {}, ensure_ascii=False)),
            )

    # --- Users ---
    def ensure_user(self, username: str, password: str, roles: Iterable[str]) -> None:
        username = (username or "").strip()
        if not username:
            raise ValueError("username is required")
        pw_hash = hash_password(password)
        roles_s = _roles_to_str(roles)
        with self.connect() as conn:
            cur = conn.execute("SELECT id FROM users WHERE username = ?", (username,))
            if cur.fetchone() is not None:
                return
            conn.execute(
                "INSERT INTO users(username, password_hash, roles) VALUES (?, ?, ?)",
                (username, pw_hash, roles_s),
            )
        self.audit("user_created", username=username, details={"roles": roles_s})

    def authenticate(self, username: str, password: str) -> User | None:
        username = (username or "").strip()
        if not username:
            return None
        with self.connect() as conn:
            row = conn.execute(
                "SELECT username, password_hash, roles FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        if row is None:
            return None
        if not verify_password(password, row["password_hash"]):
            return None
        return User(username=row["username"], roles=_roles_from_str(row["roles"]))

    def list_users(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, username, roles, created_at FROM users ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    # --- Runs ---
    def create_run(
        self,
        *,
        created_by: str,
        source_type: str,
        dataset_hash: str,
        n_rows: int,
        model_type: str,
        params: dict[str, Any],
        threshold: float | None,
        anomaly_count: int,
        anomaly_rate: float,
        dataset_name: str | None = None,
        score_stats: dict[str, float] | None = None,
    ) -> int:
        score_stats = score_stats or {}
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO runs(
                  created_by, source_type, dataset_name, dataset_hash, n_rows,
                  model_type, params_json, threshold, anomaly_count, anomaly_rate,
                  score_min, score_p05, score_p50, score_p95, score_max
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created_by,
                    source_type,
                    dataset_name,
                    dataset_hash,
                    int(n_rows),
                    model_type,
                    json.dumps(params, ensure_ascii=False),
                    threshold,
                    int(anomaly_count),
                    float(anomaly_rate),
                    score_stats.get("min"),
                    score_stats.get("p05"),
                    score_stats.get("p50"),
                    score_stats.get("p95"),
                    score_stats.get("max"),
                ),
            )
            run_id = int(cur.lastrowid)
        self.audit(
            "run_created",
            username=created_by,
            details={
                "run_id": run_id,
                "source_type": source_type,
                "dataset_hash": dataset_hash,
                "n_rows": n_rows,
                "model_type": model_type,
                "anomaly_count": anomaly_count,
            },
        )
        return run_id

    def add_artifact(self, *, run_id: int, kind: str, path: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO artifacts(run_id, kind, path) VALUES (?, ?, ?)",
                (int(run_id), str(kind), str(path)),
            )

    def list_runs(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, created_by, source_type, dataset_name, dataset_hash, n_rows,
                       model_type, threshold, anomaly_count, anomaly_rate,
                       score_min, score_p05, score_p50, score_p95, score_max
                FROM runs
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_run(self, run_id: int) -> RunRecord | None:
        with self.connect() as conn:
            r = conn.execute("SELECT * FROM runs WHERE id = ?", (int(run_id),)).fetchone()
        if r is None:
            return None
        return RunRecord(
            id=int(r["id"]),
            created_at=r["created_at"],
            created_by=r["created_by"],
            source_type=r["source_type"],
            dataset_name=r["dataset_name"],
            dataset_hash=r["dataset_hash"],
            n_rows=int(r["n_rows"]),
            model_type=r["model_type"],
            params=json.loads(r["params_json"] or "{}"),
            threshold=r["threshold"],
            anomaly_count=int(r["anomaly_count"]),
            anomaly_rate=float(r["anomaly_rate"]),
            score_min=r["score_min"],
            score_p05=r["score_p05"],
            score_p50=r["score_p50"],
            score_p95=r["score_p95"],
            score_max=r["score_max"],
        )

    def list_artifacts(self, run_id: int) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, kind, path, created_at FROM artifacts WHERE run_id = ? ORDER BY id",
                (int(run_id),),
            ).fetchall()
        return [dict(r) for r in rows]

