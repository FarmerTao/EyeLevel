from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from eyelevel import DISCLAIMER, api


@pytest.fixture(autouse=True)
def fresh_state(monkeypatch):
    # shop.example never resolves; skip the real DNS lookup so tests do not wait on a resolver.
    real_guard = api.guard_url
    monkeypatch.setattr(api, "guard_url", lambda url: None if "://shop.example/" in url else real_guard(url))
    api.limiter.reset()
    api.slots.reset()
    api.cache.clear()
    yield
    api.limiter.reset()
    api.slots.reset()
    api.cache.clear()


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
    monkeypatch.setenv("EYELEVEL_RATE_LIMIT", "1")
    client = TestClient(api.app)
    first = client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    second = client.post("/api/audit", json={"url": "https://shop.example/products/case", "fresh": True})
    assert first.status_code == 200
    assert second.status_code == 429


def test_repeat_requests_come_from_cache(monkeypatch):
    calls = []

    def fake(url, **kwargs):
        calls.append(url)
        return {"url": url, "diagnosis": {"verdict": "needs_work"}}

    monkeypatch.setattr(api, "audit_url", fake)
    monkeypatch.setenv("EYELEVEL_RATE_LIMIT", "1")
    client = TestClient(api.app)
    first = client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    again = client.post("/api/audit", json={"url": "shop.example/products/case"})
    assert first.json()["cache"] == {"hit": False, "age_seconds": 0}
    assert again.status_code == 200
    assert again.json()["cache"]["hit"] is True
    assert calls == ["https://shop.example/products/case"]
    other_lang = client.post("/api/audit", json={"url": "https://shop.example/products/case", "lang": "zh"})
    assert other_lang.status_code == 429  # a different report is a new audit, and the limit is 1


def test_inconclusive_reports_are_not_cached(monkeypatch):
    calls = []

    def fake(url, **kwargs):
        calls.append(url)
        return {"url": url, "diagnosis": {"verdict": "inconclusive"}}

    monkeypatch.setattr(api, "audit_url", fake)
    client = TestClient(api.app)
    client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    second = client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    assert second.json()["cache"]["hit"] is False
    assert len(calls) == 2


def test_cache_can_be_turned_off(monkeypatch):
    calls = []
    monkeypatch.setattr(api, "audit_url", lambda url, **kwargs: calls.append(url) or {"url": url})
    monkeypatch.setenv("EYELEVEL_CACHE_TTL", "0")
    client = TestClient(api.app)
    client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    assert len(calls) == 2


def test_busy_server_answers_503(monkeypatch):
    monkeypatch.setattr(api, "audit_url", lambda url, **kwargs: {"url": url})
    monkeypatch.setenv("EYELEVEL_MAX_CONCURRENT", "1")
    assert api.slots.acquire()
    client = TestClient(api.app)
    response = client.post("/api/audit", json={"url": "https://shop.example/products/case"})
    assert response.status_code == 503
    assert response.headers["retry-after"] == "30"
    assert "busy" in response.json()["detail"]
    api.slots.release()
    assert client.post("/api/audit", json={"url": "https://shop.example/products/case"}).status_code == 200


def test_client_ip_prefers_the_edge_header(monkeypatch):
    seen = []
    real_allow = api.limiter.allow
    monkeypatch.setattr(api.limiter, "allow", lambda ip: seen.append(ip) or real_allow(ip))
    monkeypatch.setattr(api, "audit_url", lambda url, **kwargs: {"url": url})
    client = TestClient(api.app)
    body = {"url": "https://shop.example/products/case", "fresh": True}
    client.post("/api/audit", json=body, headers={"CF-Connecting-IP": "203.0.113.7", "X-Forwarded-For": "1.2.3.4, 10.0.0.1"})
    client.post("/api/audit", json=body, headers={"X-Forwarded-For": "198.51.100.9, 10.0.0.1"})
    monkeypatch.setenv("EYELEVEL_CLIENT_IP_HEADER", "")
    client.post("/api/audit", json=body, headers={"CF-Connecting-IP": "203.0.113.7"})
    assert seen == ["203.0.113.7", "198.51.100.9", "testclient"]


def test_static_files_stay_inside_their_root(tmp_path):
    root = tmp_path / "docs"
    root.mkdir()
    (root / "index.html").write_text("ok")
    sibling = tmp_path / "docs-private"
    sibling.mkdir()
    (sibling / "secret.txt").write_text("no")
    assert api._file_under(root, "index.html") == (root / "index.html").resolve()
    assert api._file_under(root, "../docs-private/secret.txt") is None
    assert api._file_under(root, "../../etc/passwd") is None
    assert isinstance(api._file_under(root, "index.html"), Path)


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
