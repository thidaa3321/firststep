"""Checks the REAL organisers' CamDX sandbox. Runs only when mvp/.env holds the team token.

Confirms what the server relies on: the MoI routes answer, ids look like PERSON-0007,
and the one unregistered family in the sandbox is still there.
"""
from pathlib import Path

import httpx
import pytest


def _token():
    path = Path(__file__).resolve().parent.parent / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("CAMDX_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


TOKEN = _token()
URL = "https://sbh-api.tsc.gov.kh/moi/open-api/v1"
pytestmark = pytest.mark.skipif(not TOKEN, reason="no CamDX token in mvp/.env")


def get(path, **params):
    response = httpx.get(URL + path, params=params or None, timeout=20,
                         headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200, (response.status_code, response.headers.get("x-correlation-id"))
    return response.json()


def test_kosal_and_his_unregistered_child_are_in_the_sandbox():
    kosal = get("/people/PERSON-0007")
    assert kosal["id"] == "PERSON-0007" and kosal["gender"] == "M"
    notices = get("/people/PERSON-0007/birth-notices", limit=100)["items"]
    bopha = next(n for n in notices if n["id"] == "BIRTH-NOTICE-0007")
    assert bopha["parent_id"] == "PERSON-0007" and bopha["child_id"] == "PERSON-0060"
    assert get("/civil-records", record_type="BIRTH", birth_notice_id="BIRTH-NOTICE-0007")["items"] == []


def test_socheatas_child_is_already_registered():
    records = get("/civil-records", record_type="BIRTH", birth_notice_id="BIRTH-NOTICE-0001")["items"]
    assert records and records[0]["status"] in ("REGISTERED", "CORRECTED")


def test_kosal_has_a_national_id_and_no_marriage_record():
    documents = get("/people/PERSON-0007/identity-documents", limit=100)["items"]
    assert any(d["document_type"] == "NATIONAL_ID" and d["status"] == "VALID" for d in documents)
    records = get("/people/PERSON-0007/civil-records", limit=100)["items"]
    assert not any(r["record_type"] == "MARRIAGE" for r in records)
