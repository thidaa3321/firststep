"""MOCK of the GDI registry. Synthetic data only.

Holds its own private key and FirstSteps' PUBLIC key. It releases data only for
a consent token that FirstSteps signed, once, to the commune named in it, for
children whose birth notice names the approving parent. Anything else: nothing.
"""
import threading
import uuid

import jwt
from fastapi import APIRouter, Request

from app import camdx, config, signing
from app.common import ApiError, Strict, now

router = APIRouter(prefix="/gdi")

_private_key = signing.load_key("gdi_private.pem")
_firststeps_public_key = signing.load_key("firststeps_public.pem")

_used_tokens: set = set()
_lock = threading.Lock()
# Used-token memory is lost on restart, so older tokens are refused.
_started_at = now()

NOTICES = {n["tracking"]: n for n in config.load_json("notices.json")["notices"]}
_registry = config.load_json("parents.json")
PERSONS = {p["ref"]: p for p in _registry["parents"]}
MARRIAGES = _registry["marriages"]


def _same_person(on_notice: dict, person: dict) -> bool:
    """Birth notices carry name and phone, not an ID number (Prakas 4772)."""
    def norm(text):
        return "".join(text.split()).casefold()
    return (norm(on_notice["name"]) == norm(person["name"])
            and norm(on_notice["phone"]) == norm(person["phone"]))


def _find_person(on_notice: dict) -> dict | None:
    return next((p for p in PERSONS.values() if _same_person(on_notice, p)), None)


def _release(tracking: list, fields: list) -> tuple[dict, list]:
    notices = [NOTICES[t] for t in tracking]
    parents = {}
    for notice in notices:
        for role in ("mother", "father"):
            person = _find_person(notice[role])
            if person:
                parents[person["ref"]] = (role, person)
    data, gaps = {}, []
    if "birth_notice" in fields:
        keep = ("tracking", "child_name", "sex", "date_of_birth", "time_of_birth",
                "place_of_birth", "birth_weight_g")
        data["children"] = [{k: n[k] for k in keep} for n in notices]
    if "parent_identity" in fields:
        keep = ("name", "date_of_birth", "nationality", "id_number", "address")
        data["parents"] = [{"role": role, **{k: person[k] for k in keep}}
                           for role, person in sorted(parents.values(), key=lambda v: v[0],
                                                      reverse=True)]
    if "parent_civil_status" in fields:
        marriage = next((m for m in MARRIAGES if set(m["parents"]) <= set(parents)), None)
        if marriage:
            data["marriage"] = {k: marriage[k] for k in ("certificate_no", "date", "commune")}
        else:
            gaps.append({"code": "marriage_certificate", "label": "Marriage certificate",
                         "kh": "សំបុត្រអាពាហ៍ពិពាហ៍"})
    return data, gaps


class Release(Strict):
    request_id: str
    consent_token: str


@router.post("/release")
def release(body: Release, request: Request):
    caller = camdx.require_member(request)

    # 1. Signature first. Without it nothing else in the token means anything.
    try:
        claims = signing.verify(body.consent_token, _firststeps_public_key,
                                kind="consent-token", audience="gdi")
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "token_expired") from None
    except jwt.InvalidTokenError:
        raise ApiError(401, "token_invalid") from None

    # 2. Then the contents.
    if not claims.get("jti") or claims["iat"] < _started_at:
        raise ApiError(401, "token_invalid")
    if claims.get("commune") != caller:
        raise ApiError(403, "wrong_caller")
    if claims["sub"] != body.request_id:
        raise ApiError(403, "request_mismatch")

    # 3. Mark used before releasing, so two calls can never both get data.
    with _lock:
        if claims["jti"] in _used_tokens:
            raise ApiError(409, "token_already_used")
        _used_tokens.add(claims["jti"])

    parent = PERSONS.get(claims.get("prt"))
    tracking = claims.get("trk") or []
    for number in tracking:
        notice = NOTICES.get(number)
        # One answer for "no such number" and "not your child".
        if (parent is None or notice is None
                or not any(_same_person(notice[r], parent) for r in ("mother", "father"))):
            raise ApiError(404, "notice_not_verified")
    if not tracking:
        raise ApiError(404, "notice_not_verified")

    data, gaps = _release(tracking, claims.get("fields") or [])
    reply = signing.sign({
        "typ": "gdi-reply", "iss": "gdi", "aud": caller, "sub": body.request_id,
        "data": data, "gaps": gaps, "jti": uuid.uuid4().hex,
        "iat": now(), "exp": now() + config.TOKEN_SECONDS,
    }, _private_key)
    return {"reply": reply}
