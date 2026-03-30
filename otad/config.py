from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


def _env(key: str, default: str) -> str:
    v = os.environ.get(key)
    return v if v not in (None, "") else default


@dataclass(frozen=True)
class AppConfig:
    # Storage
    data_dir: Path
    sqlite_path: Path

    # Operational
    log_dir: Path
    log_level: str

    # Safety/perf
    max_upload_mb: int
    max_rows_hard_limit: int

    # ML defaults
    default_contamination: float
    default_ocsvm_nu: float


def load_config() -> AppConfig:
    repo_root = Path(__file__).resolve().parent.parent
    data_dir = Path(_env("OTAD_DATA_DIR", str(repo_root / ".otad"))).resolve()
    log_dir = Path(_env("OTAD_LOG_DIR", str(data_dir / "logs"))).resolve()
    sqlite_path = Path(_env("OTAD_SQLITE_PATH", str(data_dir / "otad.sqlite3"))).resolve()

    max_upload_mb = int(_env("OTAD_MAX_UPLOAD_MB", "50"))
    max_rows_hard_limit = int(_env("OTAD_MAX_ROWS_HARD_LIMIT", "500000"))

    default_contamination = float(_env("OTAD_DEFAULT_CONTAMINATION", "0.02"))
    default_ocsvm_nu = float(_env("OTAD_DEFAULT_OCSVM_NU", "0.02"))

    return AppConfig(
        data_dir=data_dir,
        sqlite_path=sqlite_path,
        log_dir=log_dir,
        log_level=_env("OTAD_LOG_LEVEL", "INFO").upper(),
        max_upload_mb=max_upload_mb,
        max_rows_hard_limit=max_rows_hard_limit,
        default_contamination=default_contamination,
        default_ocsvm_nu=default_ocsvm_nu,
    )

