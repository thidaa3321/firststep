"""Security baseline shared by every Python service."""

import logging
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

# 5 MB upload limit from docs/API.md, plus room for the multipart wrapper.
MAX_BODY_BYTES = 5 * 1024 * 1024 + 64 * 1024

SECURITY_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
    "cache-control": "no-store",
}
API_CSP = "default-src 'none'; frame-ancestors 'none'"
DOCS_PATHS = ("/docs", "/openapi.json")

log = logging.getLogger("firststeps")


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


class Hardening:
    """Adds security headers, caps body size, and hides unhandled errors."""

    def __init__(self, app, max_body: int = MAX_BODY_BYTES):
        self.app = app
        self.max_body = max_body

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = False

        async def send_with_headers(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = list(message.get("headers", []))
                present = {name.lower() for name, _ in headers}
                wanted = dict(SECURITY_HEADERS)
                if not scope["path"].startswith(DOCS_PATHS):
                    wanted["content-security-policy"] = API_CSP
                for name, value in wanted.items():
                    if name.encode() not in present:
                        headers.append((name.encode(), value.encode()))
                message = {**message, "headers": headers}
            await send(message)

        # Read the body up front so the limit also holds without Content-Length.
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > self.max_body:
                response = error(413, "too_large", "Request is too large.")
                await response(scope, receive, send_with_headers)
                return
            if not message.get("more_body", False):
                break

        replayed = False

        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        try:
            await self.app(scope, replay, send_with_headers)
        except Exception as exc:
            # Type only: exception messages can contain personal data.
            log.error("unhandled error: %s", type(exc).__name__)
            if not started:
                response = error(500, "internal_error", "Something went wrong.")
                await response(scope, receive, send_with_headers)


def create_app(title: str) -> FastAPI:
    docs = os.getenv("ENABLE_DOCS", "false").lower() == "true"
    app = FastAPI(
        title=title,
        docs_url="/docs" if docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs else None,
    )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, __: RequestValidationError):
        # FastAPI's default response repeats the submitted values.
        return error(422, "invalid_request", "The request is not valid.")

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException):
        code = "not_found" if exc.status_code == 404 else "request_refused"
        return error(exc.status_code, code, "The request could not be completed.")

    @app.get("/health")
    def health():
        return {"status": "ok", "service": title}

    app.add_middleware(Hardening)
    return app
