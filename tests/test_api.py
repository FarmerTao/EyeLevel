from fastapi.testclient import TestClient

from eyelevel import DISCLAIMER, api


def test_audit_route_uses_engine(monkeypatch):
    monkeypatch.setattr(
        api,
        "audit_url",
        lambda url, **kwargs: {"disclaimer": DISCLAIMER, "url": url, "probe_ua": kwargs["probe_ua"]},
    )
    client = TestClient(api.app)
    response = client.post("/api/audit", json={"url": "https://shop.example/products/case", "probe_ua": True, "max_pages": 2})
    assert response.status_code == 200
    body = response.json()
    assert body["disclaimer"] == DISCLAIMER
    assert body["probe_ua"] is True


def test_audit_route_rejects_non_http():
    client = TestClient(api.app)
    response = client.post("/api/audit", json={"url": "ftp://example.com/item"})
    assert response.status_code == 400


def test_health_and_catalog():
    client = TestClient(api.app)
    assert client.get("/api/health").json()["product"] == "EyeLevel"
    bots = client.get("/api/meta").json()["bots"]["bots"]
    assert any(bot["id"] == "oai-searchbot" and bot["verified"] for bot in bots)


def test_cors_allows_pages_and_localhost(monkeypatch):
    monkeypatch.setattr(api, "audit_url", lambda url, **kwargs: {"url": url})
    api.limiter.reset()
    client = TestClient(api.app)
    pages = client.options(
        "/api/audit",
        headers={"Origin": "https://farmertao.github.io", "Access-Control-Request-Method": "POST"},
    )
    assert pages.headers["access-control-allow-origin"] == "https://farmertao.github.io"
    local = client.options(
        "/api/audit",
        headers={"Origin": "http://127.0.0.1:8742", "Access-Control-Request-Method": "POST"},
    )
    assert local.headers["access-control-allow-origin"] == "http://127.0.0.1:8742"
    other = client.post(
        "/api/audit",
        json={"url": "https://shop.example/products/case"},
        headers={"Origin": "https://evil.example"},
    )
    assert other.headers.get("access-control-allow-origin") is None


def test_audit_rejects_loopback_and_metadata():
    api.limiter.reset()
    client = TestClient(api.app)
    loopback = client.post("/api/audit", json={"url": "http://127.0.0.1/"})
    assert loopback.status_code == 400
    metadata = client.post("/api/audit", json={"url": "http://169.254.169.254/latest/meta-data/"})
    assert metadata.status_code == 400
    name = client.post("/api/audit", json={"url": "http://metadata.google.internal/"})
    assert name.status_code == 400


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(api, "audit_url", lambda url, **kwargs: {"url": url})
    api.limiter.reset()
    monkeypatch.setenv("EYELEVEL_RATE_LIMIT", "1")
    client = TestClient(api.app)
    first = client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    second = client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    assert first.status_code == 200
    assert second.status_code == 429
    api.limiter.reset()
    monkeypatch.delenv("EYELEVEL_RATE_LIMIT", raising=False)


def test_max_pages_is_capped(monkeypatch):
    seen = {}

    def fake(url, **kwargs):
        seen.update(kwargs)
        return {"url": url}

    monkeypatch.setattr(api, "audit_url", fake)
    monkeypatch.setenv("EYELEVEL_MAX_PAGES", "2")
    api.limiter.reset()
    client = TestClient(api.app)
    response = client.post("/api/audit", json={"url": "https://shop.example/products/case", "max_pages": 10})
    assert response.status_code == 200
    assert seen["max_pages"] == 2
    assert seen["timeout_s"] == 90.0


def test_serve_command(monkeypatch):
    import os

    import uvicorn

    seen = {}

    def run(app_path, **kwargs):
        seen["app"] = app_path
        seen.update(kwargs)

    monkeypatch.setattr(uvicorn, "run", run)
    previous = os.environ.get("EYELEVEL_DOCS")
    from eyelevel.cli import main

    assert main(["serve", "--port", "8799"]) == 0
    assert seen["app"] == "eyelevel.api:app"
    assert seen["port"] == 8799
    assert seen["host"] == "127.0.0.1"
    assert os.environ["EYELEVEL_DOCS"].endswith("/docs")
    if previous is None:
        os.environ.pop("EYELEVEL_DOCS", None)
    else:
        os.environ["EYELEVEL_DOCS"] = previous
