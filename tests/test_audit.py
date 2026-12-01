import json

from eyelevel import DISCLAIMER
from eyelevel.audit.engine import audit_url
from eyelevel.audit.extract import analyze_html
from eyelevel.audit.robots import allowed_for, parse_robots
from eyelevel.audit.structured import flatten_offers, parse_structured
from eyelevel.bots import load_bots, match_bot, validate_catalog, load_catalog
from eyelevel.http_client import FetchResult, ip_is_blocked
from eyelevel.logs import analyze_log

PRODUCT_HTML = """<!doctype html>
<html lang="en">
<head>
  <title>MagSafe Case for iPhone 15 | Example</title>
  <link rel="canonical" href="https://shop.example/products/case">
  <meta property="og:title" content="MagSafe Case for iPhone 15">
  <meta name="description" content="A textured MagSafe case for iPhone 15 with a raised lip, written long enough to count as a real description for the heuristic.">
  <script type="application/ld+json">
  {"@context":"https://schema.org","@type":"Product","name":"MagSafe Case for iPhone 15","image":["https://shop.example/case.jpg"],"brand":{"@type":"Brand","name":"Example"},"description":"A textured MagSafe case for iPhone 15 with a raised lip, written long enough to count as a real description for the heuristic.","offers":{"@type":"Offer","price":"19.99","priceCurrency":"USD","availability":"https://schema.org/InStock","sku":"CASE-15"}}
  </script>
  <script src="https://cdn.shopify.com/shop.js"></script>
</head>
<body>
  <h1>MagSafe Case for iPhone 15</h1>
  <p class="price">$10.00</p>
  <p>In stock. Fits iPhone 15 with MagSafe and USB-C is not required.</p>
  <a href="/policies/refund-policy">Returns</a>
</body>
</html>
"""

SHELL_HTML = """<!doctype html>
<html><head><title>Shop</title></head>
<body><div id="root"></div><noscript>You need to enable JavaScript to run this app.</noscript>
<script src="/app.js"></script></body></html>
"""

ROBOTS = """User-agent: GPTBot
Disallow: /

User-agent: *
Disallow:

Sitemap: https://shop.example/sitemap.xml
"""

SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://shop.example/products/case</loc><lastmod>2026-11-01</lastmod></url>
</urlset>
"""


def result(url, body, status=200, content_type="text/html; charset=utf-8", headers=None):
    return FetchResult(
        requested_url=url,
        final_url=url,
        status=status,
        headers=headers or {},
        text=body,
        elapsed_ms=120,
        content_type=content_type,
        user_agent="test",
    )


class MapFetcher:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, *, user_agent, timeout=None):
        self.calls.append((url, user_agent))
        if url in self.routes:
            found = self.routes[url]
        else:
            found = result(url, "missing", status=404, content_type="text/plain")
        if callable(found):
            return found(url, user_agent)
        return found

    def close(self):
        return None


def shop_routes(probe=None):
    routes = {
        "https://shop.example/products/case": result("https://shop.example/products/case", PRODUCT_HTML),
        "https://shop.example/robots.txt": result("https://shop.example/robots.txt", ROBOTS, content_type="text/plain"),
        "https://shop.example/products.json?limit=10": result(
            "https://shop.example/products.json?limit=10",
            json.dumps({"products": [{"title": "MagSafe Case", "handle": "case", "vendor": "Example", "images": [{}], "variants": [{"price": "19.99", "sku": "CASE-15", "available": True}]}]}),
            content_type="application/json",
        ),
        "https://shop.example/products/case.json": result(
            "https://shop.example/products/case.json",
            json.dumps({"product": {"title": "MagSafe Case", "variants": [{"price": "19.99", "sku": "CASE-15"}]}}),
            content_type="application/json",
        ),
        "https://shop.example/sitemap.xml": result("https://shop.example/sitemap.xml", SITEMAP, content_type="application/xml"),
        "https://shop.example/llms.txt": result("https://shop.example/llms.txt", "missing", status=404, content_type="text/plain"),
        "https://shop.example/.well-known/ucp": result(
            "https://shop.example/.well-known/ucp",
            json.dumps({"ucp": {"version": "2026-08-25", "services": {"dev.ucp.shopping": []}}}),
            content_type="application/json",
        ),
    }
    if probe:
        routes["https://shop.example/products/case"] = probe
    return routes


def test_catalog_verification_policy():
    catalog = load_catalog()
    errors = validate_catalog(catalog)
    assert errors == []
    verified = [bot for bot in load_bots() if bot["verified"]]
    assert verified
    assert {bot["operator"] for bot in verified} <= {"OpenAI", "Perplexity", "Google", "Microsoft", "Amazon", "Anthropic"}
    extended = next(bot for bot in load_bots() if bot["id"] == "google-extended")
    assert extended["http_probe"] is False
    assert extended["verified"] is True
    assert extended["affects_score"] is False
    claude = next(bot for bot in load_bots() if bot["id"] == "claudebot")
    assert claude["verified"] is True
    assert claude["example_ua_official"] is False
    amazon = next(bot for bot in load_bots() if bot["id"] == "amzn-searchbot")
    assert amazon["verified"] is True
    assert not any(bot["operator"] == "xAI" for bot in load_bots())
    assert match_bot("Mozilla/5.0 (compatible; Applebot-Extended/1.0)")["id"] == "applebot-extended"


def test_robots_longest_rule_and_specific_agent():
    robots = parse_robots(
        "User-agent: *\nDisallow: /private\nAllow: /private/public\n\nUser-agent: Googlebot\nAllow: /\n"
    )
    assert allowed_for(robots, "Googlebot", "https://shop.example/private")[0] is True
    assert allowed_for(robots, "OAI-SearchBot", "https://shop.example/private/secret")[0] is False
    allowed, rule = allowed_for(robots, "OAI-SearchBot", "https://shop.example/private/public")
    assert allowed is True
    assert "Allow" in rule
    blocked = parse_robots("User-agent: GPTBot\nDisallow: /\n")
    assert allowed_for(blocked, "GPTBot", "https://shop.example/products/case")[0] is False
    assert allowed_for(blocked, "OAI-SearchBot", "https://shop.example/products/case")[0] is True


def test_structured_syntaxes_and_offer_gtin():
    html = """
    <div itemscope itemtype="https://schema.org/Product">
      <span itemprop="name">Micro Cable</span>
      <div itemprop="offers" itemscope itemtype="https://schema.org/Offer">
        <meta itemprop="price" content="12.50">
        <meta itemprop="priceCurrency" content="USD">
      </div>
    </div>
    <div vocab="https://schema.org/" typeof="Product">
      <span property="name">RDFa Cable</span>
      <div property="offers" typeof="Offer">
        <span property="price">15.00</span>
        <meta property="priceCurrency" content="USD">
      </div>
    </div>
    """
    parsed = parse_structured(html + '<script type="application/ld+json">{"@type":"Product","name":"JSON Case","offers":{"@type":"Offer","price":"9.00","priceCurrency":"USD","gtin12":"123456789012"}}</script>')
    names = {product["name"] for product in parsed["products"]}
    assert {"Micro Cable", "RDFa Cable", "JSON Case"} <= names
    json_product = next(product for product in parsed["products"] if product["name"] == "JSON Case")
    assert json_product["offers"][0]["gtin"] == "123456789012"
    broken = parse_structured('<script type="application/ld+json">{bad}</script>')
    assert broken["jsonld_errors"]


def test_product_model_offers_count_as_variants():
    html = """
    <script type="application/ld+json">
    {"@type":"Product","name":"Mouse","itemCondition":"https://schema.org/NewCondition",
     "offers":{"@type":"AggregateOffer","lowPrice":"10.00","priceCurrency":"USD"},
     "model":[{"@type":"ProductModel","name":"Mouse Black","sku":"BLK","mpn":"M-1","color":"Black",
                "offers":{"@type":"Offer","price":"10.00","priceCurrency":"USD","availability":"https://schema.org/InStock"}}]}
    </script>
    """
    parsed = parse_structured(html)
    assert len(parsed["products"]) == 1
    variant = parsed["products"][0]["variants"][0]
    assert variant["sku"] == "BLK"
    assert variant["offers"][0]["price"] == "10.00"
    kinds = {offer["type"] for offer in flatten_offers(parsed["products"])}
    assert kinds == {"AggregateOffer", "Offer"}


def test_js_shell_detected_from_raw_html():
    facts = analyze_html(SHELL_HTML)
    assert facts["visible_text_len"] < 80
    assert facts["products"] == []
    report = audit_url("https://shell.example/", fetcher=MapFetcher({
        "https://shell.example/": result("https://shell.example/", SHELL_HTML),
        "https://shell.example/robots.txt": result("https://shell.example/robots.txt", "User-agent: *\nDisallow:\n", content_type="text/plain"),
        "https://shell.example/products.json?limit=10": result("https://shell.example/products.json?limit=10", "nope", status=404, content_type="text/plain"),
        "https://shell.example/sitemap.xml": result("https://shell.example/sitemap.xml", "nope", status=404, content_type="text/plain"),
        "https://shell.example/llms.txt": result("https://shell.example/llms.txt", "nope", status=404, content_type="text/plain"),
        "https://shell.example/.well-known/ucp": result("https://shell.example/.well-known/ucp", "nope", status=404, content_type="text/plain"),
    }), max_pages=1)
    assert any(issue["id"] == "rendering.js_shell" for issue in report["issues"])
    assert "JavaScript" in report["markdown"] or "JavaScript" in json.dumps(report["issues"], ensure_ascii=False)


def test_audit_reports_real_price_mismatch_and_ignores_training_block():
    report = audit_url("https://shop.example/products/case", fetcher=MapFetcher(shop_routes()), max_pages=1, lang="zh")
    assert report["disclaimer"] == DISCLAIMER
    assert report["markdown"].splitlines()[2] == f"> {DISCLAIMER}"
    assert report["platform"]["name"] == "shopify"
    assert report["platform"]["ucp"]["version"] == "2026-08-25"
    price = next(issue for issue in report["issues"] if issue["id"] == "consistency.price")
    assert "19.99" in price["evidence"]
    assert "10.00" in price["evidence"]
    assert not any(issue["id"] == "access.robots.gptbot" for issue in report["issues"])
    assert any("GPTBot" in note["text"] for note in report["notes"])
    assert any(issue["id"] == "structured.shipping" for issue in report["issues"])
    assert report["discovery"]["matches"][0]["lastmod"] == "2026-11-01"
    assert 0 <= report["scores"]["overall"] <= 100
    robots_check = next(check for category in report["scores"]["categories"] if category["id"] == "access" for check in category["checks"] if check["id"] == "access.robots_shopping")
    assert robots_check["earned"] == robots_check["max_points"]
    assert "REPLACE_WITH_" in report["suggested_jsonld"]
    assert "19.99" in report["suggested_jsonld"]
    assert "NewCondition" not in report["suggested_jsonld"]
    vendors = {vendor["id"]: vendor for vendor in report["vendors"]}
    assert vendors["xai"]["readiness"] == "unknown"
    assert vendors["xai"]["crawlers"] == []
    assert "GrokBot" not in report["markdown"]
    openai = vendors["openai"]
    feed = next(item for item in openai["protocols"] if item["id"] == "product_feed")
    assert feed["source"].startswith("https://developers.openai.com/commerce/")
    assert next(field for field in feed["fields"] if field["id"] == "seller_name")["status"] == "not_checked"
    acp = next(item for item in openai["protocols"] if item["id"] == "acp")
    assert acp["result"] == "not_checked"
    google = next(item for item in vendors["google"]["protocols"] if item["id"] == "merchant_listing")
    assert google["source"].startswith("https://developers.google.com/search/docs/")
    assert any(field["id"] == "price" and field["status"] == "present" for field in google["fields"])


def test_probe_is_labeled_indicative(monkeypatch):
    def routed(url, user_agent):
        if "GPTBot" in user_agent:
            return result(url, "<html><title>Just a moment</title><p>challenge-platform</p></html>", status=403)
        return result(url, PRODUCT_HTML)

    routes = shop_routes()
    routes["https://shop.example/products/case"] = routed
    report = audit_url("https://shop.example/products/case", fetcher=MapFetcher(routes), probe_ua=True, max_pages=1, lang="zh")
    assert report["probe"]["disclaimer"]
    assert "官方 IP" in report["probe"]["disclaimer"]
    gpt = next(row for row in report["probe"]["results"] if row["id"] == "gptbot")
    assert gpt["challenge"] is True
    assert gpt["status"] == 403
    assert any(row["id"] == "google-extended" for row in report["probe"]["results"]) is False


def test_logs_verified_spoofed_and_ua_only():
    text = "\n".join([
        '192.0.2.10 - - [30/Nov/2026:00:00:00 +0000] "GET /products/a HTTP/1.1" 200 100 "-" "Mozilla/5.0 (compatible; GPTBot/1.4; +https://openai.com/gptbot)"',
        '198.51.100.8 - - [30/Nov/2026:00:00:01 +0000] "GET /products/b HTTP/1.1" 403 50 "-" "Mozilla/5.0 (compatible; GPTBot/1.4)"',
        '203.0.113.9 - - [30/Nov/2026:00:00:02 +0000] "GET /x HTTP/1.1" 200 10 "-" "Mozilla/5.0 (compatible; ClaudeBot/1.0)"',
        '{"ClientIP":"192.0.2.20","ClientRequestURI":"/products/c","EdgeResponseStatus":200,"ClientRequestUserAgent":"Mozilla/5.0 (compatible; PerplexityBot/1.0)"}',
        "this is not a log line",
    ])

    def fetch_text(url):
        if url.endswith("gptbot.json"):
            return json.dumps({"prefixes": [{"ipv4Prefix": "192.0.2.0/24"}]})
        if "perplexitybot" in url:
            return json.dumps({"prefixes": [{"ipv4Prefix": "203.0.113.0/24"}]})
        raise RuntimeError(url)

    report = analyze_log(text, fetch_text=fetch_text, lang="zh")
    assert report["summary"]["verified"] == 1
    assert report["summary"]["spoofed"] == 2
    assert report["summary"]["ua_only"] == 1
    assert report["summary"]["range_match_unverified"] == 0
    perplexity = next(hit for hit in report["hits"] if hit["bot_id"] == "perplexitybot")
    assert perplexity["verdict"] == "spoofed"
    assert "反向 DNS" in report["disclaimer"]


def test_private_ips_blocked():
    from eyelevel.http_client import HttpClient, guard_url

    assert ip_is_blocked("127.0.0.1")
    assert ip_is_blocked("10.1.1.1")
    assert ip_is_blocked("169.254.169.254")
    assert ip_is_blocked("::1")
    assert ip_is_blocked("::ffff:127.0.0.1")
    assert ip_is_blocked("8.8.8.8") is False
    assert guard_url("http://127.0.0.1/")
    assert guard_url("http://metadata.google.internal/computeMetadata/v1/")
    assert guard_url("http://0177.0.0.1/")
    assert guard_url("ftp://example.com/item")
    expired = HttpClient(deadline=0)
    result = expired.get("https://example.com/", user_agent="eyelevel-test")
    assert result.status is None
    assert result.error and "超时" in result.error


def _han(value: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in value)


def _strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, str):
        yield value


def test_zh_report_matches_existing_disclaimer():
    report = audit_url("https://shop.example/products/case", fetcher=MapFetcher(shop_routes()), max_pages=1, probe_ua=True, lang="zh")
    assert report["lang"] == "zh"
    assert report["disclaimer"] == DISCLAIMER
    assert "官方 IP" in report["probe"]["disclaimer"]
    assert report["markdown"].splitlines()[2] == f"> {DISCLAIMER}"


def test_en_report_keeps_scores_and_drops_generated_chinese():
    zh = audit_url("https://shop.example/products/case", fetcher=MapFetcher(shop_routes()), max_pages=1, probe_ua=True, lang="zh")
    en = audit_url("https://shop.example/products/case", fetcher=MapFetcher(shop_routes()), max_pages=1, probe_ua=True, lang="en")
    assert en["lang"] == "en"
    assert en["scores"]["overall"] == zh["scores"]["overall"]
    assert en["disclaimer"] != DISCLAIMER
    assert "not the chance" in en["disclaimer"]
    assert "official IP" in en["probe"]["disclaimer"]
    leftovers = sorted({text for text in _strings(en) if _han(text)})
    assert leftovers == []


def test_log_report_languages():
    text = "\n".join([
        '192.0.2.10 - - [30/Nov/2026:00:00:00 +0000] "GET /products/a HTTP/1.1" 200 100 "-" "Mozilla/5.0 (compatible; GPTBot/1.4; +https://openai.com/gptbot)"',
        '198.51.100.8 - - [30/Nov/2026:00:00:01 +0000] "GET /products/b HTTP/1.1" 403 50 "-" "Mozilla/5.0 (compatible; GPTBot/1.4)"',
    ])

    def fetch_text(url):
        if url.endswith("gptbot.json"):
            return json.dumps({"prefixes": [{"ipv4Prefix": "192.0.2.0/24"}]})
        raise RuntimeError(url)

    zh = analyze_log(text, fetch_text=fetch_text, lang="zh")
    en = analyze_log(text, fetch_text=fetch_text, lang="en")
    assert "反向 DNS" in zh["disclaimer"]
    assert "Reverse DNS" in en["disclaimer"]
    assert en["summary"] == zh["summary"]
    assert not any(_han(item) for item in _strings(en))


def test_cli_lang_switches_url_error(capsys):
    from eyelevel.cli import main

    assert main(["audit", "ftp://example.com/item"]) == 2
    english = capsys.readouterr().err
    assert "http or https" in english
    assert main(["audit", "ftp://example.com/item", "--lang", "zh"]) == 2
    chinese = capsys.readouterr().err
    assert "http 或 https" in chinese


def test_default_audit_language_is_english():
    report = audit_url("https://shop.example/products/case", fetcher=MapFetcher(shop_routes()), max_pages=1)
    assert report["lang"] == "en"
    assert not _han(report["disclaimer"])
