"""MOCK of a commune civil registration office.

Holds only MoI's PUBLIC key, so it can check MoI's replies but cannot create a
consent token or a MoI reply. The duplicate check reads MoI birth records from the
organisers' CamDX sandbox, plus the certificates issued during this demo.
"""
import secrets
import threading

import jwt
from fastapi import APIRouter, File, Form, Request, Response, UploadFile
from pydantic import BaseModel

from app import camdx, config, sandbox, signing
from app.common import (ApiError, ChildName, Strict, now, now_iso, require_app_header,
                        require_demo_mode, same_secret)

router = APIRouter(prefix="/commune")

COOKIE = "officer_session"
OPEN_STATES = {"received", "checked", "review", "missing"}

_moi_public_key = signing.load_key("moi_public.pem")
_lock = threading.RLock()  # one officer action at a time

_cases: dict = {}
_certificates: list = []  # issued during this demo; the sandbox is read-only
_officers: dict = {}
_accepted_replies: set = set()


def reset() -> None:
    with _lock:
        _cases.clear()
        _officers.clear()
        _certificates.clear()


reset()


# ---------------------------------------------------------------- from FirstSteps (via CamDX)

def _require_firststeps(request: Request) -> None:
    if camdx.require_member(request) != "firststeps":
        raise ApiError(403, "forbidden")


class NewCase(Strict):
    request_id: str
    reference: str
    tracking_numbers: list[str]
    commune: str


@router.post("/cases", status_code=202)
def new_case(body: NewCase, request: Request):
    _require_firststeps(request)
    if body.commune not in config.COMMUNE_IDS or body.request_id in _cases:
        raise ApiError(409, "invalid_request")
    _cases[body.request_id] = {
        "request_id": body.request_id, "reference": body.reference,
        "tracking_numbers": body.tracking_numbers, "commune": body.commune,
        "status": "received", "created_at": now_iso(), "order": len(_cases),
        "registry_check": None, "data": None, "gaps": [], "uploads": [],
        "used_token": None, "certificates": [], "replay": None, "names": {},
    }
    return {"accepted": True}


@router.post("/cases/{request_id}/withdrawn", status_code=204)
def withdrawn(request_id: str, request: Request):
    _require_firststeps(request)
    if request_id in _cases:
        _cases[request_id]["status"] = "withdrawn"


@router.post("/cases/{request_id}/uploads", status_code=202)
def receive_upload(request_id: str, request: Request, item: str = Form(...),
                   file: UploadFile = File(...)):
    _require_firststeps(request)
    with _lock:
        case = _cases.get(request_id)
        if case is None:
            raise ApiError(404, "not_found")
        if (case["status"] != "missing" or item != "marriage_certificate"
                or item not in _outstanding(case)):
            raise ApiError(409, "out_of_date")
        content = file.file.read(config.MAX_UPLOAD_BYTES + 1)
        if len(content) > config.MAX_UPLOAD_BYTES:
            raise ApiError(422, "bad_file")
        case["uploads"].append({
            "item": item, "name": file.filename, "type": file.content_type,
            "size": len(content), "state": "to_review", "content": content,
        })
        case["status"] = "missing" if _outstanding(case) else "review"
        return {"accepted": True}


def _outstanding(case: dict) -> list:
    """Missing items the parent has not sent yet (or that were sent back)."""
    supplied = {u["item"] for u in case["uploads"] if u["state"] in ("accepted", "to_review")}
    supplied |= {f"child_name:{t}" for t, n in case["names"].items()
                 if n["state"] in ("accepted", "to_review")}
    return [g["code"] for g in case["gaps"] if g["code"] not in supplied]


@router.post("/cases/{request_id}/child-name", status_code=202)
def receive_child_name(request_id: str, body: ChildName, request: Request):
    _require_firststeps(request)
    with _lock:
        case = _cases.get(request_id)
        if case is None:
            raise ApiError(404, "not_found")
        if case["status"] != "missing" or f"child_name:{body.tracking}" not in _outstanding(case):
            raise ApiError(409, "out_of_date")
        case["names"][body.tracking] = {**body.clean(), "state": "to_review"}
        case["status"] = "missing" if _outstanding(case) else "review"
        return {"accepted": True}


# ---------------------------------------------------------------- officer sign-in (demo only)

class OfficerLogin(Strict):
    commune: str


@router.post("/demo-login")
def officer_login(body: OfficerLogin, request: Request, response: Response):
    require_demo_mode()
    require_app_header(request)
    if body.commune not in config.COMMUNE_IDS:
        raise ApiError(401, "login_failed")
    session_id, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    _officers.pop(request.cookies.get(COOKIE, ""), None)
    _officers[session_id] = {"commune": body.commune, "csrf": csrf,
                             "expires_at": now() + config.SESSION_SECONDS}
    response.set_cookie(COOKIE, session_id, max_age=config.SESSION_SECONDS,
                        httponly=True, secure=True, samesite="strict", path="/commune")
    return {"commune": body.commune, "csrf_token": csrf}


def _officer(request: Request, *, write: bool = False) -> dict:
    officer = _officers.get(request.cookies.get(COOKIE, ""))
    if officer is None or officer["expires_at"] < now():
        raise ApiError(401, "session_expired")
    if write and not same_secret(request.headers.get("x-csrf-token", ""), officer["csrf"]):
        raise ApiError(403, "forbidden")
    return officer


@router.get("/me")
def officer_me(request: Request):
    officer = _officer(request)
    return {"commune": officer["commune"], "csrf_token": officer["csrf"]}


@router.post("/logout", status_code=204)
def officer_logout(request: Request, response: Response):
    _officer(request, write=True)
    _officers.pop(request.cookies.get(COOKIE, ""), None)
    response.delete_cookie(COOKIE, path="/commune")


# ---------------------------------------------------------------- officer work

def _case(request_id: str, officer: dict) -> dict:
    case = _cases.get(request_id)
    if case is None or case["commune"] != officer["commune"]:
        raise ApiError(404, "not_found")
    return case


def _view(case: dict) -> dict:
    hidden = {"used_token", "uploads", "order"}
    view = {k: v for k, v in case.items() if k not in hidden}
    view["uploads"] = [{k: v for k, v in u.items() if k != "content"} for u in case["uploads"]]
    view["can_replay"] = case["used_token"] is not None
    return view


def _member(case: dict) -> str:
    return f"commune:{case['commune']}"


def _push_status(case: dict, status: str, **extra) -> None:
    sent = camdx.call(_member(case), "firststeps", "POST",
                      f"/api/requests/{case['request_id']}/status",
                      label=f"Status update: {status}", json={"status": status, **extra})
    if sent.status_code != 204:
        raise ApiError(sent.status_code, camdx.error_code(sent))


@router.get("/cases")
def list_cases(request: Request):
    officer = _officer(request)
    mine = [c for c in _cases.values() if c["commune"] == officer["commune"]]
    return [_view(c) for c in sorted(mine, key=lambda c: c["order"], reverse=True)]


@router.get("/cases/{request_id}")
def get_case(request_id: str, request: Request):
    return _view(_case(request_id, _officer(request)))


@router.get("/cases/{request_id}/uploads/{index}")
def view_upload(request_id: str, index: int, request: Request):
    case = _case(request_id, _officer(request))
    if not 0 <= index < len(case["uploads"]):
        raise ApiError(404, "not_found")
    upload = case["uploads"][index]
    return Response(upload["content"], media_type=upload["type"], headers={
        "Content-Disposition": f'attachment; filename="document-{index + 1}.{upload["name"].rsplit(".", 1)[-1]}"'})


def _registered_in_moi(number: str, member: str) -> dict | None:
    """A birth already registered in MoI civil records for this birth notice."""
    records = sandbox.get_list("/moi/open-api/v1/civil-records", caller=member,
                               label="MOI: is this birth already registered?",
                               params={"record_type": "BIRTH", "birth_notice_id": number})
    for record in records:
        if record.get("birth_notice_id") == number and record.get("status") in ("REGISTERED", "CORRECTED"):
            area = record.get("registration_area_id")
            return {"tracking": number, "certificate_no": record.get("certificate_ref"),
                    "commune": config.COMMUNE_OF_AREA.get(area, area)}
    return None


@router.post("/cases/{request_id}/duplicate-check")
def duplicate_check(request_id: str, request: Request):
    with _lock:
        case = _case(request_id, _officer(request, write=True))
        if case["status"] != "received":
            raise ApiError(409, "out_of_date")
        results = []
        for number in case["tracking_numbers"]:
            issued = (next((c for c in _certificates if c["tracking"] == number), None)
                      or _registered_in_moi(number, _member(case)))
            earlier = next((c for c in _cases.values()
                            if c["order"] < case["order"] and number in c["tracking_numbers"]
                            and c["status"] in OPEN_STATES), None)
            if issued:
                results.append({"tracking": number, "outcome": "issued",
                                "commune": issued["commune"]})
            elif earlier:
                results.append({"tracking": number, "outcome": "pending",
                                "commune": earlier["commune"]})
            else:
                results.append({"tracking": number, "outcome": "clear", "commune": None})
        outcomes = {r["outcome"] for r in results}
        status = ("duplicate" if "issued" in outcomes
                  else "conflict" if "pending" in outcomes else "checked")
        _push_status(case, status)
        case["registry_check"] = {"at": now_iso(), "results": results}
        case["status"] = status
        return _view(case)


@router.post("/cases/{request_id}/fetch")
def fetch_from_moi(request_id: str, request: Request):
    with _lock:
        case = _case(request_id, _officer(request, write=True))
        if case["status"] != "checked":
            raise ApiError(409, "already_released" if case["used_token"] else "out_of_date")
        member = _member(case)

        asked = camdx.call(member, "firststeps", "POST",
                           f"/api/requests/{request_id}/consent-token",
                           label="Ask FirstSteps for a consent token", json={})
        if asked.status_code != 200:
            raise ApiError(asked.status_code, camdx.error_code(asked))
        token = asked.json()["consent_token"]

        released = camdx.call(member, "moi", "POST", "/moi/release",
                              label="Request data from MOI",
                              json={"request_id": request_id, "consent_token": token})
        case["used_token"] = token
        if released.status_code != 200:
            code = camdx.error_code(released)
            if code == "notice_not_verified":
                _push_status(case, "rejected")
                case["status"] = "rejected"
                return _view(case)
            raise ApiError(released.status_code, code)

        # Trust the reply only if MoI signed it, for us, about this case, just now.
        try:
            reply = signing.verify(released.json()["reply"], _moi_public_key,
                                   kind="moi-reply", audience=member)
        except jwt.InvalidTokenError:
            raise ApiError(502, "reply_invalid") from None
        if (reply["sub"] != request_id or reply["iat"] < now() - config.TOKEN_SECONDS
                or reply["jti"] in _accepted_replies):
            raise ApiError(502, "reply_invalid")
        _accepted_replies.add(reply["jti"])

        status = "missing" if reply["gaps"] else "review"
        _push_status(case, status, missing_items=[g["code"] for g in reply["gaps"]])
        case["data"], case["gaps"], case["status"] = reply["data"], reply["gaps"], status
        return _view(case)


@router.post("/cases/{request_id}/replay")
def replay(request_id: str, request: Request):
    """Security demo: send the already used token to MoI again."""
    require_demo_mode()
    with _lock:
        case = _case(request_id, _officer(request, write=True))
        if not case["used_token"]:
            raise ApiError(409, "out_of_date")
        again = camdx.call(_member(case), "moi", "POST", "/moi/release",
                           label="REPLAY of a used token",
                           json={"request_id": request_id, "consent_token": case["used_token"]})
        case["replay"] = {
            "at": now_iso(), "refused": again.status_code != 200,
            "code": camdx.error_code(again) if again.status_code != 200 else None,
        }
        return _view(case)


class Review(BaseModel):
    model_config = {"extra": "forbid"}
    accept: bool


@router.post("/cases/{request_id}/review")
def review_upload(request_id: str, body: Review, request: Request):
    with _lock:
        case = _case(request_id, _officer(request, write=True))
        waiting = [u for u in case["uploads"] if u["state"] == "to_review"]
        names = [n for n in case["names"].values() if n["state"] == "to_review"]
        if case["status"] != "review" or not (waiting or names):
            raise ApiError(409, "out_of_date")
        if body.accept:
            _push_status(case, "accepted")
        else:
            _push_status(case, "missing", missing_items=[u["item"] for u in waiting]
                         + [f"child_name:{n['tracking']}" for n in names])
            case["status"] = "missing"
        for submission in waiting + names:
            submission["state"] = "accepted" if body.accept else "rejected"
        return _view(case)


@router.post("/cases/{request_id}/issue")
def issue(request_id: str, request: Request):
    with _lock:
        case = _case(request_id, _officer(request, write=True))
        accepted = {u["item"] for u in case["uploads"] if u["state"] == "accepted"}
        accepted |= {f"child_name:{t}" for t, n in case["names"].items() if n["state"] == "accepted"}
        if (case["status"] != "review" or case["data"] is None
                or any(g["code"] not in accepted for g in case["gaps"])):
            raise ApiError(409, "review_needed")
        # One certificate per child, and never a second one.
        if any(c["tracking"] in case["tracking_numbers"] for c in _certificates):
            raise ApiError(409, "already_issued")
        new = [{"tracking": t, "certificate_no": f"SIM-BC-2026-{secrets.randbelow(10000):04d}",
                "commune": case["commune"], "issued_on": now_iso()[:10]}
               for t in case["tracking_numbers"]]
        for cert in new:
            child = next(c for c in case["data"]["children"] if c["tracking"] == cert["tracking"])
            name = case["names"].get(cert["tracking"])
            cert["child_name"] = (f"{name['surname']} {name['given_name']}" if name
                                  else child.get("child_name"))
            if not cert["child_name"]:  # never a certificate without a name
                raise ApiError(409, "review_needed")
        pickup = secrets.token_hex(3).upper()
        _push_status(case, "ready", pickup_code=pickup)
        _certificates.extend(new)
        case["certificates"], case["status"], case["pickup_code"] = new, "ready", pickup
        return _view(case)


@router.post("/cases/{request_id}/collect")
def collect(request_id: str, request: Request):
    with _lock:
        case = _case(request_id, _officer(request, write=True))
        if case["status"] != "ready":
            raise ApiError(409, "out_of_date")
        _push_status(case, "collected")
        case["status"] = "collected"
        return _view(case)
