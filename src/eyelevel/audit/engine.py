"""Fetch a small, polite slice of a site and score what was actually retrieved."""

from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from eyelevel import DISCLAIMER, PROBE_DISCLAIMER, __version__
from eyelevel.i18n import localize, normalize_lang, say
from eyelevel.audit.checks import evaluate, hostpath
from eyelevel.audit.diagnosis import TRANSIENT_STATES, diagnose, insert_diagnosis
from eyelevel.audit.extract import analyze_html
from eyelevel.audit.report import render_markdown
from eyelevel.audit.robots import allowed_for, parse_robots
from eyelevel.audit.structured import first_present, flatten_offers
from eyelevel.audit.vendors import build_vendors
from eyelevel.bots import load_bots
from eyelevel.http_client import BROWSER_UA, FetchResult, HttpClient

MAX_PAGES = 10
FETCH_BUDGET = 40
SITEMAP_DOCS = 4
CHALLENGE_MARKERS = (
    # Cloudflare
    "verifying your connection",
    "just a moment",
    "cf-browser-verification",
    "challenge-platform",
    "attention required",
    "/cdn-cgi/challenge",
    # Amazon bot / CAPTCHA wall
    "api-services-support@amazon.com",
    "/errors/validatecaptcha",
    "opfcaptcha",
    "sorry! we just need to make sure you're not a robot",
    "enter the characters you see below",
    # DataDome
    "geo.captcha-delivery.com",
    "captcha-delivery.com",
    "datadome.co/captcha",
    # PerimeterX / HUMAN
    "px-captcha",
    "/_px/",
    "window._pxappid",
    # Imperva / Incapsula
    "_incapsula_resource",
    "incapsula incident id",
    # AWS WAF
    "awswafintegration",
    "window.awswaf",
)
PRODUCT_PATH_RE = re.compile(r"/(?:products?|item|goods|p|dp)/[^/]+", re.I)
GUARD_MARKERS = ("拒绝访问", "解析到非公网地址", "只允许 http", "URL 没有主机名")


def audit_url(
    url: str,
    *,
    probe_ua: bool = False,
    max_pages: int = 3,
    fetcher=None,
    bots: list[dict] | None = None,
    lang: str = "en",
    timeout_s: float | None = None,
    on_fetch=None,
) -> dict:
    """Audit one URL and return the report in `lang`.

    `on_fetch`, when given, is called with a small dict after every request
    (label, url, status, error, elapsed_ms). The CLI uses it for progress.
    """
    chosen = normalize_lang(lang)
    normalized = normalize_url(url, lang=chosen)
    max_pages = max(1, min(MAX_PAGES, int(max_pages)))
    catalog = bots if bots is not None else load_bots()
    own = fetcher is None
    deadline = time.monotonic() + timeout_s if timeout_s else None
    client = fetcher or HttpClient(deadline=deadline)
    try:
        report = _audit(normalized, probe_ua=probe_ua, max_pages=max_pages, fetcher=client, bots=catalog, on_fetch=on_fetch)
    finally:
        if own and hasattr(client, "close"):
            client.close()
    report["markdown"] = render_markdown(report)
    report = localize(report, chosen)
    report["diagnosis"] = diagnose(report, chosen)
    report["markdown"] = insert_diagnosis(report["markdown"], report["diagnosis"], chosen)
    return report


def normalize_url(url: str, *, lang: str = "en") -> str:
    text = (url or "").strip()
    if not text:
        raise ValueError(say(lang, "请输入 URL"))
    if not re.match(r"^[a-z][a-z0-9+.-]*://", text, re.I):
        text = "https://" + text
    parts = urlsplit(text)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError(say(lang, "只接受 http 或 https 的公开页面 URL"))
    return text


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _is_challenge(result: FetchResult) -> bool:
    headers = {key.lower(): (value or "").lower() for key, value in (result.headers or {}).items()}
    if "challenge" in headers.get("cf-mitigated", ""):
        return True
    if "protected" in headers.get("x-datadome", "") or "captcha" in headers.get("x-datadome", ""):
        return True
    if headers.get("x-amzn-waf-action", "") in {"challenge", "captcha"}:
        return True
    if headers.get("x-px-blocked") or "captcha" in headers.get("x-px-action", ""):
        return True
    if not result.text:
        return False
    if result.status not in {401, 403, 429, 503} and len(result.text) > 80_000:
        return False
    sample = result.text[:30_000].lower()
    if any(marker in sample for marker in CHALLENGE_MARKERS):
        return True
    if result.status in {403, 429, 503} and len(result.text) < 10_000 and "access denied" in sample and "reference #" in sample:
        return True
    return False


def _looks_html(result: FetchResult) -> bool:
    ctype = (result.content_type or "").lower()
    if "html" in ctype:
        return True
    if "json" in ctype or "xml" in ctype:
        return False
    sample = result.text.lstrip()[:300].lower()
    return sample.startswith("<!doctype") or sample.startswith("<html") or "<html" in sample


def _origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def _parse_sitemap(text: str, page_url: str) -> dict | None:
    if not text or text.lstrip()[:1] == "<" and "html" in text[:200].lower() and "<urlset" not in text[:500].lower() and "<sitemapindex" not in text[:500].lower():
        if "<urlset" not in text[:1000].lower() and "<sitemapindex" not in text[:1000].lower():
            return None
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return None
    kind = _local(root.tag)
    if kind == "sitemapindex":
        children = []
        for element in root.iter():
            if _local(element.tag) == "loc" and element.text:
                children.append(urljoin(page_url, element.text.strip()))
        return {"kind": "index", "children": children, "locs": [], "truncated": False}
    if kind == "urlset":
        locs = []
        truncated = False
        for node in list(root):
            if _local(node.tag) != "url":
                continue
            loc = None
            lastmod = None
            for child in list(node):
                if _local(child.tag) == "loc" and child.text:
                    loc = urljoin(page_url, child.text.strip())
                elif _local(child.tag) == "lastmod" and child.text:
                    lastmod = child.text.strip()
            if loc:
                locs.append({"loc": loc, "lastmod": lastmod})
            if len(locs) >= 20000:
                truncated = True
                break
        return {"kind": "urlset", "children": [], "locs": locs, "truncated": truncated}
    return None


def _product_links(html: str, base: str) -> list[str]:
    primary: list[str] = []
    secondary: list[str] = []
    seen: set[str] = set()
    for match in re.finditer(r"""href=["']([^"'#]+)""", html or "", re.I):
        absolute = urljoin(base, match.group(1))
        path = urlsplit(absolute).path
        clean_path = path.rstrip("/")
        if clean_path.endswith(("/products", "/product", "/items", "/item", "/goods")):
            continue
        clean = absolute.split("#")[0]
        if clean in seen:
            continue
        if re.search(r"/products?/[^/]+", path, re.I):
            seen.add(clean)
            primary.append(clean)
        elif PRODUCT_PATH_RE.search(path):
            seen.add(clean)
            secondary.append(clean)
        if len(primary) >= 10:
            break
    return (primary + secondary)[:10]


def _title_of(html: str) -> str | None:
    match = re.search(r"<title[^>]*>(.*?)</title>", html or "", re.I | re.S)
    if not match:
        return None
    return re.sub(r"\s+", " ", match.group(1)).strip()[:180]


def page_state(*, status: int | None, error: str | None, challenge: bool, html: bool, readable: bool) -> str:
    """Why a page could or could not be read. See TRANSIENT_STATES for the ones worth re-running."""
    if readable:
        return "ok"
    if challenge:
        return "challenge"
    if status is None:
        if error and any(marker in error for marker in GUARD_MARKERS):
            return "refused"
        return "network_error"
    if status == 429:
        return "rate_limited"
    if status >= 500:
        return "server_error"
    if status in (401, 403):
        return "forbidden"
    if status in (404, 410):
        return "not_found"
    if 400 <= status < 500:
        return "client_error"
    if 300 <= status < 400:
        return "redirect"
    if not html:
        return "not_html"
    return "unreadable"


def robots_state(result: FetchResult, parseable: bool) -> str:
    """RFC 9309 reading of the robots.txt response.

    `ok`: 2xx with rules. `invalid`: 2xx that is not a robots file (often HTML).
    `missing`: 4xx other than 429, or a redirect chain that never ends; crawlers
    may fetch anything. `unreachable`: the server answered 429 or 5xx; crawlers
    must assume the whole site is disallowed. `error`: no answer at all. RFC
    9309 treats that as unreachable too, but from here a timeout or DNS failure
    may be this machine's network, so the rules are reported as unknown instead
    of as a block the site never sent.
    """
    status = result.status
    if status is None:
        if result.error and result.error.startswith("重定向"):
            return "missing"
        return "error"
    if status == 429 or status >= 500:
        return "unreachable"
    if 400 <= status < 500:
        return "missing"
    if 200 <= status < 300:
        return "ok" if parseable else "invalid"
    return "invalid"


def _audit(url: str, *, probe_ua: bool, max_pages: int, fetcher, bots: list[dict], on_fetch=None) -> dict:
    started = datetime.now(timezone.utc)
    fetches: list[dict] = []
    budget = {"left": FETCH_BUDGET}

    def grab(target: str, user_agent: str, label: str, timeout: float | None = None) -> FetchResult:
        if budget["left"] <= 0:
            return FetchResult(
                requested_url=target,
                final_url=target,
                status=None,
                headers={},
                text="",
                elapsed_ms=0,
                error="已达到单次审计的请求上限",
                user_agent=user_agent,
            )
        budget["left"] -= 1
        result = fetcher.get(target, user_agent=user_agent, timeout=timeout)
        record = {
            "url": target,
            "final_url": result.final_url,
            "status": result.status,
            "elapsed_ms": result.elapsed_ms,
            "label": label,
            "error": result.error,
            "truncated": result.truncated,
            "content_type": result.content_type,
        }
        fetches.append(record)
        if on_fetch is not None:
            try:
                on_fetch(dict(record))
            except Exception:  # progress output must never break an audit
                pass
        return result

    def make_page(result: FetchResult) -> dict:
        challenge = _is_challenge(result)
        html = _looks_html(result)
        facts = None
        error = result.error
        if html and result.text and not error:
            try:
                facts = analyze_html(result.text, result.headers, result.final_url or result.requested_url)
            except Exception as exc:  # parsing should not hide the fetch
                error = f"HTML 解析失败: {exc.__class__.__name__}"
        readable = error is None and result.status is not None and 200 <= result.status < 300 and html and not challenge and facts is not None
        path = urlsplit(result.final_url or result.requested_url).path.lower()
        is_product = bool(PRODUCT_PATH_RE.search(path))
        if facts and facts.get("products"):
            is_product = True
        state = page_state(status=result.status, error=error, challenge=challenge, html=html, readable=readable)
        return {
            "requested_url": result.requested_url,
            "final_url": result.final_url or result.requested_url,
            "status": result.status,
            "elapsed_ms": result.elapsed_ms,
            "headers": result.headers,
            "error": error,
            "content_type": result.content_type,
            "redirects": result.redirects,
            "truncated": result.truncated,
            "challenge": challenge,
            "readable": readable,
            "state": state,
            "is_product": is_product,
            "facts": facts,
            "shopify_prices": [],
            "title": (facts or {}).get("title") if facts else _title_of(result.text),
        }

    seed_result = grab(url, BROWSER_UA, "browser")
    pages = [make_page(seed_result)]
    seed = pages[0]
    origin = _origin(seed["final_url"] or url)
    notes: list[dict] = []
    extra_issues: list[dict] = []

    robots_result = grab(origin + "/robots.txt", BROWSER_UA, "robots.txt")
    parsed_robots = parse_robots(robots_result.text or "")
    rstate = robots_state(robots_result, parsed_robots.parseable)
    robots_seen = f"HTTP {robots_result.status}" if robots_result.status is not None else (robots_result.error or "没有响应")
    unreachable_rule = None
    if rstate == "ok":
        robots_file = parsed_robots
    elif rstate == "missing":
        robots_file = parse_robots("")
        if robots_result.status == 404:
            notes.append({"kind": "robots", "text": "robots.txt 返回 404。按约定这表示没有额外限制，建议仍显式允许购物 token。"})
        else:
            notes.append({"kind": "robots", "text": f"robots.txt 返回 {robots_seen}。按 RFC 9309，4xx 等于没有 robots 限制；但 401 或 403 往往说明防火墙也会拦住爬虫。"})
    elif rstate == "unreachable":
        robots_file = parse_robots("")
        robots_file.parseable = False
        robots_file.error = robots_seen
        unreachable_rule = f"robots.txt {robots_seen}，按 RFC 9309 视为全站禁止"
        notes.append({"kind": "robots", "text": f"这次拿不到 robots.txt（{robots_seen}）。按 RFC 9309，爬虫拿不到 robots.txt 时要按全站禁止处理，所以这次把所有 token 都记为拒绝。"})
    elif rstate == "error":
        robots_file = parse_robots("")
        robots_file.parseable = False
        robots_file.error = robots_seen
        notes.append({"kind": "robots", "text": f"这次请求 robots.txt 没有拿到响应（{robots_seen}），所以不知道它的规则。可能是对方的问题，也可能只是这次网络不通。"})
    else:
        robots_file = parsed_robots
        robots_file.parseable = False
        robots_file.error = parsed_robots.error or robots_seen

    skip_secondary = seed["state"] in TRANSIENT_STATES
    signals = list((seed.get("facts") or {}).get("platform_signals") or [])
    endpoints: list[dict] = []
    catalog_products = None
    llms_status = None
    llms_error = None
    llms_excerpt = ""
    ucp = None
    ucp_status = None

    if not skip_secondary:
        catalog_result = grab(origin + "/products.json?limit=10", BROWSER_UA, "products.json")
        catalog_products = _shopify_catalog(catalog_result)
        if catalog_products is not None:
            signals.append("products.json")
        platform_name = _platform_name(signals)

        if not seed["is_product"]:
            discovered = []
            if catalog_products:
                for product in catalog_products:
                    handle = product.get("handle")
                    if handle:
                        discovered.append(origin + "/products/" + str(handle))
            elif seed_result.text:
                discovered = _product_links(seed_result.text, seed["final_url"])
            existing = {hostpath(page["final_url"]) for page in pages}
            for product_url in discovered:
                if len([page for page in pages if page["is_product"]]) >= max_pages:
                    break
                if hostpath(product_url) in existing:
                    continue
                page = make_page(grab(product_url, BROWSER_UA, "product"))
                pages.append(page)
                existing.add(hostpath(page["final_url"]))

        product_pages = [page for page in pages if page["is_product"]]
        if platform_name == "shopify":
            for page in product_pages:
                handle = _handle(page["final_url"])
                if not handle:
                    continue
                product_json = grab(origin + f"/products/{handle}.json", BROWSER_UA, "product.json")
                prices = _shopify_prices(product_json)
                page["shopify_prices"] = prices
                page["shopify_json_status"] = product_json.status

        llms = grab(origin + "/llms.txt", BROWSER_UA, "llms.txt")
        llms_status = llms.status
        llms_error = llms.error
        if llms.status == 200 and llms.text and "html" not in (llms.content_type or "").lower():
            llms_excerpt = " ".join(llms.text.split())[:240]
            notes.append({"kind": "llms", "text": f"/llms.txt 返回 200。开头：{llms_excerpt}"})
        else:
            notes.append({"kind": "llms", "text": f"/llms.txt 返回 {llms.status or llms.error}。这只是信息，不计分，也不代表站点是否对代理友好。"})

        ucp_result = grab(origin + "/.well-known/ucp", BROWSER_UA, "ucp")
        ucp_status = ucp_result.status
        ucp = _parse_ucp(ucp_result)
        if ucp:
            notes.append({"kind": "ucp", "text": f"抓到 /.well-known/ucp，version={ucp.get('version') or '未知'}，services={', '.join(ucp.get('services') or []) or '无'}。这只说明该 URL 返回了这份清单。"})
        elif platform_name == "shopify":
            notes.append({"kind": "ucp", "text": f"/.well-known/ucp 返回 {ucp_result.status or ucp_result.error}。这不能说明商店是否加入 Shopify Catalog，只能说明这个地址没有返回 UCP 清单。"})

        endpoints = [
            {
                "name": "products.json",
                "url": origin + "/products.json?limit=10",
                "status": catalog_result.status,
                "error": catalog_result.error,
                "sample": _catalog_sample(catalog_products),
            }
        ]
        if platform_name == "shopify":
            if catalog_products is None:
                extra_issues.append(
                    {
                        "id": "platform.products_json",
                        "severity": "medium",
                        "category": "discovery",
                        "title": "Shopify 店面的 /products.json 没有返回商品列表",
                        "evidence": f"HTTP {catalog_result.status or catalog_result.error}",
                        "why": "很多抓取会试这个公开目录。它不是 Shopify Catalog，也不是后台 API。打不开只说明这个公开接口不可用。",
                        "fix": "如果是密码页或应用拦截，确认你是否真的想对未登录请求隐藏目录。Shopify Catalog 的资格要在后台看，不能从这里推断。",
                        "heuristic": False,
                        "page_url": origin + "/products.json?limit=10",
                    }
                )
            else:
                sample = endpoints[0]["sample"] or {}
                notes.append({"kind": "shopify", "text": f"/products.json 返回 {sample.get('count', 0)} 个商品（本次 limit=10）。第一个：{sample.get('title') or '无标题'}。"})
                if sample.get("count") and not sample.get("has_sku"):
                    extra_issues.append(
                        {
                            "id": "platform.products_json_sku",
                            "severity": "low",
                            "category": "structured_data",
                            "title": "抽样的 products.json 变体没有 sku",
                            "evidence": f"第一个商品 {sample.get('title')} 的变体 sku 为空。抽样范围是本次返回的 {sample.get('count')} 个商品。",
                            "why": "公开 JSON 里的 sku 常被用来和页面、feed 对齐。",
                            "fix": "在 Shopify 变体上填写 SKU。",
                            "heuristic": False,
                            "page_url": origin + "/products.json?limit=10",
                        }
                    )
    else:
        platform_name = _platform_name(signals)
        product_pages = [page for page in pages if page["is_product"]]
        notes.append({"kind": "fetch", "text": "主页面没有成功返回，已跳过 sitemap 和附加端点请求，避免重复触发限流。"})

    if seed["readable"] and not product_pages:
        notes.append({"kind": "page", "text": "这个页面看起来不像商品详情页，缺少 Product 标记不一定说明站点有问题。"})

    matched: dict[str, dict] = {}
    sitemap_notes = []
    sitemap_found = False
    truncated = False
    scanned = 0
    sitemap_incomplete = False
    if not skip_secondary:
        queue = list(robots_file.sitemaps)
        if not queue:
            queue = [origin + "/sitemap.xml"]
        seen_maps: set[str] = set()
        fetched_maps = 0
        while queue and fetched_maps < SITEMAP_DOCS and budget["left"] > 0:
            sitemap_url = queue.pop(0)
            if sitemap_url in seen_maps:
                continue
            seen_maps.add(sitemap_url)
            result = grab(sitemap_url, BROWSER_UA, "sitemap")
            fetched_maps += 1
            parsed = _parse_sitemap(result.text, result.final_url or sitemap_url) if result.status == 200 else None
            if not parsed:
                sitemap_notes.append(f"{sitemap_url} → HTTP {result.status or result.error}")
                continue
            sitemap_found = True
            if parsed["kind"] == "index":
                sitemap_notes.append(f"{sitemap_url} 是索引，含 {len(parsed['children'])} 个子地址")
                # Prioritize product sitemaps before blog/page shards when only a slice is fetched.
                prioritized = sorted(parsed["children"], key=lambda item: (0 if "product" in item.lower() else 1))
                for child in prioritized:
                    if child not in seen_maps:
                        queue.append(child)
            else:
                scanned += len(parsed["locs"])
                truncated = truncated or parsed["truncated"]
                sitemap_notes.append(f"{sitemap_url} 是 urlset，读到 {len(parsed['locs'])} 个 URL")
                for loc in parsed["locs"]:
                    matched[hostpath(loc["loc"])] = {"lastmod": loc.get("lastmod"), "sitemap": sitemap_url, "loc": loc["loc"]}
        sitemap_incomplete = bool(truncated or any(item not in seen_maps for item in queue))

    readable_products = [page for page in pages if page["readable"] and page["is_product"]]
    if readable_products:
        score_pages = readable_products
    elif any(page["readable"] for page in pages):
        score_pages = [page for page in pages if page["readable"]]
    else:
        score_pages = pages[:1]
    target_urls = [page["final_url"] for page in (product_pages or score_pages)]

    robots_entries = []
    for bot in bots:
        path_rows = []
        for target in target_urls:
            if unreachable_rule:
                allowed, rule = False, unreachable_rule
            elif robots_file.parseable:
                allowed, rule = allowed_for(robots_file, bot["robots_token"], target)
            else:
                allowed, rule = None, robots_file.error
            path_rows.append({"url": target, "allowed": allowed, "rule": rule})
        robots_entries.append(
            {
                "id": bot["id"],
                "operator": bot["operator"],
                "token": bot["robots_token"],
                "purpose": bot["purpose"],
                "affects_score": bot["affects_score"],
                "verified": bot["verified"],
                "respects_robots": bot["respects_robots"],
                "docs_url": bot["docs_url"],
                "paths": path_rows,
            }
        )
    for entry in robots_entries:
        if entry["affects_score"] or unreachable_rule:
            continue
        blocked = [row for row in entry["paths"] if row["allowed"] is False]
        if not blocked:
            continue
        if entry["token"] == "Google-Extended":
            text = "Google-Extended 被 Disallow。Google 文档说它没有单独的 HTTP UA，也不影响 Google Search 收录，更不控制 AI Overviews / AI Mode 的接地（那一项在 Search Console）。本次不因此扣分。"
        elif entry["token"] == "GPTBot":
            text = "GPTBot 被 Disallow。OpenAI 文档说这表示不用于训练基础模型，和 ChatGPT 搜索是否收录是分开的（搜索看 OAI-SearchBot）。本次不因此扣分。"
        else:
            text = f"{entry['token']} 被 Disallow。这是训练类或未计入分数的 token，本次不因此扣分。"
        notes.append({"kind": "robots", "text": text + " 路径: " + blocked[0]["url"]})

    probe = None
    if probe_ua:
        results = []
        for bot in bots:
            if not bot.get("http_probe"):
                continue
            if budget["left"] <= 0:
                notes.append({"kind": "probe", "text": "请求上限已到，后面的 UA 没有探测。"})
                break
            result = grab(seed["final_url"], bot["example_ua"], f"probe:{bot['id']}", timeout=8)
            results.append(
                {
                    "id": bot["id"],
                    "operator": bot["operator"],
                    "verified": bot["verified"],
                    "affects_score": bool(bot["affects_score"]),
                    "purpose": bot["purpose"],
                    "ua": bot["example_ua"],
                    "example_ua_official": bot["example_ua_official"],
                    "status": result.status,
                    "bytes": len(result.text or ""),
                    "challenge": _is_challenge(result),
                    "title": _title_of(result.text),
                    "error": result.error,
                    "elapsed_ms": result.elapsed_ms,
                    "final_url": result.final_url,
                }
            )
        probe = {
            "disclaimer": PROBE_DISCLAIMER,
            "url": seed["final_url"],
            "baseline": {
                "status": seed["status"],
                "title": seed.get("title"),
                "challenge": seed["challenge"],
                "elapsed_ms": seed["elapsed_ms"],
            },
            "results": results,
        }

    if seed.get("truncated") or any(page.get("truncated") for page in pages):
        notes.append({"kind": "fetch", "text": "至少有一个 HTML 响应超过了体积上限，被截断后才解析。证据只覆盖截断前的内容。"})

    ctx = {
        "score_pages": score_pages,
        "robots": {
            "url": origin + "/robots.txt",
            "status": robots_result.status,
            "state": rstate,
            "parseable": bool(robots_file.parseable),
            "error": robots_file.error,
            "sitemaps": robots_file.sitemaps,
            "entries": robots_entries,
        },
        "discovery": {
            "target_urls": target_urls,
            "matched": matched,
            "sitemap_found": sitemap_found,
            "sitemap_evidence": "；".join(sitemap_notes) if sitemap_notes else "没有抓到可解析的 sitemap",
            "sitemap_url": (robots_file.sitemaps or [origin + "/sitemap.xml"])[0],
            "truncated": truncated,
            "incomplete": sitemap_incomplete,
            "skipped": skip_secondary,
            "urls_scanned": scanned,
            "llms_txt": {"url": origin + "/llms.txt", "status": llms_status, "excerpt": llms_excerpt, "error": llms_error},
        },
        "probe": probe,
        "notes": notes,
    }
    scored = evaluate(ctx)
    scored["issues"] = _dedupe(scored["issues"] + extra_issues)
    limitations = [
        DISCLAIMER,
        "没有执行无头浏览器，也没有运行页面里的 JavaScript。",
        "分数只根据这次抓到并解析出的内容计算。",
        "Shopify Catalog 是否开通，不能从店面 HTML 看出来。",
        "厂商小节只引用已核对的官方文档。Feed 文件和结账 API 没有在这次商品页审计里调用。",
        f"sitemap 本次最多抓取 {SITEMAP_DOCS} 个文件，扫描到 {scanned} 个 URL。" + (" 结果被截断。" if sitemap_incomplete else ""),
    ]
    if probe_ua:
        limitations.append(PROBE_DISCLAIMER)
    else:
        limitations.append("这次没有用 AI UA 重新请求页面。robots.txt 规则不等于 WAF 是否放行。")
    elapsed_ms = int((datetime.now(timezone.utc) - started).total_seconds() * 1000)
    public_pages = [_public_page(page) for page in pages]
    return {
        "product": "EyeLevel",
        "version": __version__,
        "layer": "audit",
        "audited_at": started.isoformat(),
        "input_url": url,
        "normalized_url": url,
        "probe_ua": probe_ua,
        "disclaimer": DISCLAIMER,
        "limitations": limitations,
        "elapsed_ms": elapsed_ms,
        "platform": {"name": platform_name, "signals": _unique(signals), "endpoints": endpoints, "ucp": ucp},
        "scores": {
            "overall": scored["overall"],
            "formula": scored["formula"],
            "weights": {"access": 0.20, "rendering": 0.15, "structured_data": 0.30, "consistency": 0.15, "discovery": 0.10, "content": 0.10},
            "categories": scored["categories"],
        },
        "issues": scored["issues"],
        "notes": scored["notes"],
        "suggested_jsonld": scored["suggested_jsonld"],
        "robots": ctx["robots"],
        "discovery": {
            "sitemaps_fetched": sitemap_notes,
            "urls_scanned": scanned,
            "truncated": truncated,
            "incomplete": sitemap_incomplete,
            "skipped": skip_secondary,
            "sitemap_found": sitemap_found,
            "matches": [
                {"url": target, "lastmod": (matched.get(hostpath(target)) or {}).get("lastmod"), "sitemap": (matched.get(hostpath(target)) or {}).get("sitemap")}
                for target in target_urls
                if hostpath(target) in matched
            ],
            "llms_txt": ctx["discovery"]["llms_txt"],
        },
        "probe": probe,
        "pages": public_pages,
        "fetches": fetches,
        "page_count": len(pages),
        "product_page_count": len(product_pages),
        "vendors": build_vendors(_vendor_snapshot(score_pages[0] if score_pages else {}, ctx, ucp, ucp_status)),
    }


def _vendor_snapshot(page: dict, ctx: dict, ucp: dict | None, ucp_status: int | None) -> dict:
    facts = page.get("facts") or {}
    products = facts.get("products") or []
    offers = flatten_offers(products)
    real = [offer for offer in offers if offer.get("type") != "AggregateOffer"]
    priced = [offer for offer in real if offer.get("price")]
    robots = {}
    for entry in (ctx.get("robots") or {}).get("entries") or []:
        paths = entry.get("paths") or []
        first = paths[0] if paths else {}
        robots[entry.get("token")] = {"allowed": first.get("allowed"), "rule": first.get("rule")}
    return {
        "url": page.get("final_url") or page.get("requested_url"),
        "name": first_present(products, "name") or facts.get("h1") or facts.get("title"),
        "description": first_present(products, "description") or facts.get("meta_description"),
        "brand": first_present(products, "brand"),
        "image": bool(first_present(products, "images")),
        "sku": first_present(products, "sku") or next((offer.get("sku") for offer in offers if offer.get("sku")), None),
        "gtin": first_present(products, "gtin") or next((offer.get("gtin") for offer in offers if offer.get("gtin")), None),
        "mpn": first_present(products, "mpn"),
        "price": (priced[0].get("price") if priced else None),
        "currency": next((offer.get("price_currency") for offer in priced if offer.get("price_currency")), None),
        "availability": next((offer.get("availability") for offer in real if offer.get("availability")), None),
        "condition": first_present(products, "item_condition") or next((offer.get("item_condition") for offer in real if offer.get("item_condition")), None),
        "shipping": any(offer.get("shipping") for offer in offers),
        "returns": any(offer.get("returns") for offer in offers),
        "offer": bool(real),
        "robots": robots,
        "robots_parseable": bool((ctx.get("robots") or {}).get("parseable")),
        "robots_state": (ctx.get("robots") or {}).get("state"),
        "robots_error": (ctx.get("robots") or {}).get("error"),
        "page_state": page.get("state") or ("ok" if page.get("readable") else "unreadable"),
        "page_status": page.get("status"),
        "ucp": ucp,
        "ucp_status": ucp_status,
    }


def _public_page(page: dict) -> dict:
    facts = page.get("facts") or {}
    products = facts.get("products") or []
    return {
        "requested_url": page["requested_url"],
        "final_url": page["final_url"],
        "status": page["status"],
        "elapsed_ms": page["elapsed_ms"],
        "content_type": page.get("content_type"),
        "redirects": page.get("redirects") or [],
        "challenge": page["challenge"],
        "readable": page["readable"],
        "state": page.get("state"),
        "is_product": page["is_product"],
        "truncated": page.get("truncated"),
        "error": page.get("error"),
        "title": page.get("title"),
        "h1": facts.get("h1"),
        "canonical": facts.get("canonical"),
        "visible_text_len": facts.get("visible_text_len"),
        "syntaxes": facts.get("syntaxes") or [],
        "product_names": [product.get("name") for product in products if product.get("name")][:3],
        "shopify_prices": page.get("shopify_prices") or [],
        "shopify_json_status": page.get("shopify_json_status"),
    }


def _dedupe(issues: list[dict]) -> list[dict]:
    rank = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    issues = sorted(issues, key=lambda item: (rank.get(item.get("severity"), 9), item.get("id") or ""))
    out = []
    seen = set()
    for issue in issues:
        key = (issue.get("id"), issue.get("page_url"), issue.get("title"))
        if key in seen:
            continue
        seen.add(key)
        out.append(issue)
    return out


def _unique(values: list[str]) -> list[str]:
    out = []
    for value in values:
        if value not in out:
            out.append(value)
    return out


def _platform_name(signals: list[str]) -> str:
    if "shopify" in signals or "products.json" in signals:
        return "shopify"
    for name in ("woocommerce", "magento", "bigcommerce", "squarespace"):
        if name in signals:
            return name
    return "unknown"


def _shopify_catalog(result: FetchResult):
    if result.status != 200 or not result.text:
        return None
    try:
        data = json.loads(result.text)
    except json.JSONDecodeError:
        return None
    products = data.get("products") if isinstance(data, dict) else None
    if not isinstance(products, list):
        return None
    return products


def _catalog_sample(products) -> dict | None:
    if not products:
        return {"count": 0}
    first = products[0]
    variants = first.get("variants") or []
    return {
        "count": len(products),
        "title": first.get("title"),
        "handle": first.get("handle"),
        "vendor": first.get("vendor"),
        "variant_count": len(variants) if isinstance(variants, list) else 0,
        "has_price": any(isinstance(variant, dict) and variant.get("price") for variant in variants),
        "has_sku": any(isinstance(variant, dict) and variant.get("sku") for variant in variants),
        "has_available": any(isinstance(variant, dict) and "available" in variant for variant in variants),
        "has_image": bool(first.get("images")),
    }


def _handle(url: str) -> str | None:
    match = re.search(r"/products/([^/?#]+)", urlsplit(url).path)
    if not match:
        return None
    handle = match.group(1)
    if handle.endswith(".json"):
        return None
    return handle


def _shopify_prices(result: FetchResult) -> list[str]:
    if result.status != 200 or not result.text:
        return []
    try:
        data = json.loads(result.text)
    except json.JSONDecodeError:
        return []
    product = data.get("product") if isinstance(data, dict) else None
    if not isinstance(product, dict):
        return []
    prices = []
    for variant in product.get("variants") or []:
        if isinstance(variant, dict) and variant.get("price") is not None:
            prices.append(str(variant["price"]))
    return prices


def _parse_ucp(result: FetchResult) -> dict | None:
    if result.status != 200 or not result.text:
        return None
    try:
        data = json.loads(result.text)
    except json.JSONDecodeError:
        return None
    ucp = data.get("ucp") if isinstance(data, dict) else None
    if not isinstance(ucp, dict):
        return None
    services = list((ucp.get("services") or {}).keys()) if isinstance(ucp.get("services"), dict) else []
    return {"url": result.final_url, "status": result.status, "version": ucp.get("version"), "services": services}
