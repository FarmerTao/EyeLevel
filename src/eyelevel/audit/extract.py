"""Facts taken from raw HTML. Nothing here executes JavaScript."""

from __future__ import annotations

import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from eyelevel.audit.structured import parse_structured

PRICE_RE = re.compile(
    r"(?P<cur>USD|EUR|GBP|CNY|US\$|\$|€|£|¥)\s*(?P<num>\d{1,6}(?:[.,]\d{3})*(?:[.,]\d{2})?)"
    r"|(?P<num2>\d{1,6}(?:[.,]\d{3})*(?:[.,]\d{2})?)\s*(?P<cur2>USD|EUR|GBP|CNY)",
    re.I,
)
COMPAT_RE = re.compile(
    r"iphone|ipad|galaxy|pixel|magsafe|usb-c|usb c|lightning|airpods|samsung|华为|小米|型号",
    re.I,
)
ACCESSORY_RE = re.compile(
    r"case|cable|charger|adapter|mount|protector|power bank|earbuds|headphone|screen protector|"
    r"壳|充电|数据线|贴膜|支架|保护膜|耳机",
    re.I,
)
SPEC_RE = re.compile(r"specifications?|tech specs?|details|规格|参数", re.I)
FAQ_RE = re.compile(r"\bfaq\b|frequently asked|常见问题|問與答", re.I)
POLICY_RE = re.compile(r"refund|return|shipping|policies/", re.I)
AVAIL_OUT = ("outofstock", "out of stock", "sold out", "soldout", "discontinued", "缺货", "售罄", "无货", "unavailable")
AVAIL_IN = ("instock", "in stock", "preorder", "pre-order", "limited availability", "有货", "现货", "可购买")


def availability_bucket(value: str | None) -> str | None:
    if not value:
        return None
    low = value.lower()
    if any(token in low for token in AVAIL_OUT):
        return "out"
    if any(token in low for token in AVAIL_IN):
        return "in"
    return None


def parse_amount(raw: str | None) -> str | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    text = text.replace(" ", "")
    for symbol in ("$", "€", "£", "¥", "US$", "USD", "EUR", "GBP", "CNY"):
        text = text.replace(symbol, "")
    if text.count(",") and text.count("."):
        text = text.replace(",", "")
    elif text.count(",") == 1 and len(text.split(",")[-1]) == 2:
        text = text.replace(",", ".")
    else:
        text = text.replace(",", "")
    if not re.fullmatch(r"\d+(\.\d+)?", text):
        return None
    if text.startswith("."):
        return None
    return text


def _meta(soup: BeautifulSoup, *, prop: str | None = None, name: str | None = None) -> str | None:
    if prop:
        tag = soup.find("meta", attrs={"property": prop})
    else:
        tag = soup.find("meta", attrs={"name": name})
    if tag and tag.get("content"):
        return " ".join(str(tag["content"]).split())
    return None


def _visible_text(soup: BeautifulSoup) -> str:
    for tag in soup.find_all(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text)


def _prices_from_text(text: str, source: str, limit: int = 6) -> list[dict]:
    found = []
    for match in PRICE_RE.finditer(text or ""):
        number = match.group("num") or match.group("num2")
        currency = match.group("cur") or match.group("cur2")
        amount = parse_amount(number)
        if not amount:
            continue
        found.append({"source": source, "value": amount, "currency": (currency or "").upper().replace("US$", "USD"), "raw": match.group(0)})
        if len(found) >= limit:
            break
    return found


def _embedded_products(soup: BeautifulSoup) -> list[dict]:
    products = []
    for script in soup.find_all("script"):
        kind = (script.get("type") or "").lower()
        if kind == "application/ld+json":
            continue
        raw = script.string or ""
        raw = raw.strip()
        if not raw or len(raw) > 500_000 or raw[0] not in "{[":
            continue
        if "variants" not in raw or "title" not in raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        candidates = data if isinstance(data, list) else [data]
        if isinstance(data, dict) and isinstance(data.get("product"), dict):
            candidates.append(data["product"])
        for candidate in candidates:
            if not isinstance(candidate, dict) or "variants" not in candidate:
                continue
            variants = []
            for variant in candidate.get("variants") or []:
                if not isinstance(variant, dict):
                    continue
                variants.append(
                    {
                        "price": parse_amount(str(variant.get("price"))) if variant.get("price") is not None else None,
                        "sku": variant.get("sku") or None,
                        "available": variant.get("available") if isinstance(variant.get("available"), bool) else None,
                    }
                )
            options = candidate.get("options") or []
            option_values = 0
            if isinstance(options, list):
                for option in options:
                    if isinstance(option, dict):
                        values = option.get("values") or []
                        if isinstance(values, list):
                            option_values = max(option_values, len(values))
            products.append(
                {
                    "title": candidate.get("title"),
                    "handle": candidate.get("handle"),
                    "vendor": candidate.get("vendor"),
                    "variants": variants[:30],
                    "option_count": option_values,
                }
            )
            break
    return products[:3]


def _platform_signals(html: str, headers: dict, soup: BeautifulSoup) -> list[str]:
    signals = []
    low = html.lower()
    header_blob = " ".join(f"{key}:{value}" for key, value in headers.items()).lower()
    if "cdn.shopify.com" in low or "cdn/shop/" in low or "myshopify.com" in low or "shopify.shop" in low or "x-shopid" in header_blob or "x-sorting-hat-shopid" in header_blob:
        signals.append("shopify")
    generator = ""
    gen = soup.find("meta", attrs={"name": "generator"})
    if gen and gen.get("content"):
        generator = str(gen["content"])
    if "woocommerce" in low or "woocommerce" in generator.lower():
        signals.append("woocommerce")
    if "magento" in low or "x-magento" in header_blob or "mage-cache" in low:
        signals.append("magento")
    if "bigcommerce" in low or "cdn.bigcommerce.com" in low:
        signals.append("bigcommerce")
    if "squarespace" in low:
        signals.append("squarespace")
    return signals


SCORED_META_BOTS = {
    "robots",
    "googlebot",
    "storebot-google",
    "bingbot",
    "oai-searchbot",
    "chatgpt-user",
    "perplexitybot",
    "perplexity-user",
    "claude-searchbot",
    "claude-user",
    "amzn-searchbot",
    "amzn-user",
}
TRAINING_META_BOTS = {
    "gptbot",
    "google-extended",
    "claudebot",
    "amazonbot",
    "applebot-extended",
    "ccbot",
    "meta-externalagent",
}


def analyze_html(html: str, headers: dict | None = None, page_url: str = "") -> dict:
    headers = {key.lower(): value for key, value in (headers or {}).items()}
    soup = BeautifulSoup(html or "", "lxml")
    noscript = " ".join(tag.get_text(" ", strip=True) for tag in soup.find_all("noscript"))
    title_tag = soup.find("title")
    title = " ".join(title_tag.get_text(" ", strip=True).split()) if title_tag else None
    h1_tag = soup.find("h1")
    h1 = " ".join(h1_tag.get_text(" ", strip=True).split()) if h1_tag else None
    canonical_tag = soup.find("link", rel=lambda value: value and "canonical" in (value if isinstance(value, list) else [value]))
    canonical = canonical_tag.get("href") if canonical_tag else None
    if canonical and page_url:
        canonical = urljoin(page_url, canonical)
    hreflang = []
    for tag in soup.find_all("link", rel=lambda value: value and "alternate" in (value if isinstance(value, list) else [value])):
        lang = tag.get("hreflang")
        href = tag.get("href")
        if lang and href:
            hreflang.append({"lang": lang, "href": urljoin(page_url, href) if page_url else href})
    html_tag = soup.find("html")
    html_lang = html_tag.get("lang") if html_tag else None
    meta_robots = []
    meta_robots_training = []
    for tag in soup.find_all("meta"):
        name = (tag.get("name") or "").strip().lower()
        if not tag.get("content"):
            continue
        if name in SCORED_META_BOTS:
            meta_robots.append(f"{name}: {tag.get('content')}")
        elif name in TRAINING_META_BOTS:
            meta_robots_training.append(f"{name}: {tag.get('content')}")
    meta_description = _meta(soup, name="description")
    og_title = _meta(soup, prop="og:title")
    og_description = _meta(soup, prop="og:description")
    app_root = bool(soup.find(id=re.compile(r"^(root|__next|app|__nuxt)$", re.I)))
    script_count = len(soup.find_all("script"))
    prices: list[dict] = []
    for prop, source in (
        ("product:price:amount", "meta product:price:amount"),
        ("og:price:amount", "meta og:price:amount"),
    ):
        amount = parse_amount(_meta(soup, prop=prop))
        if amount:
            currency = _meta(soup, prop=prop.replace("amount", "currency"))
            prices.append({"source": source, "value": amount, "currency": currency, "raw": amount})
    for tag in soup.find_all(attrs={"itemprop": "price"}):
        raw = tag.get("content") or tag.get_text(" ", strip=True)
        amount = parse_amount(raw)
        if amount:
            prices.append({"source": "itemprop price", "value": amount, "currency": None, "raw": str(raw)[:40]})
    for tag in soup.find_all(True, class_=re.compile(r"price", re.I)):
        if tag.find(class_=re.compile(r"price", re.I)) and tag.name not in {"span", "b", "strong"}:
            continue
        text = tag.get_text(" ", strip=True)
        if text and len(text) < 40:
            prices.extend(_prices_from_text(text, "class*=price", limit=2))
    availability = []
    for tag in soup.find_all(attrs={"itemprop": "availability"}):
        raw = tag.get("content") or tag.get("href") or tag.get_text(" ", strip=True)
        availability.append({"source": "itemprop availability", "value": str(raw)[:120], "bucket": availability_bucket(str(raw))})
    for prop in ("product:availability", "og:availability"):
        raw = _meta(soup, prop=prop)
        if raw:
            availability.append({"source": f"meta {prop}", "value": raw[:120], "bucket": availability_bucket(raw)})
    variant_controls = 0
    for select in soup.find_all("select"):
        name = " ".join(str(select.get("name") or "") + str(select.get("id") or "")).lower()
        options = [opt.get_text(" ", strip=True) for opt in select.find_all("option")]
        real = [opt for opt in options if opt and opt.lower() not in {"title", "default title"}]
        if "option" in name or "variant" in name or len(real) > 1:
            variant_controls = max(variant_controls, len(real))
    policy_links = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if POLICY_RE.search(href):
            policy_links.append(urljoin(page_url, href) if page_url else href)
    headings = " ".join(tag.get_text(" ", strip=True) for tag in soup.find_all(["h2", "h3", "h4"]))
    spec_heading = bool(SPEC_RE.search(headings) or soup.find("table") or soup.find("dl"))
    faq = bool(FAQ_RE.search(headings) or "FAQPage" in (html or ""))
    platform_signals = _platform_signals(html or "", headers, soup)
    # Parse structured data and embedded product JSON before decomposing script tags for visible text.
    structured = parse_structured(html or "", soup=soup)
    embedded = _embedded_products(soup)
    for product in embedded:
        for variant in product["variants"]:
            if variant["available"] is True:
                availability.append({"source": "HTML 内嵌 JSON", "value": "available=true", "bucket": "in"})
                break
            if variant["available"] is False:
                availability.append({"source": "HTML 内嵌 JSON", "value": "available=false", "bucket": "out"})
                break
    visible = _visible_text(soup)
    main_tag = soup.find("main") or soup.find(attrs={"role": "main"})
    if main_tag is not None:
        main_text = re.sub(r"\s+", " ", main_tag.get_text(" ", strip=True))
    else:
        for chrome in soup.find_all(["header", "nav", "footer", "aside"]):
            chrome.decompose()
        main_text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    prices.extend(_prices_from_text(visible[:12000], "可见文本", limit=4))
    # Keep a stable, small set.
    deduped = []
    seen = set()
    for price in prices:
        key = (price["source"], price["value"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(price)
        if len(deduped) >= 8:
            break
    excerpt = visible[:500]
    strong_avail = []
    window = visible[:8000]
    for phrase in ("sold out", "out of stock", "in stock", "缺货", "售罄", "现货", "有货"):
        if phrase.lower() in window.lower():
            strong_avail.append({"source": "可见文本", "value": phrase, "bucket": availability_bucket(phrase)})
    if not strong_avail and re.search(r"add to cart|加入购物车", window, re.I):
        strong_avail.append({"source": "可见文本", "value": "add to cart", "bucket": "in"})
    availability.extend(strong_avail)
    blob = " ".join(filter(None, [title, h1, page_url, " ".join(p.get("name") or "" for p in structured["products"])]))
    return {
        "title": title,
        "h1": h1,
        "meta_description": meta_description,
        "og_title": og_title,
        "og_description": og_description,
        "canonical": canonical,
        "hreflang": hreflang[:20],
        "html_lang": html_lang,
        "meta_robots": meta_robots,
        "meta_robots_training": meta_robots_training,
        "visible_text_len": len(visible),
        "main_text_len": len(main_text),
        "visible_excerpt": excerpt,
        "noscript_text": noscript[:300],
        "app_root": app_root,
        "script_count": script_count,
        "prices": deduped,
        "availability": availability[:12],
        "variant_controls": variant_controls,
        "embedded_products": embedded,
        "spec_heading": spec_heading,
        "faq": faq,
        "policy_links": policy_links[:8],
        "platform_signals": platform_signals,
        "products": structured["products"],
        "jsonld_errors": structured["jsonld_errors"],
        "syntaxes": structured["syntaxes"],
        "compatibility_text": bool(COMPAT_RE.search(blob + " " + visible[:4000])),
        "accessory_like": bool(ACCESSORY_RE.search(blob)),
    }
