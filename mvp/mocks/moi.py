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
# Tracking numbers MOI has already released data for (simulated MOI memory, cleared on demo
# reset). A number that comes back is refused, for any parent or commune.
_released_notices: set = set()
_lock = threading.Lock()
# Used-token memory is lost on restart, so older tokens are refused.
_started_at = now()

MOI = "/moi/open-api/v1"
SUPPLEMENT_NOTICES = config.SUPPLEMENT["birth_notices"]
SUPPLEMENT_PEOPLE = config.SUPPLEMENT["people"]
NEW_NOTICES = config.SUPPLEMENT["new_birth_notices"]
SEX = {"F": "Female", "M": "Male"}
ME = "moi"


def reset() -> None:
    with _lock:
        _released_notices.clear()


def _person(person_id: str) -> dict | None:
    """A person from the sandbox, or one the team added. None if neither has them."""
    if person_id in SUPPLEMENT_PEOPLE and person_id.startswith("TEAM-"):
        return {"id": person_id, **SUPPLEMENT_PEOPLE[person_id], "team_record": True}
    return sandbox.get(f"{MOI}/people/{person_id}", caller=ME, label="MOI: person record")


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
MOP = "/mop/open-api/v1"


class Places:
    """The Ministry of Planning's area code list, read once per release and only if needed."""

    def __init__(self):
        self._by_id = None

    def address(self, area_id: str) -> dict | None:
        if self._by_id is None:
            areas = sandbox.get_list(f"{MOP}/geo-areas", caller=ME,
                                     label="MOP: area code list (names for area codes)")
            self._by_id = {a["id"]: a for a in areas}
            self._by_code = {a["code"]: a for a in areas}
        area = self._by_id.get(area_id)
        if area is None:
            return None
        chain = []
        while area is not None and len(chain) < 5:
            chain.append(area)
            area = self._by_code.get(area.get("parent_code"))
        return {"address": ", ".join(a["name_en"] for a in chain),
                "address_kh": " ".join(a["name_kh"] for a in chain),
                "address_area": f"{chain[0]['code']} ({chain[0].get('code_list_version')})"}


def _residence(person_id: str, places: Places) -> dict | None:
    """Where MOI says the person lives now: their active residence's area, named by MOP."""
    records = sandbox.get_list(f"{MOI}/people/{person_id}/residences",
                               caller=ME, label="MOI: parent's residence")
    active = sorted((r for r in records if r.get("status") == "ACTIVE" and r.get("area_id")),
                    key=lambda r: r.get("valid_from") or "", reverse=True)
    return places.address(active[0]["area_id"]) if active else None


def _parent(person_id: str, places: "Places | None") -> dict | None:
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
    # The MoI Person record has no nationality, so that comes from the team. The address comes
    # from the person's MoI residence, named with MoP's area code list; the team's only if none.
    extra = SUPPLEMENT_PEOPLE.get(person_id, {})
    added: list = []
    home = (_residence(person_id, places) if places else None) or {}  # only if the address is approved
    return {
        "role": role, "name": person.get("full_name"), "name_kh": person.get("full_name_kh"),
        "date_of_birth": person.get("dob"),
        "nationality": _with_supplement(None, "nationality", extra, added),
        "id_number": _with_supplement(_national_id(person_id), "id_number", extra, added),
        "address": _with_supplement(home.get("address"), "address", extra, added),
        "address_kh": home.get("address_kh"), "address_area": home.get("address_area"),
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


# What a consent token may ask for, in MOI's own names ("subject:Entity.field"; ext_ = not in
# the sandbox, team mock). Each maps to the key it fills in MOI's reply. MOI releases only the
# fields a token lists, and refuses a token that lists anything else.
CHILD_FIELDS = {
    "child:BirthNotice.birth_date": "date_of_birth",
    "child:BirthNotice.ext_time_of_birth": "time_of_birth",
    "child:BirthNotice.ext_place_of_birth": "place_of_birth",
    "child:BirthNotice.ext_birth_weight_g": "birth_weight_g",
    "child:Person.full_name": "child_name",
    "child:Person.full_name_kh": "child_name_kh",
    "child:Person.gender": "sex",
}
PARENT_FIELDS_BY_CODE = {
    "parent:Person.full_name": "name",
    "parent:Person.full_name_kh": "name_kh",
    "parent:Person.dob": "date_of_birth",
    "parent:Person.gender": "role",
    "parent:Person.ext_nationality": "nationality",
    "parent:Residence.area_id": ("address", "address_kh", "address_area"),
    "parent:IdentityDocument[NATIONAL_ID].document_ref": "id_number",
}
MARRIAGE_FIELDS = {
    "parent:CivilRecord[MARRIAGE].certificate_ref": "certificate_no",
    "parent:CivilRecord[MARRIAGE].registered_on": "date",
}
KNOWN_FIELDS = {"child:BirthNotice.id", *CHILD_FIELDS, *PARENT_FIELDS_BY_CODE, *MARRIAGE_FIELDS}
ALWAYS = {"tracking", "source", "added_by_team"}  # which record it is, and where it came from


def _keys(value) -> tuple:
    return value if isinstance(value, tuple) else (value,)


def _only(record: dict, allowed: dict, fields: set) -> dict:
    keep = ALWAYS | {key for code, keys in allowed.items() if code in fields for key in _keys(keys)}
    record = {k: v for k, v in record.items() if k in keep}
    if "added_by_team" in record:
        record["added_by_team"] = [k for k in record["added_by_team"] if k in keep]
    return record


def _release(notices: list, fields: list) -> tuple[dict, list]:
    fields = set(fields)
    data, gaps = {}, []
    parent_ids: list = []
    for notice in notices:
        for person_id in (notice.get("parent_id"), notice.get("guardian_id"),
                          SUPPLEMENT_NOTICES.get(notice["id"], {}).get("other_parent_id")):
            if person_id and person_id not in parent_ids:
                parent_ids.append(person_id)
    if "child:BirthNotice.id" in fields:
        children = [_child(n) for n in notices]
        if "child:Person.full_name" in fields:
            for child in children:
                if not (child["child_name"] or "").strip():
                    gaps.append({"code": f"child_name:{child['tracking']}", "tracking": child["tracking"],
                                 "label": "Baby's name", "kh": "ឈ្មោះទារក"})
        data["children"] = [_only(c, CHILD_FIELDS, fields) for c in children]
    if fields & set(PARENT_FIELDS_BY_CODE):
        places = Places() if "parent:Residence.area_id" in fields else None
        parents = [p for p in (_parent(i, places) for i in parent_ids) if p]
        parents = sorted(parents, key=lambda p: p["role"], reverse=True)
        data["parents"] = [_only(p, PARENT_FIELDS_BY_CODE, fields) for p in parents]
    if fields & set(MARRIAGE_FIELDS):
        marriage = _marriage(set(parent_ids))
        if marriage:
            data["marriage"] = {key: marriage[key] for code, key in MARRIAGE_FIELDS.items()
                                if code in fields}
        else:
            gaps.append({"code": "marriage_certificate", "label": "Marriage certificate",
                         "kh": "សំបុត្រអាពាហ៍ពិពាហ៍"})
    return data, gaps


def _log_decision(label: str, check: str, status: int, result: dict) -> None:
    """One of MOI's own decisions. No call is made; the row shows the step."""
    entry = camdx.start(ME, ME, label, "CHECK", check, None, via="check")
    camdx.finish(entry, status, result)


def _team_notices(parent_id: str, numbers: list) -> dict:
    """Team birth notices, read only for numbers the sandbox does not hold for this parent."""
    found = {n["id"]: {**n, "team_record": True} for n in NEW_NOTICES
             if n["id"] in numbers and parent_id in (n.get("parent_id"), n.get("guardian_id"))}
    entry = camdx.start(ME, "team-mock", "MOI: check team birth notices (mock data)", "READ",
                        "data/moi_supplement.json", None, via="local")
    camdx.finish(entry, 200, {"numbers_checked": len(numbers), "found": len(found)})
    return found


def _log_team_data(team_notices: int, data: dict) -> None:
    """Our mock file is read locally, so no call shows it. Log one line saying what came from it:
    field names and counts only, never values. Runs only after the numbers are verified."""
    children = data.get("children") or []
    parents = data.get("parents") or []
    used = {
        "birth_notices": team_notices,
        "child_fields": sorted({k for c in children for k in c.get("added_by_team", [])}),
        "parents_not_in_sandbox": sum(1 for p in parents if p.get("source") == "team"),
        "parent_fields": sorted({k for p in parents if p.get("source") != "team"
                                 for k in p.get("added_by_team", [])}),
    }
    used = {k: v for k, v in used.items() if v}
    if not used:
        return
    # The log line names the kinds of data, e.g. "Birth notices, mother's record, nationality".
    kinds = []  # team birth notices are named on the check row, not here
    if set(used.get("child_fields", [])) & {"child_name", "sex", "date_of_birth"}:
        kinds.append("babies' records")
    if set(used.get("child_fields", [])) & {"time_of_birth", "place_of_birth", "birth_weight_g"}:
        kinds.append("birth time, place, weight")
    kinds += sorted({f"{p['role']}'s record" for p in parents if p.get("source") == "team"})
    names = {"nationality": "nationality", "id_number": "ID number", "address": "address"}
    kinds += [names.get(f, f) for f in used.get("parent_fields", [])]
    label = ", ".join(kinds).capitalize() + " (mock data)"
    entry = camdx.start(ME, "team-mock", label, "READ",
                        "data/moi_supplement.json", None, via="local")
    camdx.finish(entry, 200, used)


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
    # Only fields MOI knows, named the way MOI names them. Anything else: refuse.
    fields = claims.get("fields")
    if not isinstance(fields, list) or not fields or not set(fields) <= KNOWN_FIELDS:
        raise ApiError(401, "token_invalid")

    # 3. Mark used before releasing, so two calls can never both get data.
    with _lock:
        if claims["jti"] in _used_tokens:
            raise ApiError(409, "token_already_used")
        _used_tokens.add(claims["jti"])

    # 4. Every tracking number must be a birth notice that names this parent. Checked before
    #    any other read. One answer for "no such number" and "not your child".
    parent_id = claims.get("prt") or ""
    tracking = claims.get("trk") or []
    listed = sandbox.get_list(
        f"{MOI}/people/{parent_id}/birth-notices", caller=ME,
        label="MOI: check tracking number belongs to this parent") if parent_id else []
    mine = {n["id"]: n for n in listed
            if parent_id and parent_id in (n.get("parent_id"), n.get("guardian_id"))}
    unknown = [number for number in tracking if number not in mine]
    team_notices = 0
    if parent_id and unknown:  # team notices only for numbers the sandbox lacks
        team = _team_notices(parent_id, unknown)
        mine.update(team)
        team_notices = len(team)
    verified = bool(tracking) and all(number in mine for number in tracking)
    if not verified:
        _log_decision("MOI: tracking number rejected. Nothing fetched, nothing sent",
                      "birth notice names this parent", 404, {"code": "notice_not_verified"})
        raise ApiError(404, "notice_not_verified")
    _log_decision("MOI: tracking number verified", "birth notice names this parent",
                  200, {"result": "verified"})

    # 5. Only for the verified parent: has this child been requested before? Checked and
    #    recorded in one step, so two releases for one child can never both pass.
    with _lock:
        repeat = any(number in _released_notices for number in tracking)
        if not repeat:
            _released_notices.update(tracking)
    if repeat:
        _log_decision("MOI: already requested for this child. Nothing fetched, nothing sent",
                      "data not released before for this tracking number", 409,
                      {"code": "already_requested"})
        raise ApiError(409, "already_requested")

    # 6. Only now read the rest of the registry and the team mock data.
    data, gaps = _release([mine[number] for number in tracking], fields)
    _log_team_data(team_notices, data)
    reply = signing.sign({
        "typ": "moi-reply", "iss": "moi", "aud": caller, "sub": body.request_id,
        "data": data, "gaps": gaps, "jti": uuid.uuid4().hex,
        "iat": now(), "exp": now() + config.TOKEN_SECONDS,
    }, _private_key)
    return {"reply": reply}
