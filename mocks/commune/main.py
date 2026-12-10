"""Simulated commune office. Routes are described in docs/API.md."""

from fastapi import APIRouter

from firststeps_common.hardening import create_app

app = create_app("commune")

# The web app forwards /commune-api/* here as /api/*.
api = APIRouter(prefix="/api")


@api.get("/health")
def api_health():
    return {"status": "ok", "service": "commune"}


app.include_router(api)
