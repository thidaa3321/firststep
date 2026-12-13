"""End-to-end tests against a real running server, including the bad cases."""
import json
import os
import socket
import threading
import time

import httpx
import pytest


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT, SANDBOX_PORT = _free_port(), _free_port()
BASE = f"http://127.0.0.1:{PORT}"
SANDBOX = f"http://127.0.0.1:{SANDBOX_PORT}"
os.environ["FIRSTSTEPS_BASE_URL"] = BASE
# The tests use a local stand-in for the CamDX sandbox, never the real one.
os.environ["CAMDX_SANDBOX_URL"] = SANDBOX

import uvicorn  # noqa: E402

from tests import fake_sandbox  # noqa: E402

os.environ["CAMDX_TOKEN"] = fake_sandbox.TOKEN

from app import camdx, config, signing  # noqa: E402
from app.main import app  # noqa: E402

PDF = b"%PDF-1.4\n% sample marriage certificate\n"
APP = {"x-requested-with": "firststeps"}


def _start(application, port):
    instance = uvicorn.Server(uvicorn.Config(application, host="127.0.0.1", port=port,
                                             log_level="warning"))
    thread = threading.Thread(target=instance.run, daemon=True)
    thread.start()
    for _ in range(100):
        if instance.started:
            break
        time.sleep(0.05)
    return instance, thread


@pytest.fixture(scope="session", autouse=True)
def server():
    running = [_start(fake_sandbox.app, SANDBOX_PORT), _start(app, PORT)]
    yield
    for instance, thread in running:
        instance.should_exit = True
        thread.join(timeout=5)


@pytest.fixture(autouse=True)
def fresh():
    assert httpx.post(f"{BASE}/api/demo/reset", headers=APP).status_code == 204


class User:
    """A browser: keeps the cookie and CSRF token. (httpx will not send Secure cookies over http.)"""

    def __init__(self, login_path, body):
        response = httpx.post(BASE + login_path, json=body, headers=APP)
        assert response.status_code == 200, response.text
        name, value = response.headers["set-cookie"].split(";")[0].split("=", 1)
        self.set_cookie = response.headers["set-cookie"].lower()
        self.headers = {"cookie": f"{name}={value}", "x-csrf-token": response.json()["csrf_token"]}

    def get(self, path):
        return httpx.get(BASE + path, headers=self.headers, timeout=20)

    def post(self, path, **kwargs):
        return httpx.post(BASE + path, headers=self.headers, timeout=20, **kwargs)


def parent(ref):
    return User("/api/auth/demo-login", {"parent_ref": ref})


def officer(commune="tonle-bassac"):
    return User("/commune/demo-login", {"commune": commune})


# Demo accounts are sandbox people (organiser data):
# 1 Vichet: new baby (team notice 9001), every record in MOI.
# 2 Kosal: BIRTH-NOTICE-0007 is in the sandbox, no marriage record.
# 3 Raksmey: enters someone else's number. Her own child (0008) is registered in MOI.
# 4 Socheata (TEP): new baby (team notice 9002) without a name.
VICHET, KOSAL, RAKSMEY, SOCHEATA = "PERSON-0067", "PERSON-0007", "PERSON-0061", "PERSON-0064"
SREYPICH, BOPHA, RAKSMEYS_CHILD, UNNAMED = (
    "BIRTH-NOTICE-9001", "BIRTH-NOTICE-0007", "BIRTH-NOTICE-0008", "BIRTH-NOTICE-9002")
MADE_UP = "BIRTH-NOTICE-9999"
# 5 Visal (MEAS): twins on team notices 9003 and 9004. Their mother is a team person, so MOI
#   has no marriage record; the second twin has no name yet. This is the main demo run.
VISAL, TWINS = "PERSON-0062", ["BIRTH-NOTICE-9003", "BIRTH-NOTICE-9004"]


def new_request(user, tracking, commune="tonle-bassac"):
    response = user.post("/api/requests", json={
        "tracking_numbers": tracking, "commune_id": commune, "approved": True})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def checked(user, clerk, tracking):
    """A new request the commune has accepted (taken on)."""
    request_id = new_request(user, tracking)
    result = clerk.post(f"/commune/cases/{request_id}/accept")
    assert result.status_code == 200, result.text
    assert result.json()["status"] == "acknowledged"
    return request_id


def status_of(user, request_id):
    return user.get(f"/api/requests/{request_id}").json()


def sandbox_calls():
    return [e for e in camdx.log_entries() if e["via"] == "sandbox"]


# ------------------------------------------------------------- demo stories

def test_1_vichet_complete_records_certificate_straight_away():
    dad, clerk = parent(VICHET), officer()
    rid = checked(dad, clerk, [SREYPICH])
    case = clerk.post(f"/commune/cases/{rid}/fetch").json()
    assert case["status"] == "review" and case["gaps"] == []
    child = case["data"]["children"][0]
    assert (child["child_name"], child["source"]) == ("CHAN Sreypich", "team")
    # Both parents, both ID numbers and the marriage come from MOI.
    assert {p["name"] for p in case["data"]["parents"]} == {"CHAN Vichet", "LY Socheata"}
    assert all(p["source"] == "moi" and p["id_number"] and "id_number" not in p["added_by_team"]
               for p in case["data"]["parents"])
    assert case["data"]["marriage"]["certificate_no"] == "CERT-3002"
    issued = clerk.post(f"/commune/cases/{rid}/issue").json()
    assert issued["status"] == "ready" and issued["certificates"][0]["child_name"] == "CHAN Sreypich"
    assert clerk.post(f"/commune/cases/{rid}/collect").json()["status"] == "collected"
    assert [e["code"] for e in status_of(dad, rid)["events"]] == [
        "received", "acknowledged", "review", "ready", "collected"]


def test_5_twins_demo_story():
    """The demo run: a wrong number is refused, the parent fixes it with a new approval, then
    MOI's gaps (second twin's name, marriage record) are filled and two certificates issued."""
    dad, clerk = parent(VISAL), officer()
    wrong = checked(dad, clerk, [TWINS[0], MADE_UP])
    case = clerk.post(f"/commune/cases/{wrong}/fetch").json()
    assert case["status"] == "rejected" and case["data"] is None
    assert status_of(dad, wrong)["status"] == "rejected"

    rid = checked(dad, clerk, TWINS)  # "Fix number": a new request, a new approval
    case = clerk.post(f"/commune/cases/{rid}/fetch").json()
    assert case["status"] == "missing"
    assert [g["code"] for g in case["gaps"]] == [f"child_name:{TWINS[1]}", "marriage_certificate"]
    assert [c["child_name"] for c in case["data"]["children"]] == ["MEAS Chanthy", None]
    assert {p["name"] for p in case["data"]["parents"]} == {"MEAS Visal", "KEO Sophea"}
    assert "marriage" not in case["data"]
    assert status_of(dad, rid)["missing_items"] == [f"child_name:{TWINS[1]}", "marriage_certificate"]

    named = dad.post(f"/api/requests/{rid}/child-name",
                     json={"tracking": TWINS[1], "surname": "MEAS", "given_name": "Chantha"})
    assert named.status_code == 200 and named.json()["status"] == "missing"
    sent = dad.post(f"/api/requests/{rid}/uploads", data={"item": "marriage_certificate"},
                    files={"file": ("x.pdf", PDF)})
    assert sent.status_code == 200 and sent.json()["status"] == "review"
    assert clerk.post(f"/commune/cases/{rid}/review", json={"accept": True}).status_code == 200
    issued = clerk.post(f"/commune/cases/{rid}/issue").json()
    assert [c["child_name"] for c in issued["certificates"]] == ["MEAS Chanthy", "MEAS Chantha"]
    assert status_of(dad, rid)["status"] == "ready"
    assert status_of(dad, wrong)["status"] == "rejected"


def test_sign_in_lists_only_the_demo_parent():
    shown = [p["name"] for p in httpx.get(f"{BASE}/api/demo/personas").json() if not p.get("hidden")]
    assert shown == ["MEAS Visal"]


def test_4_unnamed_baby_parent_names_it_after_the_check():
    mum, clerk = parent(SOCHEATA), officer()
    rid = checked(mum, clerk, [UNNAMED])
    path, submission = f"/commune/cases/{rid}", f"/api/requests/{rid}/child-name"
    name = {"tracking": UNNAMED, "surname": "មាស", "given_name": "សុវណ្ណ"}
    assert mum.post(submission, json=name).status_code == 409  # not asked yet
    case = clerk.post(path + "/fetch").json()
    assert case["status"] == "missing" and case["data"]["children"][0]["child_name"] is None
    assert [g["code"] for g in case["gaps"]] == [f"child_name:{UNNAMED}"]
    assert case["data"]["marriage"]["certificate_no"] == "CERT-3001"
    sopheak = next(p for p in case["data"]["parents"] if p["role"] == "father")
    assert sopheak["id_number"] == "TEAM-DOC-0065" and "id_number" in sopheak["added_by_team"]
    assert status_of(mum, rid)["missing_items"] == [f"child_name:{UNNAMED}"]
    assert clerk.post(path + "/issue").status_code == 409
    # Only this parent, only this notice, only real names, only as a name (not a file).
    assert parent(KOSAL).post(submission, json=name).status_code == 404
    assert officer("bkk1").get(path).status_code == 404
    assert mum.post(submission, json={**name, "tracking": BOPHA}).status_code == 409
    assert mum.post(submission, json={**name, "surname": "123"}).status_code == 422
    assert mum.post(submission, json={**name, "given_name": " "}).status_code == 422
    assert mum.post(f"/api/requests/{rid}/uploads", data={"item": f"child_name:{UNNAMED}"},
                    files={"file": ("x.pdf", PDF)}).status_code == 409
    assert httpx.post(BASE + path + "/child-name", json=name).status_code == 403
    assert mum.post(submission, json=name).json()["status"] == "review"
    assert mum.post(submission, json=name).status_code == 409
    assert clerk.post(path + "/issue").status_code == 409  # not reviewed yet
    assert clerk.post(path + "/review", json={"accept": False}).json()["status"] == "missing"
    assert mum.post(submission, json=name).status_code == 200
    assert clerk.get(path).json()["names"][UNNAMED]["given_name"] == "សុវណ្ណ"
    assert clerk.post(path + "/review", json={"accept": True}).status_code == 200
    issued = clerk.post(path + "/issue").json()
    assert issued["certificates"][0]["child_name"] == "មាស សុវណ្ណ"
    assert issued["data"]["children"][0]["child_name"] is None  # the notice itself is unchanged
    # FirstSteps and the exchange log never hold the name.
    assert "សុវណ្ណ" not in json.dumps(status_of(mum, rid), ensure_ascii=False)
    log = json.dumps(httpx.get(f"{BASE}/api/camdx-log").json(), ensure_ascii=False)
    assert "សុវណ្ណ" not in log and UNNAMED not in log


@pytest.mark.parametrize("name_first", [True, False])
def test_missing_name_and_missing_document_together(monkeypatch, name_first):
    from mocks import moi
    monkeypatch.setattr(moi, "NEW_NOTICES", moi.NEW_NOTICES + [{
        "id": "BIRTH-NOTICE-9003", "child_id": "TEAM-PERSON-0003", "parent_id": KOSAL,
        "birth_date": "2026-12-06", "status": "REPORTED"}])
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA, "BIRTH-NOTICE-9003"])
    path = f"/commune/cases/{rid}"
    assert clerk.post(path + "/fetch").json()["status"] == "missing"

    def name():
        return dad.post(f"/api/requests/{rid}/child-name",
                        json={"tracking": "BIRTH-NOTICE-9003", "surname": "Ouk", "given_name": "Dara"})

    def document():
        return dad.post(f"/api/requests/{rid}/uploads", data={"item": "marriage_certificate"},
                        files={"file": ("x.pdf", PDF)})
    actions = [name, document] if name_first else [document, name]
    for i, action in enumerate(actions):
        response = action()
        assert response.status_code == 200, response.text
        assert response.json()["status"] == ("review" if i == 1 else "missing")
        assert clerk.get(path).json()["status"] == response.json()["status"]
        assert clerk.post(path + "/issue").status_code == 409
    assert clerk.post(path + "/review", json={"accept": True}).status_code == 200
    issued = clerk.post(path + "/issue").json()
    assert [c["child_name"] for c in issued["certificates"]] == ["OUK Bopha", "Ouk Dara"]


def test_kosal_gets_certificate_after_sending_marriage_certificate():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    case = clerk.post(f"/commune/cases/{rid}/fetch").json()
    assert case["status"] == "missing"
    assert [g["code"] for g in case["gaps"]] == ["marriage_certificate"]
    child = case["data"]["children"][0]
    # From the sandbox:
    assert (child["child_name"], child["sex"], child["date_of_birth"]) == ("OUK Bopha", "Female", "2026-11-20")
    # Added by the team, and marked so:
    assert child["time_of_birth"] == "07:40"
    assert set(child["added_by_team"]) == {"time_of_birth", "place_of_birth", "birth_weight_g"}
    mother, father = case["data"]["parents"]
    assert (father["role"], father["name"], father["id_number"], father["source"]) == (
        "father", "OUK Kosal", "DOC-0007", "moi")
    assert set(father["added_by_team"]) == {"nationality"}
    # Address: his MOI residence, named with the Ministry of Planning's area code list.
    assert father["address"] == "Tonle Basak, Chamkar Mon, Phnom Penh"
    assert father["address_area"] == "AREA-0003 (GEO-0.2)" and father["address_kh"]
    assert (mother["role"], mother["name"], mother["source"]) == ("mother", "CHEA Sophary", "team")
    assert "marriage" not in case["data"]
    assert status_of(dad, rid)["missing_items"] == ["marriage_certificate"]
    # Cannot issue before the document arrives and is reviewed.
    assert clerk.post(f"/commune/cases/{rid}/issue").status_code == 409
    sent = dad.post(f"/api/requests/{rid}/uploads", data={"item": "marriage_certificate"},
                    files={"file": ("cert.pdf", PDF, "application/pdf")})
    assert sent.status_code == 200, sent.text
    assert sent.json()["status"] == "review"
    assert clerk.post(f"/commune/cases/{rid}/issue").status_code == 409
    assert clerk.post(f"/commune/cases/{rid}/review", json={"accept": True}).status_code == 200
    document = clerk.get(f"/commune/cases/{rid}/uploads/0")
    assert document.content == PDF and "attachment" in document.headers["content-disposition"]
    issued = clerk.post(f"/commune/cases/{rid}/issue").json()
    assert issued["status"] == "ready" and len(issued["certificates"]) == 1
    assert len(status_of(dad, rid)["pickup_code"]) == 6
    assert clerk.post(f"/commune/cases/{rid}/collect").json()["status"] == "collected"
    assert [e["code"] for e in status_of(dad, rid)["events"]] == [
        "received", "acknowledged", "missing", "uploaded", "accepted", "ready", "collected"]


def test_moi_data_really_comes_through_the_sandbox():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    paths = [e["path"] for e in sandbox_calls()]
    assert paths == [
        "/moi/open-api/v1/people/PERSON-••••/birth-notices?limit=100",
        "/moi/open-api/v1/people/PERSON-••••",
        "/moi/open-api/v1/people/PERSON-••••",
        "/moi/open-api/v1/people/PERSON-••••/residences?limit=100",
        "/mop/open-api/v1/geo-areas?limit=100",
        "/moi/open-api/v1/people/PERSON-••••/identity-documents?limit=100",
        "/moi/open-api/v1/people/PERSON-••••/civil-records?limit=100",
    ]
    assert all(e["ok"] and e["sent"] == {"auth": "Bearer •••"} for e in sandbox_calls())


def test_officer_can_send_a_document_back():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    upload = {"data": {"item": "marriage_certificate"},
              "files": {"file": ("a.pdf", PDF, "application/pdf")}}
    assert dad.post(f"/api/requests/{rid}/uploads", **upload).status_code == 200
    assert clerk.post(f"/commune/cases/{rid}/review", json={"accept": False}).status_code == 200
    assert status_of(dad, rid)["status"] == "missing"
    assert dad.post(f"/api/requests/{rid}/uploads", **upload).status_code == 200
    assert clerk.post(f"/commune/cases/{rid}/review", json={"accept": True}).status_code == 200
    assert clerk.post(f"/commune/cases/{rid}/issue").status_code == 200


@pytest.mark.parametrize("who,number", [(RAKSMEY, BOPHA), (KOSAL, MADE_UP), (KOSAL, UNNAMED)])
def test_not_your_child_and_unknown_number_look_the_same(who, number):
    user, clerk = parent(who), officer()
    rid = checked(user, clerk, [number])
    case = clerk.post(f"/commune/cases/{rid}/fetch").json()
    assert case["status"] == "rejected" and case["data"] is None
    seen = status_of(user, rid)
    assert seen["status"] == "rejected" and seen["released"] is False
    refusal = [e for e in camdx.log_entries() if e["path"] == "/moi/release"][-1]
    assert refusal["status"] == 404 and refusal["received"] == {"code": "notice_not_verified"}


def test_one_foreign_child_blocks_the_whole_release():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA, MADE_UP])
    case = clerk.post(f"/commune/cases/{rid}/fetch").json()
    assert case["status"] == "rejected" and case["data"] is None


# ------------------------------------------------------------- the sandbox fails closed

def test_sandbox_down_releases_nothing(monkeypatch):
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    monkeypatch.setattr(config, "SANDBOX_URL", f"http://127.0.0.1:{_free_port()}")
    response = clerk.post(f"/commune/cases/{rid}/fetch")
    assert response.status_code == 502 and response.json() == {"code": "moi_unavailable"}
    assert clerk.get(f"/commune/cases/{rid}").json()["data"] is None
    assert status_of(dad, rid)["released"] is False
    # Once the sandbox is back, the officer can try again with a new token.
    monkeypatch.undo()
    assert clerk.post(f"/commune/cases/{rid}/fetch").json()["status"] == "missing"


def test_wrong_sandbox_token_releases_nothing(monkeypatch):
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    monkeypatch.setattr(config, "SANDBOX_TOKEN", "wrong")
    assert clerk.post(f"/commune/cases/{rid}/fetch").json() == {"code": "moi_access_refused"}
    monkeypatch.setattr(config, "SANDBOX_TOKEN", "")
    assert clerk.post(f"/commune/cases/{rid}/fetch").json() == {"code": "moi_not_configured"}


# ------------------------------------------------------------- token security

def get_token(rid, commune="tonle-bassac"):
    response = camdx.call(f"commune:{commune}", "firststeps", "POST",
                          f"/api/requests/{rid}/consent-token", label="test", json={})
    assert response.status_code == 200, response.text
    return response.json()["consent_token"]


def release(rid, token, commune="tonle-bassac"):
    return camdx.call(f"commune:{commune}", "moi", "POST", "/moi/release", label="test",
                      json={"request_id": rid, "consent_token": token})


def test_used_token_is_refused():
    """No longer a button in the web app, but MOI must still refuse a token used once."""
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    token = get_token(rid)
    assert release(rid, token).status_code == 200
    assert release(rid, token).json() == {"code": "token_already_used"}


def test_no_new_token_once_data_is_released():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    again = camdx.call("commune:tonle-bassac", "firststeps", "POST",
                       f"/api/requests/{rid}/consent-token", label="test", json={})
    assert again.status_code == 409


def test_token_cannot_be_changed():
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    head, body, signature = get_token(rid).split(".")
    import base64
    claims = json.loads(base64.urlsafe_b64decode(body + "=="))
    claims["trk"] = [RAKSMEYS_CHILD]  # the commune tries to add someone else's child
    forged = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    assert release(rid, f"{head}.{forged}.{signature}").json() == {"code": "token_invalid"}


def test_token_signed_by_the_wrong_key_or_unsigned_is_refused():
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    import jwt
    claims = jwt.decode(get_token(rid), options={"verify_signature": False})
    wrong_key = signing.sign(claims, signing.load_key("moi_private.pem"))
    assert release(rid, wrong_key).status_code == 401
    unsigned = jwt.encode(claims, None, algorithm="none")
    assert release(rid, unsigned).status_code == 401


def test_expired_token_is_refused():
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    import jwt
    claims = jwt.decode(get_token(rid), options={"verify_signature": False})
    claims.update(iat=claims["iat"] - 900, exp=claims["exp"] - 900)
    old = signing.sign(claims, signing.load_key("firststeps_private.pem"))
    assert release(rid, old).json() == {"code": "token_expired"}


def test_token_only_works_for_its_own_commune_and_request():
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    token = get_token(rid)
    assert release(rid, token, "bkk1").json() == {"code": "wrong_caller"}
    assert release("0" * 32, token).json() == {"code": "request_mismatch"}


def test_other_commune_cannot_get_a_token():
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    response = camdx.call("commune:bkk1", "firststeps", "POST",
                          f"/api/requests/{rid}/consent-token", label="test", json={})
    assert response.status_code == 404


def test_no_token_before_the_commune_accepts_or_after_withdrawal():
    dad, clerk = parent(KOSAL), officer()
    rid = new_request(dad, [BOPHA])
    path = f"/api/requests/{rid}/consent-token"
    early = camdx.call("commune:tonle-bassac", "firststeps", "POST", path, label="test", json={})
    assert early.status_code == 409
    assert dad.post(f"/api/requests/{rid}/withdraw").json()["status"] == "withdrawn"
    late = camdx.call("commune:tonle-bassac", "firststeps", "POST", path, label="test", json={})
    assert late.json() == {"code": "withdrawn"}
    assert clerk.get(f"/commune/cases/{rid}").json()["status"] == "withdrawn"


def test_cannot_withdraw_after_release():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    assert dad.post(f"/api/requests/{rid}/withdraw").status_code == 409


# ------------------------------------------------------------- access control

@pytest.mark.parametrize("path,body", [
    ("/moi/release", {"request_id": "a", "consent_token": "b"}),
    ("/commune/cases", {"request_id": "a", "reference": "x", "tracking_numbers": [], "commune": "bkk1"}),
    ("/api/requests/abc/consent-token", {}),
    ("/api/requests/abc/status", {"status": "ready"}),
    ("/commune/cases/abc/withdrawn", {}),
])
def test_browser_cannot_pretend_to_be_an_institution(path, body):
    response = httpx.post(BASE + path, json=body,
                          headers={"x-road-client": "commune:tonle-bassac", "x-camdx-proof": "no"})
    assert response.status_code == 403, response.text


def test_parent_sees_only_their_own_requests():
    rid = new_request(parent(KOSAL), [BOPHA])
    stranger = parent(RAKSMEY)
    assert stranger.get(f"/api/requests/{rid}").status_code == 404
    assert stranger.get("/api/requests").json() == []
    assert stranger.post(f"/api/requests/{rid}/withdraw").status_code == 404


def test_officer_sees_only_their_commune():
    rid = new_request(parent(KOSAL), [BOPHA])
    other = officer("bkk1")
    assert other.get("/commune/cases").json() == []
    assert other.get(f"/commune/cases/{rid}").status_code == 404


def test_no_session_no_data():
    assert httpx.get(f"{BASE}/api/requests").status_code == 401
    assert httpx.get(f"{BASE}/commune/cases").status_code == 401


def test_writes_need_the_csrf_token():
    dad = parent(KOSAL)
    del dad.headers["x-csrf-token"]
    response = dad.post("/api/requests", json={
        "tracking_numbers": [BOPHA], "commune_id": "tonle-bassac", "approved": True})
    assert response.status_code == 403


def test_session_cookie_is_locked_down():
    cookie = parent(KOSAL).set_cookie
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie


FAMILY_DATA = ("OUK Bopha", "DOC-0007", "CHEA Sophary", "TEAM-DOC-0001", "1986-01-01")


def test_parent_never_receives_family_data():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    shown = dad.get("/api/requests").text
    for secret in FAMILY_DATA:
        assert secret not in shown


def test_exchange_log_holds_no_family_data():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    text = json.dumps(httpx.get(f"{BASE}/api/camdx-log").json(), ensure_ascii=False)
    for secret in FAMILY_DATA + (BOPHA, KOSAL, "PERSON-0060", fake_sandbox.TOKEN):
        assert secret not in text
    assert "/moi/release" in text and "moi-registry" in text


# ------------------------------------------------------------- input checks

@pytest.mark.parametrize("body", [
    {"tracking_numbers": [], "commune_id": "bkk1", "approved": True},
    {"tracking_numbers": [BOPHA] * 2, "commune_id": "bkk1", "approved": True},
    {"tracking_numbers": [f"BIRTH-NOTICE-000{i}" for i in range(5)], "commune_id": "bkk1", "approved": True},
    {"tracking_numbers": ["<script>"], "commune_id": "bkk1", "approved": True},
    {"tracking_numbers": ["BIRTH-NOTICE-7"], "commune_id": "bkk1", "approved": True},
    {"tracking_numbers": ["PERSON-0007"], "commune_id": "bkk1", "approved": True},
    {"tracking_numbers": [BOPHA], "commune_id": "nowhere", "approved": True},
    {"tracking_numbers": [BOPHA], "commune_id": "bkk1", "approved": False},
    {"tracking_numbers": [BOPHA], "commune_id": "bkk1", "approved": True, "extra": 1},
])
def test_bad_requests_are_rejected(body):
    assert parent(KOSAL).post("/api/requests", json=body).status_code == 422


def test_same_child_cannot_be_requested_twice_at_one_commune():
    dad = parent(KOSAL)
    new_request(dad, [BOPHA])
    response = dad.post("/api/requests", json={
        "tracking_numbers": [BOPHA], "commune_id": "tonle-bassac", "approved": True})
    assert response.json() == {"code": "already_open"}


@pytest.mark.parametrize("content", [b"", b"MZ not a pdf", b"%PDF-" + b"0" * (5 * 1024 * 1024)])
def test_bad_uploads_are_rejected(content):
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    response = dad.post(f"/api/requests/{rid}/uploads", data={"item": "marriage_certificate"},
                        files={"file": ("x.pdf", content, "application/pdf")})
    assert response.status_code in (413, 422)
    assert status_of(dad, rid)["status"] == "missing"


def test_security_headers():
    response = httpx.get(f"{BASE}/health")
    assert "frame-ancestors 'self'" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"


def test_foreign_host_name_is_refused():
    assert httpx.get(f"{BASE}/health", headers={"host": "evil.example"}).status_code == 400


def test_demo_runs_three_times_in_a_row():
    for _ in range(3):
        assert httpx.post(f"{BASE}/api/demo/reset", headers=APP).status_code == 204
        test_kosal_gets_certificate_after_sending_marriage_certificate()


# ------------------------------------------------------------- interoperability: schemas and MOI names

def test_published_schemas_match_the_code():
    import make_schemas
    for name, text in make_schemas.rendered().items():
        published = (config.ROOT / "docs" / "schemas" / name).read_text(encoding="utf-8")
        assert published == text, f"{name} is out of date: run python make_schemas.py"


def test_firststeps_and_moi_use_the_same_field_names():
    from app import messages
    from mocks import moi
    assert set(messages.CONSENT_FIELDS) == moi.KNOWN_FIELDS


def test_consent_token_follows_its_schema_and_names_moi_fields():
    import jwt
    from app import messages
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    claims = jwt.decode(get_token(rid), options={"verify_signature": False})
    messages.ConsentToken.model_validate(claims)  # raises if it does not match
    assert "parent:CivilRecord[MARRIAGE].certificate_ref" in claims["fields"]
    assert "parent_identity" not in claims["fields"]


def test_moi_releases_only_the_approved_fields():
    from mocks import moi
    notice = {**moi.NEW_NOTICES[0], "team_record": True}  # Vichet's baby, 9001
    data, gaps = moi._release([notice], ["child:BirthNotice.id", "child:BirthNotice.birth_date",
                                         "parent:Person.dob"])
    assert data["children"] == [{"tracking": "BIRTH-NOTICE-9001", "date_of_birth": "2026-12-05",
                                 "source": "team", "added_by_team": ["date_of_birth"]}]
    assert all(set(p) == {"date_of_birth", "source", "added_by_team"} for p in data["parents"])
    assert "marriage" not in data and gaps == []  # marriage not asked for, so not a gap either


def test_moi_refuses_a_field_it_does_not_know():
    import jwt
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    claims = jwt.decode(get_token(rid), options={"verify_signature": False})
    claims["fields"] = claims["fields"] + ["parent:Person.blood_type"]
    signed = signing.sign(claims, signing.load_key("firststeps_private.pem"))
    assert release(rid, signed).json() == {"code": "token_invalid"}
    claims["fields"] = ["parent_identity"]  # the old in-house labels are not MOI names
    signed = signing.sign(claims, signing.load_key("firststeps_private.pem"))
    assert release(rid, signed).json() == {"code": "token_invalid"}


@pytest.mark.parametrize("body", [
    {"status": "teleported"},
    {"status": "missing", "missing_items": ["passport"]},
    {"status": "ready", "pickup_code": "<script>"},
    {"status": "acknowledged", "extra": 1},
])
def test_status_update_must_match_its_schema(body):
    rid = new_request(parent(KOSAL), [BOPHA])
    sent = camdx.call("commune:tonle-bassac", "firststeps", "POST", f"/api/requests/{rid}/status",
                      label="test", json=body)
    assert sent.status_code == 422


def test_log_shows_moi_registry_reads_inside_the_release():
    """Each call has a sent line (seq) and a reply line (end_seq). MOI reads its registry while
    the commune's release request waits, so those reads sit between its two lines."""
    rid = checked(parent(KOSAL), officer(), [BOPHA])
    officer().post(f"/commune/cases/{rid}/fetch")
    log = httpx.get(f"{BASE}/api/camdx-log").json()
    release_call = next(e for e in log if e["label"] == "Ask MOI: check tracking number, then release data")
    inside = [e for e in log if e["via"] == "sandbox" and e["from"] == "moi"]
    assert inside and all(release_call["seq"] < e["seq"] < e["end_seq"] < release_call["end_seq"]
                          for e in inside)
    assert all(e["end_seq"] and e["sent_at"] and e["status"] for e in log)  # all finished
    assert not any(k.startswith("_") for e in log for k in e)  # timing internals stay inside


def _moi_steps(log):
    """Labels of what MOI did inside the latest release call, in order."""
    call = [e for e in log if e["path"] == "/moi/release"][-1]
    return [e["label"] for e in sorted(log, key=lambda e: e["seq"])
            if e["from"] == "moi" and call["seq"] < e["seq"] < call["end_seq"]]


@pytest.mark.parametrize("who,numbers,team_checked", [
    (KOSAL, [MADE_UP], True), (RAKSMEY, [BOPHA], True), (VISAL, [TWINS[0], MADE_UP], True)])
def test_wrong_number_stops_moi_after_the_check(who, numbers, team_checked):
    user, clerk = parent(who), officer()
    rid = checked(user, clerk, numbers)
    clerk.post(f"/commune/cases/{rid}/fetch")
    steps = _moi_steps(httpx.get(f"{BASE}/api/camdx-log").json())
    expected = ["MOI: check tracking number belongs to this parent"]
    if team_checked:
        expected.append("MOI: check team birth notices (mock data)")
    expected.append("MOI: tracking number rejected. Nothing fetched, nothing sent")
    assert steps == expected  # no registry or team data read after the rejection


def test_moi_refuses_a_child_already_requested_after_issue():
    """Same parent, right number, certificate already issued: the request still goes through
    CamDX to the commune and MOI, and MOI refuses it after the parent check."""
    dad, clerk = parent(VICHET), officer()
    first = checked(dad, clerk, [SREYPICH])
    clerk.post(f"/commune/cases/{first}/fetch")
    assert clerk.post(f"/commune/cases/{first}/issue").json()["status"] == "ready"
    again = checked(dad, clerk, [SREYPICH])
    case = clerk.post(f"/commune/cases/{again}/fetch").json()
    assert case["status"] == "duplicate" and case["data"] is None
    seen = status_of(dad, again)
    assert seen["status"] == "duplicate" and seen["released"] is False
    log = httpx.get(f"{BASE}/api/camdx-log").json()
    assert _moi_steps(log)[-2:] == [
        "MOI: tracking number verified",
        "MOI: already requested for this child. Nothing fetched, nothing sent"]
    release = [e for e in log if e["path"] == "/moi/release"][-1]
    assert release["status"] == 409 and release["received"] == {"code": "already_requested"}
    assert [e["label"] for e in log if e["seq"] > release["end_seq"]] == ["Status update: duplicate"]


def test_moi_refuses_a_second_request_at_another_commune_while_the_first_is_open():
    dad, clerk = parent(KOSAL), officer()
    first = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{first}/fetch")
    again = new_request(dad, [BOPHA], commune="bkk1")
    other_clerk = officer("bkk1")
    other_clerk.post(f"/commune/cases/{again}/accept")
    assert other_clerk.post(f"/commune/cases/{again}/fetch").json()["status"] == "duplicate"


def test_stranger_with_a_released_number_still_gets_not_verified():
    """'Already requested' is only for the verified parent; anyone else learns nothing."""
    dad, clerk = parent(KOSAL), officer()
    clerk.post(f"/commune/cases/{checked(dad, clerk, [BOPHA])}/fetch")
    stranger = parent(RAKSMEY)
    rid = checked(stranger, clerk, [BOPHA])
    case = clerk.post(f"/commune/cases/{rid}/fetch").json()
    assert case["status"] == "rejected"
    release = [e for e in httpx.get(f"{BASE}/api/camdx-log").json() if e["path"] == "/moi/release"][-1]
    assert release["received"] == {"code": "notice_not_verified"}


def test_a_rejected_wrong_number_is_not_remembered():
    dad, clerk = parent(KOSAL), officer()
    clerk.post(f"/commune/cases/{checked(dad, clerk, [BOPHA, MADE_UP])}/fetch")
    case = clerk.post(f"/commune/cases/{checked(dad, clerk, [BOPHA])}/fetch").json()
    assert case["status"] == "missing" and case["data"]  # released; Kosal has no marriage record


def test_right_number_moi_verifies_before_reading_data():
    dad, clerk = parent(KOSAL), officer()
    rid = checked(dad, clerk, [BOPHA])
    clerk.post(f"/commune/cases/{rid}/fetch")
    steps = _moi_steps(httpx.get(f"{BASE}/api/camdx-log").json())
    assert steps[:2] == ["MOI: check tracking number belongs to this parent",
                         "MOI: tracking number verified"]  # sandbox number: team file not read
    assert len(steps) > 2 and "MOI: check team birth notices (mock data)" not in steps


def test_team_mock_data_use_is_logged_without_values():
    """Our mock file is read locally; one log line under the release says what came from it."""
    dad, clerk = parent(VISAL), officer()
    rid = checked(dad, clerk, TWINS)
    clerk.post(f"/commune/cases/{rid}/fetch")
    log = httpx.get(f"{BASE}/api/camdx-log").json()
    release_call = next(e for e in log if e["label"] == "Ask MOI: check tracking number, then release data")
    check, team = [e for e in log if e["via"] == "local"]
    assert check["label"] == "MOI: check team birth notices (mock data)"
    assert check["received"] == {"numbers_checked": 2, "found": 2}
    assert (team["from"], team["to"]) == ("moi", "team-mock")
    assert release_call["seq"] < team["seq"] < team["end_seq"] < release_call["end_seq"]
    assert team["received"]["birth_notices"] == 2 and team["received"]["parents_not_in_sandbox"] == 1
    assert "nationality" in team["received"]["parent_fields"]
    assert team["label"] == ("Babies' records, birth time, place, weight, "
                             "mother's record, nationality (mock data)")
    text = json.dumps(team, ensure_ascii=False)
    assert "KEO" not in text and "Cambodian" not in text and "08:10" not in text
