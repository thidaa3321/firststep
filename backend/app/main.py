"""FirstSteps API and signer. Routes are described in docs/API.md."""

from fastapi import APIRouter

from firststeps_common.hardening import create_app

app = create_app("backend")

# The web app forwards /api/* to the browser. /institution/* stays internal.
api = APIRouter(prefix="/api")


@api.get("/health")
def api_health():
    return {"status": "ok", "service": "backend"}


app.include_router(api)
