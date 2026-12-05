"""Tests for upgraded log exposure analytics and live crawler/exposure monitoring."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from eyelevel import api
from eyelevel.logs import analyze_log, ip_cache, is_product_url, match_ai_referral, match_signed_agent
from eyelevel.monitor import MonitorStore


def _han(value: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in value)


def _strings(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)
    elif isinstance(value, str):
        yield value


@pytest.fixture
def monitor_client(tmp_path, monkeypatch):
    db_file = tmp_path / "monitor.db"
    monkeypatch.setenv("EYELEVEL_DB_PATH", str(db_file))
    api.reset_monitor_store()
    api.site_limiter.reset()
    ip_cache.clear()
    client = TestClient(api.app)
    yield client
    api.reset_monitor_store()
    api.site_limiter.reset()
    ip_cache.clear()


def test_classifiers_referral_signed_agent_and_product_url():
    assert match_ai_referral("https://chatgpt.com/c/123")["id"] == "openai"
    assert match_ai_referral("https://www.perplexity.ai/search")["id"] == "perplexity"
    assert match_ai_referral("https://gemini.google.com/")["id"] == "google_ai"
    assert match_ai_referral("https://claude.ai/chat")["id"] == "anthropic"
    assert match_ai_referral("https://copilot.microsoft.com/")["id"] == "microsoft"
    assert match_ai_referral("https://grok.com/")["id"] == "xai"
    assert match_ai_referral("-", "https://shop.example/products/a?utm_source=chatgpt.com")["id"] == "openai"
    assert match_ai_referral("https://google.com/", "https://shop.example/products/a") is None

    assert match_signed_agent('"https://chatgpt.com"')["id"] == "chatgpt-agent"
    assert match_signed_agent('sig1="https://perplexity.ai"')["id"] == "perplexity-agent"
    assert match_signed_agent("") is None

    assert is_product_url("/products/magsafe-case") is True
    assert is_product_url("https://shop.example/item/12345?color=black") is True
    assert is_product_url("/products/magsafe-case.png") is False
    assert is_product_url("/collections/all") is False


def test_analyze_log_exposure_referrals_signed_agent_and_en_clean():
    lines = [
        '192.0.2.10 - - [04/Dec/2026:08:00:00 +0000] "GET /products/case-pro HTTP/1.1" 200 1200 "-" "Mozilla/5.0 AppleWebKit/537.36; compatible; OAI-SearchBot/1.0"',
        '198.51.100.8 - - [04/Dec/2026:08:05:00 +0000] "GET /products/case-pro HTTP/1.1" 403 100 "-" "Mozilla/5.0 AppleWebKit/537.36; compatible; OAI-SearchBot/1.0"',
        '203.0.113.5 - - [04/Dec/2026:08:10:00 +0000] "GET /products/charger HTTP/1.1" 429 50 "-" "Mozilla/5.0 (compatible; PerplexityBot/1.0)"',
        '192.0.2.99 - - [04/Dec/2026:08:15:00 +0000] "GET /products/ads-landing HTTP/1.1" 200 900 "-" "Mozilla/5.0 (compatible; OAI-AdsBot/1.0)"',
        '{"ClientIP":"198.51.100.40","ClientRequestURI":"/products/case-pro?utm_source=chatgpt.com","EdgeResponseStatus":200,"ClientRequestReferer":"https://chatgpt.com/","ClientRequestUserAgent":"Mozilla/5.0 Chrome/135.0","EdgeStartTimestamp":"2026-12-04T09:00:00Z"}',
        '{"ClientIP":"198.51.100.41","ClientRequestURI":"/products/charger","EdgeResponseStatus":200,"ClientRequestReferer":"https://www.perplexity.ai/","ClientRequestUserAgent":"Mozilla/5.0 Safari/605.1","EdgeStartTimestamp":"2026-12-04T09:05:00Z"}',
        '{"ClientIP":"192.0.2.50","ClientRequestURI":"/products/wallet","EdgeResponseStatus":200,"ClientRequestUserAgent":"Mozilla/5.0 Chrome/135.0","signature_agent":"\\"https://chatgpt.com\\"","EdgeStartTimestamp":"2026-12-04T09:10:00Z"}',
        '198.51.100.12 - - [04/Dec/2026:09:20:00 +0000] "GET /about HTTP/1.1" 200 400 "https://google.com/" "Mozilla/5.0 Chrome/135.0"',
    ]

    def fetch_text(url: str) -> str:
        if "searchbot" in url or "adsbot" in url:
            return json.dumps({"prefixes": [{"ipv4Prefix": "192.0.2.0/24"}]})
        if "perplexitybot" in url:
            return json.dumps({"prefixes": [{"ipv4Prefix": "203.0.113.0/24"}]})
        raise RuntimeError(url)

    zh = analyze_log("\n".join(lines), fetch_text=fetch_text, lang="zh")
    en = analyze_log("\n".join(lines), fetch_text=fetch_text, lang="en")

    assert zh["summary"] == en["summary"]
    assert zh["summary"]["ai_hits"] == 5
    assert zh["summary"]["verified"] == 3  # OAI-SearchBot (200), PerplexityBot (429), OAI-AdsBot (200)
    assert zh["summary"]["spoofed"] == 1  # OAI-SearchBot (403 from 198.51.100.8)
    assert zh["summary"]["signed_agents"] == 1
    assert zh["summary"]["blocked_hits"] == 2
    assert zh["summary"]["ai_referrals"] == 2
    assert zh["summary"]["unique_urls"] == 4
    assert zh["summary"]["product_urls"] == 4

    exp = en["exposure"]
    assert exp["unique_urls_crawled"] == 4
    assert exp["product_urls_crawled"] == 4
    assert len(exp["blocked_alerts"]) == 2
    assert len(exp["by_referral"]) == 2
    assert exp["timeline"][0]["day"] == "2026-12-04"
    assert exp["timeline"][0]["ai_referrals"] == 2

    # Ensure zero leaked Chinese characters anywhere in English report & markdown
    leftovers = sorted({s for s in _strings(en) if _han(s)})
    assert leftovers == []


def test_monitor_site_lifecycle_auth_ingest_beacon_and_import(monitor_client, monkeypatch):
    # Deterministic official IP lists during ingest tests
    def fake_ip_get(url: str, *, fetch_text=None):
        if "searchbot" in url:
            import ipaddress
            return [ipaddress.ip_network("192.0.2.0/24")], True, None
        return [], False, "no list"

    monkeypatch.setattr(ip_cache, "get", fake_ip_get)

    # 1. Create site (bad domain rejected)
    assert monitor_client.post("/api/monitor/sites", json={"domain": "not a domain"}).status_code == 400
    created = monitor_client.post(
        "/api/monitor/sites",
        json={"domain": "https://demo-shop.example/products/x", "name": "Demo Shop"},
    )
    assert created.status_code == 200
    site = created.json()
    assert site["domain"] == "demo-shop.example"
    assert site["site_id"].startswith("site_")
    assert site["ingest_key"].startswith("elk_")
    assert site["view_token"].startswith("elv_")
    assert "cloudflare_worker" in site["snippets"]
    assert "shopify_pixel" in site["snippets"]
    assert site["ingest_key"] in site["snippets"]["cloudflare_worker"]

    sid = site["site_id"]
    ikey = site["ingest_key"]
    vtok = site["view_token"]

    # 2. Auth enforcement
    assert monitor_client.get(f"/api/monitor/sites/{sid}/summary").status_code == 401
    assert monitor_client.get(f"/api/monitor/sites/{sid}/summary", headers={"X-EyeLevel-View-Token": "wrong"}).status_code == 401
    # Read-only view token cannot ingest, seed, or clear
    assert monitor_client.post("/api/monitor/ingest", headers={"X-EyeLevel-Key": vtok}, json={"url": "/products/a"}).status_code == 401
    assert monitor_client.post(f"/api/monitor/sites/{sid}/sample", headers={"X-EyeLevel-Key": vtok}).status_code == 401
    assert monitor_client.delete(f"/api/monitor/sites/{sid}/events", headers={"X-EyeLevel-Key": vtok}).status_code == 401

    # 3. Permissive CORS preflight on /api/monitor/beacon and /api/monitor/ingest for Shopify storefronts
    pre = monitor_client.options(
        "/api/monitor/beacon",
        headers={"Origin": "https://merchant-store.myshopify.com", "Access-Control-Request-Method": "POST"},
    )
    assert pre.status_code == 204
    assert pre.headers["access-control-allow-origin"] == "*"

    # 4. Ingest batch (verified crawler, spoofed blocked crawler, signed agent, ordinary traffic ignored)
    ing = monitor_client.post(
        "/api/monitor/ingest",
        headers={"X-EyeLevel-Key": ikey, "Origin": "https://merchant-store.myshopify.com"},
        json={
            "events": [
                {
                    "ip": "192.0.2.15",
                    "url": "https://demo-shop.example/products/case",
                    "status": 200,
                    "ua": "Mozilla/5.0 AppleWebKit/537.36; compatible; OAI-SearchBot/1.0",
                },
                {
                    "ip": "198.51.100.77",
                    "url": "https://demo-shop.example/products/case",
                    "status": 403,
                    "ua": "Mozilla/5.0 AppleWebKit/537.36; compatible; OAI-SearchBot/1.0",
                },
                {
                    "ip": "192.0.2.50",
                    "url": "https://demo-shop.example/products/wallet",
                    "status": 200,
                    "ua": "Mozilla/5.0 Chrome/135.0",
                    "signature_agent": '"https://chatgpt.com"',
                },
                {
                    "ip": "198.51.100.9",
                    "url": "https://demo-shop.example/about",
                    "status": 200,
                    "ua": "Mozilla/5.0 Chrome/135.0",
                },
            ]
        },
    )
    assert ing.status_code == 200
    assert ing.headers["access-control-allow-origin"] == "*"
    body = ing.json()
    assert body["accepted"] == 3
    assert body["ignored"] == 1
    assert body["crawler_events"] == 2
    assert body["signed_agent_events"] == 1

    # 5. Shopify Web Pixel style text/plain beacon
    beacon = monitor_client.post(
        "/api/monitor/beacon",
        headers={"Content-Type": "text/plain;charset=UTF-8", "Origin": "https://merchant-store.myshopify.com"},
        content=json.dumps({
            "key": ikey,
            "url": "https://demo-shop.example/products/case?utm_source=chatgpt.com",
            "referer": "https://chatgpt.com/",
            "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
        }),
    )
    assert beacon.status_code == 200
    assert beacon.headers["access-control-allow-origin"] == "*"
    assert beacon.json()["referral_events"] == 1

    # 6. Import access log text into monitor
    log_text = '203.0.113.10 - - [04/Dec/2026:12:00:00 +0000] "GET /products/charger HTTP/1.1" 200 100 "-" "Mozilla/5.0 (compatible; Claude-SearchBot/1.0)"'
    imp = monitor_client.post(
        f"/api/monitor/sites/{sid}/import-log",
        headers={"X-EyeLevel-Key": ikey},
        json={"text": log_text},
    )
    assert imp.status_code == 200
    assert imp.json()["accepted"] == 1

    # 7. Read-only view_token summary (no write flag, no snippets leaked)
    ro = monitor_client.get(f"/api/monitor/sites/{sid}/summary?days=14", headers={"X-EyeLevel-View-Token": vtok})
    assert ro.status_code == 200
    ro_data = ro.json()
    assert ro_data["can_write"] is False
    assert "snippets" not in ro_data
    assert ro_data["totals"]["crawler_hits"] == 4
    assert ro_data["totals"]["verified_hits"] == 1
    assert ro_data["totals"]["spoofed_hits"] == 1
    assert ro_data["totals"]["signed_agent_hits"] == 1
    assert ro_data["totals"]["blocked_hits"] == 1
    assert ro_data["totals"]["ai_referrals"] == 1
    assert ro_data["totals"]["product_urls"] == 3
    assert len(ro_data["timeline"]) == 14
    assert len(ro_data["blocked_alerts"]) == 1
    assert ro_data["by_referral"][0]["source"] == "openai"

    # 8. Clear events works with ingest_key
    cleared = monitor_client.delete(f"/api/monitor/sites/{sid}/events", headers={"X-EyeLevel-Key": ikey})
    assert cleared.status_code == 200
    assert cleared.json()["deleted"] == 5


def test_seed_sample_and_logs_text_endpoint(monitor_client):
    created = monitor_client.post(
        "/api/monitor/sites",
        json={"domain": "sample-store.example", "name": "Sample", "seed_sample": True},
    )
    assert created.status_code == 200
    site = created.json()
    assert site["seeded"]["accepted"] > 40

    summary = monitor_client.get(
        f"/api/monitor/sites/{site['site_id']}/summary?days=14",
        headers={"X-EyeLevel-Key": site["ingest_key"]},
    ).json()
    assert summary["can_write"] is True
    assert "snippets" in summary
    assert summary["totals"]["verified_hits"] > 40
    by_bot = {row["id"]: row for row in summary["by_bot"]}
    assert by_bot["storebot-google"]["verified"] == by_bot["storebot-google"]["hits"]
    assert by_bot["googlebot"]["verified"] == by_bot["googlebot"]["hits"]
    assert summary["totals"]["blocked_hits"] >= 3
    assert summary["totals"]["ai_referrals"] >= 10
    assert summary["totals"]["signed_agent_hits"] >= 2
    assert len(summary["by_bot"]) >= 5
    assert len(summary["top_pages"]) >= 4

    # /api/logs/text
    assert monitor_client.post("/api/logs/text", json={"text": "   ", "lang": "en"}).status_code == 400
    log_resp = monitor_client.post(
        "/api/logs/text",
        json={
            "text": '203.0.113.9 - - [04/Dec/2026:10:00:00 +0000] "GET /products/item-1 HTTP/1.1" 200 10 "-" "Mozilla/5.0 (compatible; Claude-SearchBot/1.0)"',
            "lang": "en",
        },
    )
    assert log_resp.status_code == 200
    data = log_resp.json()
    assert data["summary"]["ai_hits"] == 1
    assert data["exposure"]["product_urls_crawled"] == 1
    assert not any(_han(s) for s in _strings(data))


def test_store_prunes_when_over_event_cap(tmp_path, monkeypatch):
    monkeypatch.setenv("EYELEVEL_MAX_EVENTS_PER_SITE", "500")
    store = MonitorStore(tmp_path / "cap.db")
    site = store.create_site("cap.example")
    batch = [
        {
            "url": f"https://cap.example/products/item-{i}",
            "status": 200,
            "ua": "Mozilla/5.0 (compatible; Claude-SearchBot/1.0)",
        }
        for i in range(520)
    ]
    res = store.ingest_events(site["site_id"], batch, verify_ip=False)
    assert res["accepted"] == 520
    summary = store.summary(site, days=7)
    assert summary["all_time_events"] == 500


def test_prefixes_support_aws_ip_prefix_and_reject_html():
    from eyelevel.logs.analyze import _load_networks

    nets, ok, err = _load_networks(
        "https://example.test/amazon.json",
        lambda _u: '{"prefixes":[{"ip_prefix":"3.82.67.224/32"},{"ipv6_prefix":"2600:1f18::/32"}]}',
    )
    assert ok is True
    assert err is None
    assert len(nets) == 2

    nets2, ok2, err2 = _load_networks(
        "https://example.test/html-page",
        lambda _u: "<!doctype html><html><body>Docs</body></html>",
    )
    assert ok2 is False
    assert nets2 == []
    assert "HTML" in (err2 or "")


def test_markdown_category_table_stays_contiguous():
    from eyelevel.audit.report import render_markdown

    md = render_markdown(
        {
            "input_url": "https://shop.example/p",
            "audited_at": "2026-12-05T00:00:00Z",
            "platform": {"name": "shopify"},
            "page_count": 1,
            "product_page_count": 1,
            "probe_ua": False,
            "scores": {
                "overall": 90,
                "formula": "test",
                "categories": [
                    {"label": "可访问性", "score": 100, "weight": 0.2, "heuristic": False, "rubric": "r1", "checks": []},
                    {"label": "原始 HTML", "score": 90, "weight": 0.15, "heuristic": False, "rubric": "r2", "checks": []},
                ],
            },
            "issues": [],
            "vendors": [],
        }
    )
    lines = md.splitlines()
    idx = lines.index("| 分类 | 分数 | 权重 | 说明 |")
    assert lines[idx + 1] == "| --- | --- | --- | --- |"
    assert lines[idx + 2].startswith("| 可访问性 |")
    assert lines[idx + 3].startswith("| 原始 HTML |")
