"""Verdicts, RFC 9309 robots handling, page states, and English output."""

import json
import re

from test_audit import MapFetcher, result, shop_routes

from eyelevel.audit.diagnosis import TRANSIENT_STATES, insert_diagnosis, stage_of
from eyelevel.audit.engine import audit_url, page_state

URL = "https://shop.example/products/case"
ROBOTS_URL = "https://shop.example/robots.txt"
HAN = re.compile(r"[一-鿿]")

READY_URL = "https://shop.example/products/aurora"
READY_DESCRIPTION = (
    "A slim MagSafe case for iPhone 16 Pro with a recycled polycarbonate shell, a raised camera lip "
    "and a 2 m drop rating. It ships with a USB-C cleaning cloth."
)
READY_JSONLD = {
    "@context": "https://schema.org",
    "@type": "Product",
    "name": "Aurora MagSafe Case for iPhone 16 Pro",
    "image": ["https://shop.example/aurora.jpg"],
    "brand": {"@type": "Brand", "name": "Example"},
    "description": READY_DESCRIPTION,
    "sku": "AUR-16P",
    "gtin13": "0123456789012",
    "color": "Black",
    "material": "Polycarbonate",
    "aggregateRating": {"@type": "AggregateRating", "ratingValue": "4.6", "reviewCount": "128"},
    "offers": {
        "@type": "Offer",
        "url": READY_URL,
        "price": "39.00",
        "priceCurrency": "USD",
        "availability": "https://schema.org/InStock",
        "itemCondition": "https://schema.org/NewCondition",
        "shippingDetails": {
            "@type": "OfferShippingDetails",
            "shippingRate": {"@type": "MonetaryAmount", "value": "0", "currency": "USD"},
            "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "US"},
        },
        "hasMerchantReturnPolicy": {
            "@type": "MerchantReturnPolicy",
            "applicableCountry": "US",
            "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
            "merchantReturnDays": 30,
        },
    },
}
READY_BODY = (
    "The Aurora case is made for iPhone 16 Pro and snaps onto MagSafe chargers without coming off. "
    "The shell is recycled polycarbonate with a soft-touch finish, and the raised lip keeps the camera "
    "off the table. Buttons are machined aluminium. Every case is drop tested from two metres onto "
    "concrete. The inside is lined with microfibre so the glass back stays clean. In the box you get "
    "the case and a USB-C cleaning cloth. Free shipping in the US, and returns are accepted for 30 days."
)
READY_HTML = f"""<!doctype html>
<html lang="en">
<head>
  <title>Aurora MagSafe Case for iPhone 16 Pro | Example</title>
  <link rel="canonical" href="{READY_URL}">
  <meta property="og:title" content="Aurora MagSafe Case for iPhone 16 Pro">
  <meta property="product:price:amount" content="39.00">
  <meta property="product:price:currency" content="USD">
  <meta name="description" content="{READY_DESCRIPTION}">
  <script type="application/ld+json">{json.dumps(READY_JSONLD)}</script>
</head>
<body>
  <h1>Aurora MagSafe Case for iPhone 16 Pro</h1>
  <p class="price">$39.00</p>
  <p>In stock. Ships in 1-2 business days.</p>
  <p>{READY_BODY}</p>
  <h2>Specifications</h2>
  <table><tr><th>Compatibility</th><td>iPhone 16 Pro</td></tr><tr><th>Material</th><td>Polycarbonate</td></tr></table>
  <h2>FAQ</h2>
  <p>Does it work with MagSafe chargers? Yes.</p>
  <a href="/policies/refund-policy">Returns</a> <a href="/policies/shipping-policy">Shipping</a>
</body>
</html>
"""


def ready_routes():
    routes = shop_routes()
    routes[READY_URL] = result(READY_URL, READY_HTML)
    routes["https://shop.example/sitemap.xml"] = result(
        "https://shop.example/sitemap.xml",
        f'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{READY_URL}</loc><lastmod>2026-11-20</lastmod></url></urlset>",
        content_type="application/xml",
    )
    routes["https://shop.example/products/aurora.json"] = result(
        "https://shop.example/products/aurora.json",
        json.dumps({"product": {"title": "Aurora", "variants": [{"price": "39.00", "sku": "AUR-16P"}]}}),
        content_type="application/json",
    )
    return routes


def failed(url, error):
    item = result(url, "", status=None)
    item.error = error
    return item


def run(routes, url=URL, lang="en"):
    return audit_url(url, fetcher=MapFetcher(routes), lang=lang)


def stages(report):
    return {stage["id"]: stage["status"] for stage in report["diagnosis"]["stages"]}


def han_strings(value, where=""):
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key != "suggested_jsonld":
                found += han_strings(item, f"{where}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found += han_strings(item, f"{where}[{index}]")
    elif isinstance(value, str) and HAN.search(value):
        found.append((where, value[:80]))
    return found


def test_complete_page_is_ready():
    report = run(ready_routes(), url=READY_URL)
    diagnosis = report["diagnosis"]
    assert diagnosis["verdict"] == "ready"
    assert stages(report) == {"fetch": "pass", "understand": "pass", "recommend": "pass"}
    assert diagnosis["top_fixes"] == []
    assert "## Diagnosis" in report["markdown"]
    assert report["markdown"].index("## Diagnosis") < report["markdown"].index("## Scores")


def test_gaps_give_needs_work_with_fixes_in_severity_order():
    report = run(shop_routes())
    diagnosis = report["diagnosis"]
    assert diagnosis["verdict"] == "needs_work"
    assert stages(report)["fetch"] == "pass"
    severities = [fix["severity"] for fix in diagnosis["top_fixes"]]
    assert severities[0] == "high"
    assert severities == sorted(severities, key=["critical", "high", "medium", "low"].index)
    assert diagnosis["top_fixes"][0]["id"] == "consistency.price"
    assert diagnosis["blocked_crawlers"] == [
        {"token": "GPTBot", "operator": "OpenAI", "purpose": "training", "scored": False}
    ]


def test_chinese_diagnosis():
    report = run(shop_routes(), lang="zh")
    diagnosis = report["diagnosis"]
    assert diagnosis["label"] == "需要改进"
    assert diagnosis["stages"][0]["question"] == "代理能抓到吗？"
    assert "## 诊断" in report["markdown"]


def test_rate_limit_is_inconclusive_not_a_page_failure():
    routes = shop_routes()
    routes[URL] = result(URL, "Too many requests", status=429, content_type="text/plain")
    report = run(routes)
    diagnosis = report["diagnosis"]
    assert diagnosis["verdict"] == "inconclusive"
    assert report["pages"][0]["state"] == "rate_limited"
    assert set(stages(report).values()) == {"unknown"}
    assert [fix["id"] for fix in diagnosis["top_fixes"]] == ["access.status"]
    titles = [issue["title"] for issue in report["issues"]]
    assert "No readable product HTML" not in titles
    assert all(vendor["readiness"] == "unknown" for vendor in report["vendors"])
    openai = next(vendor for vendor in report["vendors"] if vendor["id"] == "openai")
    assert all(field["status"] == "not_checked" for field in openai["protocols"][0]["fields"])


def test_challenge_page_is_blocked():
    routes = shop_routes()
    routes[URL] = result(URL, "<html><title>Just a moment...</title>Verifying your connection</html>", status=403)
    report = run(routes)
    assert report["diagnosis"]["verdict"] == "blocked"
    assert stages(report)["understand"] == "unknown"
    assert all(vendor["readiness"] == "gaps" for vendor in report["vendors"])


def test_robots_5xx_means_full_disallow():
    routes = shop_routes()
    routes[ROBOTS_URL] = result(ROBOTS_URL, "oops", status=503, content_type="text/plain")
    report = run(routes)
    assert report["robots"]["state"] == "unreachable"
    assert report["diagnosis"]["verdict"] == "blocked"
    assert all(path["allowed"] is False for entry in report["robots"]["entries"] for path in entry["paths"])
    robots_issues = [issue for issue in report["issues"] if issue["id"].startswith(("access.robots", "discovery.robots"))]
    assert [issue["id"] for issue in robots_issues] == ["discovery.robots_file"]
    assert robots_issues[0]["severity"] == "critical"
    openai = next(vendor for vendor in report["vendors"] if vendor["id"] == "openai")
    assert openai["readiness"] == "gaps"
    assert {row["status"] for row in openai["crawlers"]} == {"blocked"}


def test_robots_4xx_means_no_rules():
    routes = shop_routes()
    routes[ROBOTS_URL] = result(ROBOTS_URL, "<html>denied</html>", status=403)
    report = run(routes)
    assert report["robots"]["state"] == "missing"
    assert stages(report)["fetch"] == "pass"
    assert not report["diagnosis"]["blocked_crawlers"]
    robots_file = next(issue for issue in report["issues"] if issue["id"] == "discovery.robots_file")
    assert robots_file["severity"] == "low"


def test_robots_without_response_is_unknown_not_blocked():
    routes = shop_routes()
    routes[ROBOTS_URL] = failed(ROBOTS_URL, "请求超时")
    report = run(routes)
    assert report["robots"]["state"] == "error"
    assert not report["diagnosis"]["blocked_crawlers"]
    access = next(category for category in report["scores"]["categories"] if category["id"] == "access")
    shopping = next(check for check in access["checks"] if check["id"] == "access.robots_shopping")
    assert shopping["applicable"] is False


def test_network_error_does_not_claim_http():
    routes = shop_routes()
    routes[URL] = failed(URL, "请求超时")
    report = run(routes)
    assert report["diagnosis"]["verdict"] == "inconclusive"
    assert all(issue["id"] != "access.https" for issue in report["issues"])


def test_english_reports_have_no_chinese_left():
    variants = {"ok": shop_routes(), "ready": ready_routes()}
    limited = shop_routes()
    limited[URL] = result(URL, "slow down", status=429, content_type="text/plain")
    variants["429"] = limited
    down = shop_routes()
    down[ROBOTS_URL] = result(ROBOTS_URL, "oops", status=503, content_type="text/plain")
    variants["robots 503"] = down
    forbidden = shop_routes()
    forbidden[ROBOTS_URL] = result(ROBOTS_URL, "<html>no</html>", status=403)
    variants["robots 403"] = forbidden
    timeout = shop_routes()
    timeout[URL] = failed(URL, "请求超时")
    timeout[ROBOTS_URL] = failed(ROBOTS_URL, "请求超时")
    variants["timeout"] = timeout
    for name, routes in variants.items():
        url = READY_URL if name == "ready" else URL
        leftovers = han_strings(run(routes, url=url))
        assert leftovers == [], (name, leftovers[:5])


def test_page_states():
    assert page_state(status=200, error=None, challenge=False, html=True, readable=True) == "ok"
    assert page_state(status=429, error=None, challenge=False, html=False, readable=False) == "rate_limited"
    assert page_state(status=502, error=None, challenge=False, html=True, readable=False) == "server_error"
    assert page_state(status=403, error=None, challenge=True, html=True, readable=False) == "challenge"
    assert page_state(status=403, error=None, challenge=False, html=True, readable=False) == "forbidden"
    assert page_state(status=404, error=None, challenge=False, html=True, readable=False) == "not_found"
    assert page_state(status=None, error="请求超时", challenge=False, html=False, readable=False) == "network_error"
    assert page_state(status=None, error="拒绝访问内部主机 localhost", challenge=False, html=False, readable=False) == "refused"
    assert page_state(status=200, error=None, challenge=False, html=False, readable=False) == "not_html"
    assert {"rate_limited", "server_error", "network_error"} == set(TRANSIENT_STATES)


def test_issue_titles_keep_their_case():
    from eyelevel.audit.diagnosis import diagnose

    report = {
        "pages": [{"state": "ok", "readable": True}],
        "robots": {"state": "ok", "entries": []},
        "issues": [{"id": "consistency.og_title", "severity": "medium", "title": "og:title does not match the product name"}],
        "scores": {"overall": 90},
    }
    diagnosis = diagnose(report, "en")
    understand = next(stage for stage in diagnosis["stages"] if stage["id"] == "understand")
    assert understand["summary"] == "og:title does not match the product name"
    assert diagnosis["verdict"] == "needs_work"


def test_stage_of_and_markdown_insert():
    assert stage_of("access.robots.oai-searchbot") == "fetch"
    assert stage_of("discovery.robots_file") == "fetch"
    assert stage_of("structured.price") == "understand"
    assert stage_of("consistency.title") == "understand"
    assert stage_of("structured.identifier") == "recommend"
    assert stage_of("platform.products_json") == "recommend"
    diagnosis = {"label": "Ready", "headline": "All good.", "stages": [], "top_fixes": []}
    text = insert_diagnosis("# Title\n\nintro\n\n## Scores\n\nx\n", diagnosis)
    assert text.index("## Diagnosis") < text.index("## Scores")
    assert insert_diagnosis("no headings", diagnosis).endswith("Nothing to fix first in this run.\n\n")


def test_jsonld_id_references_resolved():
    from eyelevel.audit.structured import flatten_offers, parse_structured

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@id": "https://shop.example/#brand", "@type": "Brand", "name": "Acme"},
            {"@id": "https://shop.example/#img", "@type": "ImageObject", "url": "https://shop.example/p.jpg"},
            {"@id": "https://shop.example/#ship", "@type": "OfferShippingDetails"},
            {"@id": "https://shop.example/#ret", "@type": "MerchantReturnPolicy", "merchantReturnDays": 30},
            {
                "@id": "https://shop.example/#offer",
                "@type": "Offer",
                "price": "49.00",
                "priceCurrency": "USD",
                "availability": "https://schema.org/InStock",
                "shippingDetails": {"@id": "https://shop.example/#ship"},
                "hasMerchantReturnPolicy": {"@id": "https://shop.example/#ret"},
            },
            {
                "@id": "https://shop.example/#v1",
                "@type": "Product",
                "name": "Acme Case Black",
                "sku": "AC-BLK",
                "offers": {"@id": "https://shop.example/#offer"},
            },
            {
                "@id": "https://shop.example/#group",
                "@type": "ProductGroup",
                "name": "Acme Case",
                "brand": {"@id": "https://shop.example/#brand"},
                "image": {"@id": "https://shop.example/#img"},
                "hasVariant": [{"@id": "https://shop.example/#v1"}],
            },
        ],
    }
    parsed = parse_structured(f'<script type="application/ld+json">{json.dumps(graph)}</script>')
    assert len(parsed["products"]) == 1
    product = parsed["products"][0]
    assert product["brand"] == "Acme"
    assert product["images"] == ["https://shop.example/p.jpg"]
    assert len(product["variants"]) == 1
    offers = flatten_offers(parsed["products"])
    assert len(offers) == 1
    assert offers[0]["price"] == "49.00"
    assert offers[0]["shipping"] is True
    assert offers[0]["returns"] is True


def test_waf_challenges_beyond_cloudflare():
    cases = [
        result(URL, "<html><body>Sorry! We just need to make sure you're not a robot. api-services-support@amazon.com</body></html>", status=503),
        result(URL, "<html><body>blocked</body></html>", status=403, headers={"x-datadome": "protected"}),
        result(URL, "<html><body><div id='px-captcha'></div></body></html>", status=403),
        result(URL, "<html><body>blocked</body></html>", status=403, headers={"x-amzn-waf-action": "challenge"}),
        result(URL, "<html><title>Access Denied</title><body>Access Denied Reference #18.9f2a11</body></html>", status=403),
    ]
    for response in cases:
        routes = shop_routes()
        routes[URL] = response
        report = run(routes)
        assert report["pages"][0]["state"] == "challenge"
        assert report["diagnosis"]["verdict"] == "blocked"
        assert han_strings(report) == []


def test_rate_limit_skips_secondary_fetches():
    routes = shop_routes()
    routes[URL] = result(URL, "Too many requests", status=429, content_type="text/plain")
    fetcher = MapFetcher(routes)
    report = audit_url(URL, fetcher=fetcher, lang="en")
    fetched_urls = [u for u, _ in fetcher.calls]
    assert URL in fetched_urls
    assert ROBOTS_URL in fetched_urls
    assert not any("sitemap.xml" in u or "products.json" in u or "llms.txt" in u for u in fetched_urls)
    assert not any(issue["id"] == "discovery.sitemap" for issue in report["issues"])
    assert han_strings(report) == []


def test_sitemap_prioritizes_product_shards_and_incomplete_does_not_penalize():
    # 1) Product shard listed last in index is prioritized first and found.
    index_xml = (
        '<?xml version="1.0"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<sitemap><loc>https://shop.example/sitemap-blog-{i}.xml</loc></sitemap>" for i in range(1, 6))
        + "<sitemap><loc>https://shop.example/sitemap-products-1.xml</loc></sitemap>"
        + "</sitemapindex>"
    )
    blog_xml = '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://shop.example/blog/1</loc></url></urlset>'
    prod_xml = f'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{URL}</loc><lastmod>2026-12-01</lastmod></url></urlset>'
    routes = shop_routes()
    routes["https://shop.example/sitemap.xml"] = result("https://shop.example/sitemap.xml", index_xml, content_type="application/xml")
    for i in range(1, 6):
        routes[f"https://shop.example/sitemap-blog-{i}.xml"] = result(f"https://shop.example/sitemap-blog-{i}.xml", blog_xml, content_type="application/xml")
    routes["https://shop.example/sitemap-products-1.xml"] = result("https://shop.example/sitemap-products-1.xml", prod_xml, content_type="application/xml")
    report = run(routes)
    assert len(report["discovery"]["matches"]) == 1

    # 2) When incomplete shards do not contain the URL, discovery.url_listed stays N/A instead of penalizing.
    index_no_match = (
        '<?xml version="1.0"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<sitemap><loc>https://shop.example/sitemap-blog-{i}.xml</loc></sitemap>" for i in range(1, 6))
        + "</sitemapindex>"
    )
    routes["https://shop.example/sitemap.xml"] = result("https://shop.example/sitemap.xml", index_no_match, content_type="application/xml")
    report2 = run(routes)
    assert report2["discovery"]["incomplete"] is True
    assert not any(issue["id"] == "discovery.url_listed" for issue in report2["issues"])
    assert han_strings(report2) == []


def test_spa_shell_with_header_footer_chrome_detected():
    chrome = "Navigation Home Shop About Support Contact Privacy Terms Cookie Preferences " * 6
    html = f"""<!doctype html>
    <html lang="en"><head><title>Store</title></head>
    <body>
      <header><nav>{chrome}</nav></header>
      <div id="__next"><main></main></div>
      <footer>{chrome}</footer>
      <script src="/bundle.js"></script>
    </body></html>"""
    routes = shop_routes()
    routes[URL] = result(URL, html)
    report = run(routes)
    assert any(issue["id"] == "rendering.js_shell" for issue in report["issues"])
    assert han_strings(report) == []


def test_bot_meta_and_x_robots_tag_scoping():
    # Training-only bot noindex should NOT trigger an access failure.
    training_html = READY_HTML.replace("<head>", '<head><meta name="GPTBot" content="noindex">')
    routes = ready_routes()
    routes[READY_URL] = result(READY_URL, training_html, headers={"x-robots-tag": "GPTBot: noindex"})
    report = run(routes, url=READY_URL)
    assert not any(issue["id"] in {"access.meta_robots", "access.x_robots"} for issue in report["issues"])
    assert han_strings(report) == []

    # Shopping/search bot noindex or X-Robots-Tag: none MUST trigger critical failure.
    blocked_html = READY_HTML.replace("<head>", '<head><meta name="OAI-SearchBot" content="noindex">')
    routes[READY_URL] = result(READY_URL, blocked_html, headers={"x-robots-tag": "none"})
    report2 = run(routes, url=READY_URL)
    ids = {issue["id"] for issue in report2["issues"]}
    assert {"access.meta_robots", "access.x_robots"} <= ids
    assert report2["diagnosis"]["verdict"] == "blocked"


def test_price_mismatch_does_not_false_match_decimal_100x():
    from eyelevel.audit.checks import _same_price

    assert _same_price("19.99", "19.99") is True
    assert _same_price("1999", "19.99") is True
    assert _same_price("10.00", "1000.00") is False
    assert _same_price("1.00", "100.00") is False


def test_non_product_page_note_and_en_translation():
    html = "<!doctype html><html lang='en'><head><title>About Us</title></head><body><h1>About Us</h1><p>" + ("Hello world " * 40) + "</p></body></html>"
    url = "https://shop.example/about"
    routes = shop_routes()
    routes[url] = result(url, html)
    routes["https://shop.example/products.json?limit=10"] = result("https://shop.example/products.json?limit=10", "nope", status=404, content_type="text/plain")
    report = audit_url(url, fetcher=MapFetcher(routes), max_pages=1, lang="en")
    assert any("does not look like a product detail page" in note["text"] for note in report["notes"])
    assert han_strings(report) == []
