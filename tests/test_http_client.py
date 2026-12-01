"""Fetch details: charset sniffing, Retry-After, and the audit deadline."""

import time

import httpx

from eyelevel import http_client
from eyelevel.http_client import HttpClient, _retry_delay, sniff_charset


def client_with(monkeypatch, handler, **kwargs) -> HttpClient:
    monkeypatch.setattr(http_client, "_guard_host", lambda host, unresolved_ok=False: None)
    client = HttpClient(min_interval=0, **kwargs)
    client._client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)
    return client


def test_sniff_charset():
    assert sniff_charset(b'<html><head><meta charset="shift_jis">') == "shift_jis"
    assert sniff_charset(b'<meta http-equiv="Content-Type" content="text/html; charset=GBK">') == "gbk"
    assert sniff_charset(b"<p>no meta</p>") is None
    assert sniff_charset(b"<meta charset=not-a-codec>") is None


def test_meta_charset_decodes_the_body(monkeypatch):
    body = '<html><head><meta charset="shift_jis"><title>商品</title></head></html>'.encode("shift_jis")
    client = client_with(monkeypatch, lambda request: httpx.Response(200, headers={"content-type": "text/html"}, content=body))
    fetched = client.get("https://shop.example/p", user_agent="test")
    assert "<title>商品</title>" in fetched.text


def test_retry_after_forms():
    assert _retry_delay({"retry-after": "3"}) == 3.0
    assert _retry_delay({"retry-after": "120"}) == 8.0
    assert _retry_delay({"retry-after": "Wed, 21 Oct 2015 07:28:00 GMT"}) == 1.0
    assert _retry_delay({}) == 2.5


def test_429_retry_waits_only_inside_the_deadline(monkeypatch):
    calls = []

    def handler(request):
        calls.append(request.url)
        return httpx.Response(429, headers={"retry-after": "8"}, content=b"slow down")

    client = client_with(monkeypatch, handler, deadline=time.monotonic() + 2)
    started = time.monotonic()
    fetched = client.get("https://shop.example/p", user_agent="test")
    assert fetched.status == 429
    assert len(calls) == 1
    assert time.monotonic() - started < 2
