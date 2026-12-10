import importlib

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from firststeps_common.hardening import MAX_BODY_BYTES, create_app

SERVICES = ["backend.app.main", "mocks.commune.main", "mocks.gdi.main"]


def client_for(app):
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("module", SERVICES)
def test_health_has_security_headers(module):
    response = client_for(importlib.import_module(module).app).get("/health")

    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
    assert "default-src 'none'" in response.headers["content-security-policy"]


@pytest.mark.parametrize("module", SERVICES)
def test_api_docs_are_off_by_default(module):
    client = client_for(importlib.import_module(module).app)

    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def make_app():
    app = create_app("test")

    class Body(BaseModel):
        number: int

    @app.post("/echo")
    def echo(body: Body):
        return {"number": body.number}

    @app.get("/boom")
    def boom():
        raise RuntimeError("secret-internal-detail")

    return app


def test_valid_body_still_reaches_the_route():
    response = client_for(make_app()).post("/echo", json={"number": 7})

    assert response.status_code == 200
    assert response.json() == {"number": 7}


def test_rejected_input_is_not_echoed_back():
    response = client_for(make_app()).post("/echo", json={"number": "PRIVATE-123"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert "PRIVATE-123" not in response.text


def test_unhandled_error_leaks_nothing(caplog):
    response = client_for(make_app()).get("/boom")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret-internal-detail" not in response.text
    assert "secret-internal-detail" not in caplog.text
    assert response.headers["x-content-type-options"] == "nosniff"


def test_oversized_body_is_refused():
    response = client_for(make_app()).post("/echo", content=b"x" * (MAX_BODY_BYTES + 1))

    assert response.status_code == 413


def test_oversized_body_without_content_length_is_refused():
    def chunks():
        for _ in range(7):
            yield b"x" * (1024 * 1024)

    response = client_for(make_app()).post("/echo", content=chunks())

    assert response.status_code == 413
