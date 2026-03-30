from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from typing import Iterable


PBKDF2_ITERS_DEFAULT = 210_000


@dataclass(frozen=True)
class User:
    username: str
    roles: tuple[str, ...]


def hash_password(password: str, *, salt: bytes | None = None, iters: int = PBKDF2_ITERS_DEFAULT) -> str:
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iters))
    return f"pbkdf2_sha256${iters}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, hashed: str) -> bool:
    try:
        scheme, iters_s, salt_b64, dk_b64 = hashed.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iters = int(iters_s)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(dk_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def bootstrap_admin_from_env() -> tuple[User, str]:
    """
    Creates an in-memory admin user from env vars.
    Used until a persistent user store is available.
    """
    username = os.environ.get("OTAD_ADMIN_USERNAME", "admin").strip() or "admin"
    password = os.environ.get("OTAD_ADMIN_PASSWORD", "admin").strip() or "admin"
    return User(username=username, roles=("Admin", "Analyst", "Viewer")), password


def has_any_role(user: User | None, required: Iterable[str]) -> bool:
    if user is None:
        return False
    required_set = {r.strip() for r in required if r and r.strip()}
    if not required_set:
        return True
    return any(r in user.roles for r in required_set)

