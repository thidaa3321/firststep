"""MoI release point. Data comes from the organisers' CamDX sandbox.

Same rules as before: it releases data only for a consent token that FirstSteps
signed, once, to the commune named in it, for children whose birth notice names
the approving parent. Anything else: nothing.

What is ours and what is theirs:
- Token check and signed reply: ours (the sandbox cannot check consent).
- Birth notices, people, ID documents, birth and marriage records: read live from
  the CamDX sandbox, MoI routes only.
- Fields the sandbox does not hold (mother, time and weight at birth, nationality,
  address), and new births for real sandbox couples: data/moi_supplement.json,
  invented by the team, marked "added by team".
- A birth notice without a child's name is released with a "child_name:<notice>" gap:
  the parent may name the baby later, and the commune asks them for it.
"""
import threading
import uuid

import jwt
from fastapi import APIRouter, Request

from app import camdx, config, sandbox, signing
from app.common import ApiError, Strict, now

router = APIRouter(prefix="/moi")

_private_key = signing.load_key("moi_private.pem")
_firststeps_public_key = signing.load_key("firststeps_public.pem")

_used_tokens: set = set()
_lock = threading.Lock()
# Used-token memory is lost on restart, so older tokens are refused.
_started_at = now()

MOI = "/moi/open-api/v1"
SUPPLEMENT_NOTICES = config.SUPPLEMENT["birth_notices"]
SUPPLEMENT_PEOPLE = config.SUPPLEMENT["people"]
NEW_NOTICES = config.SUPPLEMENT["new_birth_notices"]
SEX = {"F": "Female", "M": "Male"}
ME = "moi"


def _person(person_id: str) -> dict | None:
    """A person from the sandbox, or one the team added. None if neither has them."""
    if person_id in SUPPLEMENT_PEOPLE and person_id.startswith("TEAM-"):
        return {"id": person_id, **SUPPLEMENT_PEOPLE[person_id], "team_record": True}
    return sandbox.get(f"{MOI}/people/{person_id}", caller=ME, label="MOI: read person")


def _with_supplement(value, key: str, extra: dict, added: list):
    """Use the sandbox value; fall back to the team's value and say so."""
    if value not in (None, ""):
        return value
    if extra.get(key) not in (None, ""):
        added.append(key)
        return extra[key]
    return None


def _child(notice: dict) -> dict:
    extra = SUPPLEMENT_NOTICES.get(notice["id"], {})
    person = _person(notice["child_id"]) or {}
    team = bool(notice.get("team_record"))
    added: list = ["child_name", "sex", "date_of_birth"] if team else []
    return {
        "tracking": notice["id"],
        "child_name": person.get("full_name"),
        "child_name_kh": person.get("full_name_kh"),
        "sex": SEX.get(person.get("gender"), "Unspecified"),
        "date_of_birth": notice.get("birth_date"),
        "time_of_birth": _with_supplement(None, "time_of_birth", extra, added),
        "place_of_birth": _with_supplement(None, "place_of_birth", extra, added),
        "birth_weight_g": _with_supplement(None, "birth_weight_g", extra, added),
        "source": "team" if team else "moi",
        "added_by_team": added,
    }


def _national_id(person_id: str) -> str | None:
    documents = sandbox.get_list(f"{MOI}/people/{person_id}/identity-documents",
                                 caller=ME, label="MOI: parent's ID documents")
    valid = [d for d in documents if d.get("document_type") == "NATIONAL_ID"
             and d.get("status") == "VALID"]
    return valid[0]["document_ref"] if valid else None


PARENT_FIELDS = ["name", "date_of_birth", "nationality", "id_number", "address"]


def _parent(person_id: str) -> dict | None:
    person = _person(person_id)
    if person is None:
        return None
    role = "mother" if person.get("gender") == "F" else "father"
    if person.get("team_record"):
        # A parent the sandbox does not hold at all: every field is the team's.
        return {"role": role, "name": person.get("full_name"), "name_kh": person.get("full_name_kh"),
                "date_of_birth": person.get("dob"), "nationality": person.get("nationality"),
                "id_number": person.get("id_number"), "address": person.get("address"),
                "source": "team", "added_by_team": PARENT_FIELDS}
    # The MoI Person record has no nationality or address, so those come from the team.
    extra = SUPPLEMENT_PEOPLE.get(person_id, {})
    added: list = []
    return {
        "role": role, "name": person.get("full_name"), "name_kh": person.get("full_name_kh"),
        "date_of_birth": person.get("dob"),
        "nationality": _with_supplement(None, "nationality", extra, added),
        "id_number": _with_supplement(_national_id(person_id), "id_number", extra, added),
        "address": _with_supplement(None, "address", extra, added),
        "source": "moi", "added_by_team": added,
    }


def _marriage(parent_ids: set) -> dict | None:
    """A registered marriage between the two parents, from MoI civil records."""
    if len(parent_ids) != 2:
        return None
    for person_id in sorted(parent_ids):
        if person_id.startswith("TEAM-"):
            continue
        records = sandbox.get_list(f"{MOI}/people/{person_id}/civil-records",
                                   caller=ME, label="MOI: parents' marriage record")
        for record in records:
            pair = {record.get("person_id"), record.get("related_person_id")}
            if (record.get("record_type") == "MARRIAGE" and pair == parent_ids
                    and record.get("status") in ("REGISTERED", "CORRECTED")):
                return {"certificate_no": record.get("certificate_ref"),
                        "date": record.get("registered_on")}
    return None


def _release(notices: list, fields: list) -> tuple[dict, list]:
    data, gaps = {}, []
    parent_ids: list = []
    for notice in notices:
        for person_id in (notice.get("parent_id"), notice.get("guardian_id"),
                          SUPPLEMENT_NOTICES.get(notice["id"], {}).get("other_parent_id")):
            if person_id and person_id not in parent_ids:
                parent_ids.append(person_id)
    if "birth_notice" in fields:
        data["children"] = [_child(n) for n in notices]
        for child in data["children"]:
            if not (child["child_name"] or "").strip():
                gaps.append({"code": f"child_name:{child['tracking']}", "tracking": child["tracking"],
                             "label": "Baby's name", "kh": "ឈ្មោះទារក"})
    if "parent_identity" in fields:
        parents = [p for p in (_parent(i) for i in parent_ids) if p]
        data["parents"] = sorted(parents, key=lambda p: p["role"], reverse=True)
    if "parent_civil_status" in fields:
        marriage = _marriage(set(parent_ids))
        if marriage:
            data["marriage"] = marriage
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
                                kind="consent-token", audience="moi")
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

    # 4. Every tracking number must be a birth notice that names this parent.
    #    One answer for "no such number" and "not your child".
    parent_id = claims.get("prt") or ""
    tracking = claims.get("trk") or []
    listed = sandbox.get_list(f"{MOI}/people/{parent_id}/birth-notices",
                              caller=ME, label="MOI: parent's birth notices") if parent_id else []
    listed += [{**n, "team_record": True} for n in NEW_NOTICES]
    mine = {n["id"]: n for n in listed
            if parent_id and parent_id in (n.get("parent_id"), n.get("guardian_id"))}
    if not tracking or any(number not in mine for number in tracking):
        raise ApiError(404, "notice_not_verified")

    data, gaps = _release([mine[number] for number in tracking], claims.get("fields") or [])
    reply = signing.sign({
        "typ": "moi-reply", "iss": "moi", "aud": caller, "sub": body.request_id,
        "data": data, "gaps": gaps, "jti": uuid.uuid4().hex,
        "iat": now(), "exp": now() + config.TOKEN_SECONDS,
    }, _private_key)
    return {"reply": reply}
