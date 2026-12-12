"""Client for the organisers' CamDX hackathon sandbox (https://sbh-api.tsc.gov.kh).

Read-only MoI data (and MoP's area code list), synthetic, behind `Authorization: Bearer <team token>`. The token
comes from mvp/.env or the CAMDX_TOKEN variable and is never logged or sent to a browser.

Fails closed: if the sandbox cannot be reached or refuses us, the caller gets an error
and nothing is released. There are no saved or invented replies to fall back on.
"""
import re

import httpx

from . import camdx, config
from .common import ApiError

# Ids such as PERSON-0007 or BIRTH-NOTICE-0007 are masked in the exchange log.
_ID = re.compile(r"\b([A-Z]+(?:-[A-Z]+)*-)\d{4}\b")


def _mask_ids(text: str) -> str:
    return _ID.sub(lambda m: m.group(1) + "••••", text)


def _summary(body) -> dict | None:
    """What the log shows of a reply: its shape, never names, dates or numbers."""
    if not isinstance(body, dict):
        return None
    if "items" in body:
        return {"items": len(body["items"]), "total": body.get("total")}
    if "code" in body and "message" in body:
        return {"code": body["code"]}
    return {"record": "1 record", "fields": sorted(body)}


def get(path: str, *, caller: str, label: str, params: dict | None = None):
    """GET one sandbox route. Returns the JSON body, or None for 404 (no such record)."""
    if not config.SANDBOX_TOKEN:
        raise ApiError(503, "moi_not_configured")
    shown_path = _mask_ids(path)
    if params:
        shown_path += "?" + "&".join(f"{k}={_mask_ids(str(v))}" for k, v in params.items())
    registry = "mop-registry" if path.startswith("/mop/") else "moi-registry"
    entry = camdx.start(caller, registry, label, "GET", shown_path, {"auth": "Bearer •••"},
                        via="sandbox")
    response = None
    try:
        response = httpx.get(
            config.SANDBOX_URL + path, params=params, timeout=15,
            headers={"Authorization": f"Bearer {config.SANDBOX_TOKEN}",
                     "Accept": "application/json"},
        )
    except httpx.HTTPError:
        pass

    status = response.status_code if response is not None else 0
    body = None
    if response is not None:
        try:
            body = response.json()
        except ValueError:
            body = None
    received = _summary(body)
    if response is not None and response.headers.get("x-correlation-id"):
        received = {**(received or {}), "correlation_id": response.headers["x-correlation-id"]}
    camdx.finish(entry, status, received)

    if response is None or status >= 500:
        raise ApiError(502, "moi_unavailable")
    if status in (401, 403):
        raise ApiError(502, "moi_access_refused")
    if status == 404:
        return None
    if status != 200 or not isinstance(body, dict):
        raise ApiError(502, "moi_unavailable")
    return body


def get_list(path: str, *, caller: str, label: str, params: dict | None = None) -> list:
    """A list route. Our lookups are small; one page of 100 is enough."""
    body = get(path, caller=caller, label=label, params={**(params or {}), "limit": 100})
    if body is None:
        return []
    items = body.get("items")
    if not isinstance(items, list):
        raise ApiError(502, "moi_unavailable")
    return items
