"""FirstSteps API: sessions, requests, consent records, consent tokens.

Stores the identity reference, tracking numbers, status and timeline.
It never receives or stores family records from MoI.
"""
import hashlib
import json
import re
import secrets
import sqlite3
import threading
import uuid
from contextlib import contextmanager

import jwt
import segno
from fastapi import APIRouter, File, Form, Request, Response, UploadFile

from . import camdx, config, messages, signing
from .common import (ApiError, ChildName, Strict, now, now_iso, require_app_header,
                     require_demo_mode, same_secret)

router = APIRouter(prefix="/api")

COOKIE = "fs_session"
# MoI birth notice ids in the CamDX sandbox, e.g. BIRTH-NOTICE-0007.
TRACKING_FORMAT = re.compile(r"^BIRTH-NOTICE-\d{4}$")
CLOSED = {"withdrawn", "duplicate", "conflict", "rejected"}
# A child may be requested again once the earlier request is finished; the commune's
# duplicate check then shows that a certificate already exists.
OPEN = {"received", "acknowledged", "review", "missing"}
# Which status a commune may move a request to, from each status.
COMMUNE_MOVES = {
    "received": {"acknowledged", "duplicate", "conflict"},
    "acknowledged": {"review", "missing", "rejected", "duplicate"},
    "review": {"missing", "ready", "accepted"},
    "ready": {"collected"},
}

_private_key = signing.load_key("firststeps_private.pem")
_public_key = signing.load_key("firststeps_public.pem")
_lock = threading.RLock()  # guards status changes; never held across a CamDX call


# SQLite from Python's standard library. Values are always passed as parameters.
SCHEMA = """
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS requests;
DROP TABLE IF EXISTS sessions;
CREATE TABLE sessions (
    id_hash TEXT PRIMARY KEY, parent_ref TEXT NOT NULL, csrf TEXT NOT NULL,
    expires_at INTEGER NOT NULL);
CREATE TABLE requests (
    id TEXT PRIMARY KEY, reference TEXT NOT NULL, parent_ref TEXT NOT NULL,
    commune TEXT NOT NULL, tracking TEXT NOT NULL, status TEXT NOT NULL,
    released INTEGER NOT NULL DEFAULT 0, consent_record TEXT NOT NULL,
    missing TEXT NOT NULL DEFAULT '[]', pickup_code TEXT,
    token_expires INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL REFERENCES requests(id),
    code TEXT NOT NULL, at TEXT NOT NULL);
"""

config.RUNTIME_DIR.mkdir(exist_ok=True)
DB_PATH = config.RUNTIME_DIR / "firststeps.db"


@contextmanager
def database():
    """One transaction: saved if the block succeeds, undone if it raises."""
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def reset() -> None:
    """Fresh start: the demo never carries requests over."""
    with _lock, database() as db:
        db.executescript(SCHEMA)


def _parents() -> dict:
    """Stand-in for what CamDigiKey would tell us at login: the MoI person id and a name."""
    return {p["ref"]: p for p in config.load_json("personas.json")}


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _session(request: Request, db, *, write: bool = False):
    cookie = request.cookies.get(COOKIE, "")
    row = None
    if cookie:
        row = db.execute("SELECT * FROM sessions WHERE id_hash = ?", (_hash(cookie),)).fetchone()
    if row is None or row["expires_at"] < now():
        raise ApiError(401, "session_expired")
    if write and not same_secret(request.headers.get("x-csrf-token", ""), row["csrf"]):
        raise ApiError(403, "forbidden")
    return row


def _find(db, request_id: str):
    return db.execute("SELECT * FROM requests WHERE id = ?", (request_id,)).fetchone()


def _own_request(db, request_id: str, parent_ref: str):
    row = _find(db, request_id)
    # Someone else's request looks exactly like one that does not exist.
    if row is None or row["parent_ref"] != parent_ref:
        raise ApiError(404, "not_found")
    return row


def _commune_request(db, request_id: str, member: str):
    row = _find(db, request_id)
    if row is None or member != f"commune:{row['commune']}":
        raise ApiError(404, "not_found")
    return row


def _add_event(db, request_id: str, code: str) -> None:
    db.execute("INSERT INTO events (request_id, code, at) VALUES (?, ?, ?)",
               (request_id, code, now_iso()))


def _view(db, request_id: str) -> dict:
    row = _find(db, request_id)
    events = db.execute("SELECT code, at FROM events WHERE request_id = ? ORDER BY id",
                        (request_id,))
    return {
        "id": row["id"], "reference": row["reference"], "commune": row["commune"],
        "tracking_numbers": json.loads(row["tracking"]), "status": row["status"],
        "released": bool(row["released"]), "missing_items": json.loads(row["missing"]),
        "pickup_code": row["pickup_code"], "created_at": row["created_at"],
        "can_withdraw": (not row["released"] and row["status"] in ("received", "acknowledged")
                         and row["token_expires"] < now()),
        "events": [{"code": e["code"], "at": e["at"]} for e in events],
    }


# ---------------------------------------------------------------- sign-in

@router.get("/config")
def get_config():
    return {"communes": config.COMMUNES, "demo": config.DEMO_MODE,
            "max_children": config.MAX_CHILDREN}


@router.get("/demo/personas")
def personas():
    require_demo_mode()
    return config.load_json("personas.json")


@router.get("/demo/qr.svg")
def qr_code():
    require_demo_mode()
    # Each code says when it stops being valid; the sign-in screen swaps it every 40 seconds.
    qr = segno.make(f"firststeps-simulated-camdigikey:{uuid.uuid4()}:expires={now() + config.QR_SECONDS}",
                    error="m")
    return Response(qr.svg_inline(scale=5, border=2, dark="#183d30", light="#ffffff")
                    .replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1),
                    media_type="image/svg+xml")


class DemoLogin(Strict):
    parent_ref: str


@router.post("/auth/demo-login")
def demo_login(body: DemoLogin, request: Request, response: Response):
    """SIMULATED CamDigiKey. The sample PIN stays in the browser and is never sent."""
    require_demo_mode()
    require_app_header(request)
    parent = _parents().get(body.parent_ref)
    if parent is None:
        raise ApiError(401, "login_failed")
    session_id, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with database() as db:
        old = request.cookies.get(COOKIE, "")
        if old:
            db.execute("DELETE FROM sessions WHERE id_hash = ?", (_hash(old),))
        db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?)",
                   (_hash(session_id), parent["ref"], csrf, now() + config.SESSION_SECONDS))
    response.set_cookie(COOKIE, session_id, max_age=config.SESSION_SECONDS,
                        httponly=True, secure=True, samesite="strict", path="/api")
    return {"name": parent["name"], "kh": parent["kh"], "ref": parent["ref"], "csrf_token": csrf}


@router.get("/me")
def me(request: Request):
    with database() as db:
        session = _session(request, db)
        parent = _parents()[session["parent_ref"]]
        return {"name": parent["name"], "kh": parent["kh"], "ref": parent["ref"],
                "csrf_token": session["csrf"]}


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response):
    with database() as db:
        session = _session(request, db, write=True)
        db.execute("DELETE FROM sessions WHERE id_hash = ?", (session["id_hash"],))
    response.delete_cookie(COOKIE, path="/api")


# ---------------------------------------------------------------- parent requests

class NewRequest(Strict):
    tracking_numbers: list[str]
    commune_id: str
    approved: bool


@router.post("/requests", status_code=201)
def create_request(body: NewRequest, request: Request):
    tracking = [t.strip().upper() for t in body.tracking_numbers]
    with _lock, database() as db:
        session = _session(request, db, write=True)
        if (not body.approved or body.commune_id not in config.COMMUNE_IDS
                or not 1 <= len(tracking) <= config.MAX_CHILDREN
                or len(set(tracking)) != len(tracking)
                or not all(TRACKING_FORMAT.match(t) for t in tracking)):
            raise ApiError(422, "invalid_request")
        mine = db.execute("SELECT status, tracking FROM requests WHERE parent_ref = ? AND commune = ?",
                          (session["parent_ref"], body.commune_id))
        for other in mine:
            if other["status"] in OPEN and set(json.loads(other["tracking"])) & set(tracking):
                raise ApiError(409, "already_open")

        request_id = uuid.uuid4().hex
        reference = "FS-" + request_id[:6].upper()
        # The long-lived approval stays here. The commune only ever gets 5-minute tokens.
        consent = signing.sign({
            "typ": "consent-record", "iss": "firststeps", "aud": "firststeps",
            "sub": request_id, "prt": session["parent_ref"], "trk": tracking,
            "commune": f"commune:{body.commune_id}", "fields": list(messages.CONSENT_FIELDS),
            "iat": now(), "exp": now() + config.CONSENT_SECONDS,
        }, _private_key)
        db.execute(
            "INSERT INTO requests (id, reference, parent_ref, commune, tracking, status,"
            " consent_record, created_at) VALUES (?, ?, ?, ?, ?, 'received', ?, ?)",
            (request_id, reference, session["parent_ref"], body.commune_id,
             json.dumps(tracking), consent, now_iso()))
        _add_event(db, request_id, "received")

    try:
        sent = camdx.call(
            "firststeps", f"commune:{body.commune_id}", "POST", "/commune/cases",
            label="New case", json=messages.NewCase(
                request_id=request_id, reference=reference, tracking_numbers=tracking,
                commune=body.commune_id).model_dump())
        delivered = sent.status_code == 202
    except ApiError:
        delivered = False
    if not delivered:
        with _lock, database() as db:
            db.execute("DELETE FROM events WHERE request_id = ?", (request_id,))
            db.execute("DELETE FROM requests WHERE id = ?", (request_id,))
        raise ApiError(502, "exchange_unavailable")
    with database() as db:
        return _view(db, request_id)


@router.get("/requests")
def list_requests(request: Request):
    with database() as db:
        session = _session(request, db)
        rows = db.execute("SELECT id FROM requests WHERE parent_ref = ? ORDER BY rowid DESC",
                          (session["parent_ref"],)).fetchall()
        return [_view(db, row["id"]) for row in rows]


@router.get("/requests/{request_id}")
def get_request(request_id: str, request: Request):
    with database() as db:
        session = _session(request, db)
        _own_request(db, request_id, session["parent_ref"])
        return _view(db, request_id)


@router.post("/requests/{request_id}/withdraw")
def withdraw(request_id: str, request: Request):
    with _lock, database() as db:
        session = _session(request, db, write=True)
        row = _own_request(db, request_id, session["parent_ref"])
        if row["released"] or row["status"] not in ("received", "acknowledged"):
            raise ApiError(409, "out_of_date")
        if row["token_expires"] >= now():
            raise ApiError(409, "release_in_progress")
        db.execute("UPDATE requests SET status = 'withdrawn' WHERE id = ?", (request_id,))
        _add_event(db, request_id, "withdrawn")
        commune = row["commune"]
        view = _view(db, request_id)
    camdx.call("firststeps", f"commune:{commune}", "POST",
               f"/commune/cases/{request_id}/withdrawn", label="Approval withdrawn")
    return view


def _file_type(content: bytes) -> str | None:
    """Judged by the first bytes, not by the file name or what the browser says."""
    if content.startswith(b"%PDF-"):
        return "application/pdf"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


@router.post("/requests/{request_id}/uploads")
def upload(request_id: str, request: Request, item: str = Form(...), file: UploadFile = File(...)):
    with database() as db:
        session = _session(request, db, write=True)
        row = _own_request(db, request_id, session["parent_ref"])
        if (row["status"] != "missing" or item != "marriage_certificate"
                or item not in json.loads(row["missing"])):
            raise ApiError(409, "out_of_date")
        commune = row["commune"]
    content = file.file.read(config.MAX_UPLOAD_BYTES + 1)
    kind = _file_type(content)
    if not content or len(content) > config.MAX_UPLOAD_BYTES or kind is None:
        raise ApiError(422, "bad_file")
    extension = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png"}[kind]
    # Passed straight on to the commune. FirstSteps keeps no copy.
    sent = camdx.call("firststeps", f"commune:{commune}", "POST",
                      f"/commune/cases/{request_id}/uploads", label="Forward uploaded document",
                      data={"item": item}, files={"file": (f"{item}.{extension}", content, kind)})
    if sent.status_code != 202:
        raise ApiError(502, "exchange_unavailable")
    with _lock, database() as db:
        row = _find(db, request_id)
        missing = [m for m in json.loads(row["missing"]) if m != item]
        db.execute("UPDATE requests SET missing = ?, status = ? WHERE id = ?",
                   (json.dumps(missing), "missing" if missing else "review", request_id))
        _add_event(db, request_id, "uploaded")
        return _view(db, request_id)


@router.post("/requests/{request_id}/child-name")
def submit_child_name(request_id: str, body: ChildName, request: Request):
    """The parent names a baby whose birth notice had no name. Relayed, never stored here."""
    with database() as db:
        session = _session(request, db, write=True)
        row = _own_request(db, request_id, session["parent_ref"])
        item = f"child_name:{body.tracking}"
        if row["status"] != "missing" or item not in json.loads(row["missing"]):
            raise ApiError(409, "out_of_date")
        commune = row["commune"]
    name = body.clean()
    sent = camdx.call("firststeps", f"commune:{commune}", "POST",
                      f"/commune/cases/{request_id}/child-name",
                      label="Forward baby's name from parent",
                      json=messages.ChildNameForward(**name).model_dump())
    if sent.status_code != 202:
        raise ApiError(502, "exchange_unavailable")
    with _lock, database() as db:
        row = _find(db, request_id)
        missing = [m for m in json.loads(row["missing"]) if m != item]
        db.execute("UPDATE requests SET missing = ?, status = ? WHERE id = ?",
                   (json.dumps(missing), "missing" if missing else "review", request_id))
        _add_event(db, request_id, "name_submitted")
        return _view(db, request_id)


# ---------------------------------------------------------------- calls from communes (via CamDX)

@router.post("/requests/{request_id}/consent-token")
def consent_token(request_id: str, request: Request):
    member = camdx.require_member(request)
    with _lock, database() as db:
        row = _commune_request(db, request_id, member)
        if row["status"] == "withdrawn":
            raise ApiError(409, "withdrawn")
        if row["released"]:
            raise ApiError(409, "already_released")
        if row["status"] != "acknowledged":  # only once the commune has taken the request on
            raise ApiError(409, "out_of_date")
        try:
            consent = signing.verify(row["consent_record"], _public_key,
                                     kind="consent-record", audience="firststeps")
        except jwt.InvalidTokenError:
            raise ApiError(403, "consent_invalid") from None
        if consent["sub"] != request_id or consent["commune"] != member:
            raise ApiError(403, "consent_invalid")
        expires = now() + config.TOKEN_SECONDS
        # Built through the published schema, so a token never leaves in another shape.
        claims = messages.ConsentToken(
            typ="consent-token", iss="firststeps", aud="moi", sub=request_id,
            commune=member, prt=consent["prt"], trk=consent["trk"],
            fields=consent["fields"], jti=uuid.uuid4().hex, iat=now(), exp=expires)
        token = signing.sign(claims.model_dump(), _private_key)
        db.execute("UPDATE requests SET token_expires = ? WHERE id = ?", (expires, request_id))
    return messages.ConsentTokenReply(consent_token=token,
                                      expires_in=config.TOKEN_SECONDS).model_dump()


@router.post("/requests/{request_id}/status", status_code=204)
def update_status(request_id: str, body: messages.StatusUpdate, request: Request):
    member = camdx.require_member(request)
    with _lock, database() as db:
        row = _commune_request(db, request_id, member)
        if body.status not in COMMUNE_MOVES.get(row["status"], set()):
            raise ApiError(409, "out_of_date")
        if body.status in ("review", "missing") and row["status"] == "acknowledged":
            if not row["token_expires"]:
                raise ApiError(409, "out_of_date")
            db.execute("UPDATE requests SET released = 1 WHERE id = ?", (request_id,))
        if body.status != "accepted":  # "accepted" only adds a timeline line
            db.execute("UPDATE requests SET status = ? WHERE id = ?", (body.status, request_id))
        if body.status == "missing":
            db.execute("UPDATE requests SET missing = ? WHERE id = ?",
                       (json.dumps(body.missing_items), request_id))
        if body.status == "ready":
            db.execute("UPDATE requests SET pickup_code = ? WHERE id = ?",
                       (body.pickup_code, request_id))
        _add_event(db, request_id, body.status)


# ---------------------------------------------------------------- demo display

@router.get("/camdx-log")
def camdx_log():
    require_demo_mode()
    return camdx.log_entries()


reset()
