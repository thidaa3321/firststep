"""Small helpers shared by FirstSteps and the mocks."""
import secrets
import time
from datetime import datetime, timezone

from fastapi import Request
from pydantic import BaseModel, ConfigDict

from . import config


class ApiError(Exception):
    """Becomes {"code": ...}. Codes say nothing an attacker can use."""

    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status = status
        self.code = code


class Strict(BaseModel):
    """Request bodies reject unknown fields."""

    model_config = ConfigDict(extra="forbid")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def now() -> int:
    return int(time.time())


def require_demo_mode() -> None:
    if not config.DEMO_MODE:
        raise ApiError(404, "not_found")


def require_app_header(request: Request) -> None:
    """Cross-site pages cannot set a custom header without CORS, which we never allow."""
    if request.headers.get("x-requested-with") != "firststeps":
        raise ApiError(403, "forbidden")


def same_secret(a: str, b: str) -> bool:
    return secrets.compare_digest(a.encode("utf-8"), b.encode("utf-8"))
