"""Small helpers shared by FirstSteps and the mocks."""
import secrets
import time
import unicodedata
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


class ChildName(Strict):
    """A name the parent gives an unnamed baby. Letters (any script), marks, spaces, - ' only."""
    tracking: str
    surname: str
    given_name: str

    def clean(self) -> dict:
        result = {}
        for key in ("surname", "given_name"):
            value = unicodedata.normalize("NFC", getattr(self, key).strip())
            if (not 1 <= len(value) <= 100
                    or not any(unicodedata.category(c).startswith("L") for c in value)
                    or any(not (unicodedata.category(c)[0] in "LM" or c in " -\u2019'\u17d4")
                           for c in value)):
                raise ApiError(422, "bad_child_name")
            result[key] = value
        return {"tracking": self.tracking, **result}
