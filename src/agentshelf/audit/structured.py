"""Parse Product / ProductGroup data from JSON-LD, Microdata, and RDFa."""

from __future__ import annotations

import json
from typing import Any

from bs4 import BeautifulSoup

PRODUCT_TYPES = {"Product", "ProductGroup", "IndividualProduct", "ProductModel"}
OFFER_TYPES = {"Offer", "AggregateOffer"}
GTIN_KEYS = ("gtin", "gtin8", "gtin12", "gtin13", "gtin14", "isbn")
STRIKETHROUGH = {"striketroughprice", "strikethroughprice", "listprice"}


def _local_type(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, list):
        values = [item for item in value if isinstance(item, str)]
    else:
        return []
    out = []
    for item in values:
        out.append(item.split("/")[-1].split(":")[-1])
    return out


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        cleaned = " ".join(value.split())
        return cleaned or None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, dict):
        for key in ("name", "url", "@id"):
            if value.get(key):
                return _text(value.get(key))
    return None


def _image_urls(value: Any) -> list[str]:
    urls: list[str] = []
    for item in _as_list(value):
        if isinstance(item, str) and item.strip():
            urls.append(item.strip())
        elif isinstance(item, dict):
            url = item.get("url") or item.get("contentUrl")
            if isinstance(url, str) and url.strip():
                urls.append(url.strip())
    return urls


def _brand(value: Any) -> str | None:
    if isinstance(value, list):
        for item in value:
            found = _brand(item)
            if found:
                return found
        return None
    return _text(value)


def _price_type(node: dict) -> str:
    raw = node.get("priceType")
    text = (_text(raw) or "").lower().replace("https://schema.org/", "")
    if text in STRIKETHROUGH:
        return "strikethrough"
    return "active"


def _gtin(node: dict) -> str | None:
    for key, value in node.items():
        if str(key).lower() in GTIN_KEYS:
            found = _text(value)
            if found:
                return found
    return None


def _offer_from(node: dict) -> dict | None:
    types = _local_type(node.get("@type"))
    if not any(item in OFFER_TYPES or item == "UnitPriceSpecification" for item in types) and "price" not in node and "lowPrice" not in node:
        return None
    specs = []
    for spec in _as_list(node.get("priceSpecification")):
        if isinstance(spec, dict):
            specs.append(spec)
    active_price = None
    currency = _text(node.get("priceCurrency"))
    price_kind = "active"
    if node.get("price") is not None and _price_type(node) == "active":
        active_price = _text(node.get("price"))
    elif node.get("lowPrice") is not None:
        active_price = _text(node.get("lowPrice"))
        price_kind = "aggregate"
    for spec in specs:
        if _price_type(spec) != "active":
            price_kind = "strikethrough_present"
            continue
        if active_price is None:
            active_price = _text(spec.get("price"))
        if currency is None:
            currency = _text(spec.get("priceCurrency"))
    only_strike = active_price is None and any(_price_type(spec) == "strikethrough" or _price_type(node) == "strikethrough" for spec in specs + [node])
    return {
        "type": types[0] if types else "Offer",
        "price": active_price,
        "price_kind": "strikethrough_only" if only_strike and active_price is None else price_kind,
        "price_currency": currency,
        "availability": _text(node.get("availability")),
        "item_condition": _text(node.get("itemCondition")),
        "sku": _text(node.get("sku")),
        "gtin": _gtin(node),
        "shipping": bool(node.get("shippingDetails")),
        "returns": bool(node.get("hasMerchantReturnPolicy") or node.get("returnPolicy")),
        "url": _text(node.get("url")),
    }


def _product_from(node: dict, syntax: str) -> dict | None:
    types = _local_type(node.get("@type"))
    if not any(item in PRODUCT_TYPES for item in types):
        return None
    offers = []
    for item in _as_list(node.get("offers")):
        if isinstance(item, dict):
            parsed = _offer_from(item)
            if parsed:
                offers.append(parsed)
    variants = []
    # schema.org puts purchasable variants on hasVariant or on Product.model (ProductModel).
    for key in ("hasVariant", "model"):
        for item in _as_list(node.get(key)):
            if isinstance(item, dict):
                child = _product_from(item, syntax)
                if child:
                    variants.append(child)
    varies = [_text(item) for item in _as_list(node.get("variesBy"))]
    varies = [item for item in varies if item]
    snippet = json.dumps(node, ensure_ascii=False)[:700]
    return {
        "syntax": syntax,
        "types": types,
        "name": _text(node.get("name")),
        "description": _text(node.get("description")),
        "images": _image_urls(node.get("image")),
        "brand": _brand(node.get("brand")),
        "sku": _text(node.get("sku")),
        "gtin": _gtin(node),
        "mpn": _text(node.get("mpn")),
        "color": _text(node.get("color")),
        "size": _text(node.get("size")),
        "material": _text(node.get("material")),
        "item_condition": _text(node.get("itemCondition")),
        "offers": offers,
        "rating": bool(node.get("aggregateRating")),
        "review": bool(node.get("review")),
        "has_variant": bool(variants) or "ProductGroup" in types,
        "varies_by": varies,
        "variants": variants,
        "snippet": snippet,
    }


def _walk_jsonld(data: Any):
    if isinstance(data, list):
        for item in data:
            yield from _walk_jsonld(item)
        return
    if not isinstance(data, dict):
        return
    graph = data.get("@graph")
    if graph is not None:
        yield from _walk_jsonld(graph)
    if data.get("@type"):
        yield data


def parse_jsonld(html: str) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(html, "lxml")
    products: list[dict] = []
    errors: list[str] = []
    for script in soup.find_all("script"):
        kind = (script.get("type") or "").lower().split(";", 1)[0].strip()
        if kind != "application/ld+json":
            continue
        raw = script.string or script.get_text() or ""
        raw = raw.strip()
        if not raw:
            errors.append("空的 application/ld+json")
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"JSON-LD 无法解析: {exc.msg} (位置 {exc.pos})")
            continue
        for node in _walk_jsonld(data):
            product = _product_from(node, "json-ld")
            if product:
                products.append(product)
    return products, errors


def _item_value(tag) -> str | None:
    if tag.name == "meta" or tag.has_attr("content"):
        return _text(tag.get("content"))
    if tag.name == "time" and tag.get("datetime"):
        return _text(tag.get("datetime"))
    if tag.name in {"a", "link"} and tag.get("href"):
        return _text(tag.get("href"))
    if tag.name in {"img", "audio", "video", "source"} and tag.get("src"):
        return _text(tag.get("src"))
    if tag.name in {"input", "select", "textarea"} and tag.get("value"):
        return _text(tag.get("value"))
    return _text(tag.get_text(" ", strip=True))


def _micro_item(tag, syntax: str) -> dict:
    props: dict[str, list] = {}
    for child in tag.find_all(attrs={"itemprop": True}):
        nearest = child.find_parent(attrs={"itemscope": True})
        if nearest != tag:
            continue
        name = child.get("itemprop")
        if child.has_attr("itemscope"):
            value = _micro_item(child, syntax)
        else:
            value = _item_value(child)
        props.setdefault(name, []).append(value)
    types = []
    raw_type = tag.get("itemtype") or ""
    if raw_type:
        types = _local_type(raw_type.split())
    node: dict[str, Any] = {"@type": types}
    for key, values in props.items():
        cleaned = []
        for value in values:
            if isinstance(value, dict):
                cleaned.append(value)
            elif value is not None:
                cleaned.append(value)
        if not cleaned:
            continue
        node[key] = cleaned if len(cleaned) > 1 else cleaned[0]
    return node


def parse_microdata(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    products = []
    for tag in soup.find_all(attrs={"itemscope": True}):
        if tag.find_parent(attrs={"itemscope": True}):
            continue
        node = _micro_item(tag, "microdata")
        product = _product_from(node, "microdata")
        if product:
            products.append(product)
    return products


def _rdfa_item(tag) -> dict:
    props: dict[str, list] = {}
    for child in tag.find_all(attrs={"property": True}):
        nearest = child.find_parent(attrs={"typeof": True})
        if nearest != tag:
            continue
        name = (child.get("property") or "").split(":")[-1].split("/")[-1]
        if child.has_attr("typeof"):
            value = _rdfa_item(child)
        elif child.get("content"):
            value = _text(child.get("content"))
        elif child.name in {"a", "link"} and child.get("href"):
            value = _text(child.get("href"))
        else:
            value = _text(child.get_text(" ", strip=True))
        props.setdefault(name, []).append(value)
    types = _local_type((tag.get("typeof") or "").split())
    node: dict[str, Any] = {"@type": types}
    for key, values in props.items():
        cleaned = [value for value in values if value is not None]
        if cleaned:
            node[key] = cleaned if len(cleaned) > 1 else cleaned[0]
    return node


def parse_rdfa(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    products = []
    for tag in soup.find_all(attrs={"typeof": True}):
        if tag.find_parent(attrs={"typeof": True}):
            continue
        node = _rdfa_item(tag)
        product = _product_from(node, "rdfa")
        if product:
            products.append(product)
    return products


def parse_structured(html: str) -> dict:
    jsonld, errors = parse_jsonld(html)
    micro = parse_microdata(html)
    rdfa = parse_rdfa(html)
    products = jsonld + micro + rdfa
    syntaxes = []
    for product in products:
        if product["syntax"] not in syntaxes:
            syntaxes.append(product["syntax"])
    return {"products": products, "jsonld_errors": errors, "syntaxes": syntaxes}


def flatten_offers(products: list[dict]) -> list[dict]:
    offers: list[dict] = []

    def walk(product: dict) -> None:
        offers.extend(product.get("offers") or [])
        for variant in product.get("variants") or []:
            walk(variant)

    for product in products:
        walk(product)
    return offers


def first_present(products: list[dict], key: str):
    def walk(product: dict):
        value = product.get(key)
        if value:
            return value
        for variant in product.get("variants") or []:
            found = walk(variant)
            if found:
                return found
        for offer in product.get("offers") or []:
            if key in offer and offer.get(key):
                return offer.get(key)
        return None

    for product in products:
        found = walk(product)
        if found:
            return found
    return None
