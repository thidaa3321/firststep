"""Stands in for the organisers' CamDX sandbox during tests, so they run without the
team token or the network. Serves data/sandbox_copy.json in the shape of openapi.json 0.4.0:
bearer token required, lists as {items, total, limit, offset}, 404 for unknown ids.
Only the routes FirstSteps uses are here (MoI, and MoP's area code list).
"""
import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

TOKEN = "test-token-not-a-real-one"
COPY = json.loads((Path(__file__).resolve().parent.parent / "data" / "sandbox_copy.json")
                  .read_text(encoding="utf-8"))

app = FastAPI()


@app.middleware("http")
async def bearer(request: Request, call_next):
    if request.headers.get("authorization") != f"Bearer {TOKEN}":
        return JSONResponse({"code": 401, "message": "Send a valid API token.",
                             "correlation_id": "00000000-0000-0000-0000-000000000000"},
                            status_code=401, headers={"WWW-Authenticate": "Bearer"})
    response = await call_next(request)
    response.headers["X-Correlation-Id"] = "11111111-1111-1111-1111-111111111111"
    return response


def _page(items: list, request: Request) -> dict:
    limit = int(request.query_params.get("limit", 20))
    return {"items": items[:limit], "total": len(items), "limit": limit, "offset": 0}


def _filtered(items: list, request: Request, names: tuple) -> list:
    for name in names:
        wanted = request.query_params.get(name)
        if wanted is not None:
            items = [i for i in items if i.get(name) in wanted.split(",")]
    return items


def _missing():
    return JSONResponse({"code": 404, "message": "No Person record was found for this ID.",
                         "correlation_id": "00000000-0000-0000-0000-000000000000"}, status_code=404)


@app.get("/moi/open-api/v1/people/{person_id}")
def person(person_id: str, request: Request):
    if request.query_params:
        return JSONResponse({"code": 400, "message": "No query parameters.",
                             "correlation_id": "0"}, status_code=400)
    found = next((p for p in COPY["people"] if p["id"] == person_id), None)
    return found if found else _missing()


@app.get("/moi/open-api/v1/people/{person_id}/birth-notices")
def notices(person_id: str, request: Request):
    items = [n for n in COPY["birth_notices"]
             if person_id in (n.get("child_id"), n.get("parent_id"), n.get("guardian_id"))]
    return _page(items, request)


@app.get("/moi/open-api/v1/people/{person_id}/identity-documents")
def documents(person_id: str, request: Request):
    return _page([d for d in COPY["identity_documents"] if d["person_id"] == person_id], request)


@app.get("/moi/open-api/v1/people/{person_id}/civil-records")
def person_civil_records(person_id: str, request: Request):
    items = [c for c in COPY["civil_records"]
             if person_id in (c.get("person_id"), c.get("related_person_id"))]
    return _page(items, request)


@app.get("/moi/open-api/v1/civil-records")
def civil_records(request: Request):
    items = _filtered(COPY["civil_records"], request, ("record_type", "birth_notice_id"))
    return _page(items, request)


@app.get("/moi/open-api/v1/people/{person_id}/residences")
def residences(person_id: str, request: Request):
    return _page([r for r in COPY["residences"] if r["person_id"] == person_id], request)


@app.get("/mop/open-api/v1/geo-areas")
def geo_areas(request: Request):
    return _page(_filtered(COPY["geo_areas"], request, ("code", "level")), request)
