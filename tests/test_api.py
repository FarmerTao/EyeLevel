from fastapi.testclient import TestClient

from agentshelf import DISCLAIMER, api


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
    assert client.get("/api/health").json()["product"] == "AgentShelf"
    bots = client.get("/api/meta").json()["bots"]["bots"]
    assert any(bot["id"] == "oai-searchbot" and bot["verified"] for bot in bots)
