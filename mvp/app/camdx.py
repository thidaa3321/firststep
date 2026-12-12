"""SIMULATED CamDX. Not the real data exchange.

Every call between institutions goes through call(): a real HTTP request that
carries X-Road-Client (what CamDX would report about the sender) plus a proof
that only this module can create, so a browser cannot pretend to be a commune
or MoI. Each call is written to an in-memory log with sensitive values masked.
Calls to the organisers' CamDX sandbox (app/sandbox.py) go into the same log.
"""
import hashlib
import hmac
import itertools
import secrets
import threading
import time
from collections import deque

import httpx
import jwt
from fastapi import Request

from . import config
from .common import ApiError, now_iso

_PROOF_KEY = secrets.token_bytes(32)
_log: deque = deque(maxlen=200)
_sequence = itertools.count(1)
_lock = threading.Lock()

# Values that may appear in the log as they are. Everything else is masked.
_SAFE_KEYS = {
    "status", "code", "request_id", "commune", "reference",
    "expires_in", "accepted", "item", "gaps", "fields",
}


def _proof(member: str, method: str, path: str) -> str:
    message = f"{member}\n{method}\n{path}".encode("utf-8")
    return hmac.new(_PROOF_KEY, message, hashlib.sha256).hexdigest()


def _mask(value) -> str:
    text = str(value)
    return (text[:3] + "•••" + text[-2:]) if len(text) > 6 else "•••"


def describe_token(token: str) -> dict:
    """What a person may see of a signed object: structure, never family data."""
    try:
        header = jwt.get_unverified_header(token)
        claims = jwt.decode(token, options={"verify_signature": False})
    except jwt.InvalidTokenError:
        return {"unreadable": True}
    shown = {}
    for key, value in claims.items():
        if key == "prt":
            shown[key] = _mask(value)
        elif key == "trk":
            shown[key] = [_mask(v) for v in value]
        elif key == "data":
            shown[key] = {section: "••• (not logged)" for section in value}
        elif key == "gaps":
            shown[key] = [gap.get("code", "").split(":", 1)[0] for gap in value]
        else:
            shown[key] = value
    return {"header": header, "claims": shown, "signature": token.split(".")[-1][:16] + "…"}


def _summarise(body):
    if not isinstance(body, dict):
        return None
    shown = {}
    for key, value in body.items():
        if key in ("consent_token", "reply"):
            shown[key] = describe_token(value)
        elif key == "missing_items":
            shown[key] = [str(v).split(":", 1)[0] for v in value]
        elif key == "tracking_numbers":
            shown[key] = [_mask(v) for v in value]
        elif key in _SAFE_KEYS:
            shown[key] = value
        else:
            shown[key] = "•••"
    return shown


def call(sender: str, receiver: str, method: str, path: str, *, label: str,
         json=None, data=None, files=None) -> httpx.Response:
    headers = {"X-Road-Client": sender, "X-CamDX-Proof": _proof(sender, method, path)}
    sent = _summarise(json if json is not None else data)
    if files:
        sent = {**(sent or {}), "file": "(file content not logged)"}
    entry = start(sender, receiver, label, method, path, sent)
    response = None
    try:
        response = httpx.request(
            method, config.BASE_URL + path, headers=headers, json=json,
            data=data, files=files, timeout=10, trust_env=False,
        )
    except httpx.HTTPError:
        pass

    received = None
    if response is not None:
        try:
            received = response.json()
        except ValueError:
            received = None
    status = response.status_code if response is not None else 0
    finish(entry, status, _summarise(received))
    if response is None:
        raise ApiError(502, "exchange_unavailable")
    return response


def start(sender: str, receiver: str, label: str, method: str, path: str, sent,
          via: str = "simulated") -> dict:
    """Log a call as it is sent; finish() adds the reply. Callers pass values already masked.
    via: "simulated" (our CamDX between FirstSteps, commune and MOI) or "sandbox"
    (the organisers' CamDX hackathon sandbox, which holds the MOI registry).
    seq orders the sending, end_seq the reply, on one counter: a call made while another is
    waiting (MOI reading its registry during a release) sits between the two."""
    entry = {
        "seq": next(_sequence), "end_seq": None, "sent_at": now_iso(), "at": None,
        "from": sender, "to": receiver, "via": via, "label": label, "method": method,
        "path": path, "status": None, "ok": None, "ms": None, "sent": sent, "received": None,
        "_started": time.perf_counter(),
    }
    with _lock:
        _log.append(entry)
    return entry


def finish(entry: dict, status: int, received) -> None:
    with _lock:
        entry.update(end_seq=next(_sequence), at=now_iso(), status=status,
                     ok=200 <= status < 300, received=received,
                     ms=round((time.perf_counter() - entry["_started"]) * 1000))


def error_code(response: httpx.Response) -> str:
    try:
        return str(response.json().get("code", "service_error"))
    except (ValueError, AttributeError):
        return "service_error"


def require_member(request: Request) -> str:
    """Who is calling, as CamDX reports it. Anything else is refused."""
    member = request.headers.get("x-road-client", "")
    proof = request.headers.get("x-camdx-proof", "")
    expected = _proof(member, request.method, request.url.path)
    if not member or not hmac.compare_digest(proof.encode("utf-8"), expected.encode("utf-8")):
        raise ApiError(403, "caller_not_verified")
    return member


def log_entries() -> list:
    with _lock:
        return [{k: v for k, v in e.items() if not k.startswith("_")} for e in _log]


def clear_log() -> None:
    with _lock:
        _log.clear()
