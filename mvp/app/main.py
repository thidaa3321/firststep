"""One server: the web pages, the FirstSteps API, the commune mock and the MoI release point."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from keys.make_keys import make_keys

make_keys()  # first run only

from mocks import commune, moi  # noqa: E402  (they read the keys on import)

from . import camdx, config, firststeps  # noqa: E402
from .common import ApiError, require_app_header, require_demo_mode  # noqa: E402

log = logging.getLogger("firststeps")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'self'"),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "no-referrer",
}
MAX_BODY = config.MAX_UPLOAD_BYTES + 64 * 1024


@app.middleware("http")
async def guard(request: Request, call_next):
    length = request.headers.get("content-length")
    if request.method in ("POST", "PUT", "PATCH"):
        if length is not None and (not length.isdigit() or int(length) > MAX_BODY):
            return JSONResponse({"code": "bad_file"}, status_code=413, headers=HEADERS)
        if length is None and "chunked" in request.headers.get("transfer-encoding", ""):
            return JSONResponse({"code": "invalid_request"}, status_code=411, headers=HEADERS)
    response = await call_next(request)
    response.headers.update(HEADERS)
    private = request.url.path.startswith(("/api/", "/commune/", "/moi/"))
    response.headers["Cache-Control"] = "no-store" if private else "no-cache"
    return response


@app.exception_handler(ApiError)
def api_error(request: Request, error: ApiError):
    return JSONResponse({"code": error.code}, status_code=error.status)


@app.exception_handler(RequestValidationError)
def invalid_input(request: Request, error: RequestValidationError):
    # Never echo the rejected input back.
    return JSONResponse({"code": "invalid_request"}, status_code=422)


@app.exception_handler(HTTPException)
def http_error(request: Request, error: HTTPException):
    return JSONResponse({"code": "not_found" if error.status_code == 404 else "invalid_request"},
                        status_code=error.status_code)


@app.exception_handler(Exception)
def unexpected(request: Request, error: Exception):
    log.error("unhandled %s on %s", type(error).__name__, request.method)
    return JSONResponse({"code": "service_error"}, status_code=500, headers=HEADERS)


app.include_router(firststeps.router)
app.include_router(commune.router)
app.include_router(moi.router)


@app.post("/api/demo/reset", status_code=204)
def reset_demo(request: Request):
    """Start the demo again from nothing."""
    require_demo_mode()
    require_app_header(request)
    firststeps.reset()
    commune.reset()
    moi.reset()
    camdx.clear_log()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/portal")
def portal_page():
    return RedirectResponse("/portal.html")


# The web pages. Mounted last so it never hides an API route.
app.mount("/", StaticFiles(directory=config.STATIC_DIR, html=True), name="web")
