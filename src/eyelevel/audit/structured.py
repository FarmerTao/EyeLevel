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


def _collect_ids(data: Any, id_map: dict[str, dict]) -> None:
    if isinstance(data, list):
        for item in data:
            _collect_ids(item, id_map)
        return
    if not isinstance(data, dict):
        return
    node_id = data.get("@id")
    if isinstance(node_id, str) and node_id.strip():
        key = node_id.strip()
        existing = id_map.get(key)
        if existing is None or len(data) > len(existing):
            merged = dict(existing or {})
            for k, v in data.items():
                if v is not None:
                    merged[k] = v
            id_map[key] = merged
        else:
            for k, v in data.items():
                if k not in existing and v is not None:
                    existing[k] = v
    for value in data.values():
        if isinstance(value, (dict, list)):
            _collect_ids(value, id_map)


def _resolve_node(value: Any, id_map: dict[str, dict], seen: frozenset[str] = frozenset()) -> Any:
    if not isinstance(value, dict) or not id_map:
        return value
    node_id = value.get("@id")
    if not isinstance(node_id, str):
        return value
    key = node_id.strip()
    if not key or key in seen or key not in id_map:
        return value
    target = id_map[key]
    if target is value:
        return value
    merged = dict(target)
    merged.update(value)
    return merged


def _image_urls(value: Any, id_map: dict[str, dict] | None = None, seen: frozenset[str] = frozenset()) -> list[str]:
    urls: list[str] = []
    for item in _as_list(value):
        if isinstance(item, str) and item.strip():
            urls.append(item.strip())
        elif isinstance(item, dict):
            resolved = _resolve_node(item, id_map or {}, seen)
            url = resolved.get("url") or resolved.get("contentUrl")
            if isinstance(url, str) and url.strip():
                urls.append(url.strip())
    return urls


def _brand(value: Any, id_map: dict[str, dict] | None = None, seen: frozenset[str] = frozenset()) -> str | None:
    if isinstance(value, list):
        for item in value:
            found = _brand(item, id_map, seen)
            if found:
                return found
        return None
    if isinstance(value, dict):
        value = _resolve_node(value, id_map or {}, seen)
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


def _offer_from(node: dict, id_map: dict[str, dict] | None = None, seen: frozenset[str] = frozenset()) -> dict | None:
    id_map = id_map or {}
    node = _resolve_node(node, id_map, seen)
    node_id = node.get("@id")
    next_seen = seen | {node_id.strip()} if isinstance(node_id, str) and node_id.strip() else seen
    types = _local_type(node.get("@type"))
    if not any(item in OFFER_TYPES or item == "UnitPriceSpecification" for item in types) and "price" not in node and "lowPrice" not in node:
        return None
    specs = []
    for spec in _as_list(node.get("priceSpecification")):
        if isinstance(spec, dict):
            specs.append(_resolve_node(spec, id_map, next_seen))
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
    shipping = _resolve_node(node.get("shippingDetails"), id_map, next_seen) if isinstance(node.get("shippingDetails"), dict) else node.get("shippingDetails")
    returns_raw = node.get("hasMerchantReturnPolicy") or node.get("returnPolicy")
    returns = _resolve_node(returns_raw, id_map, next_seen) if isinstance(returns_raw, dict) else returns_raw
    return {
        "type": types[0] if types else "Offer",
        "price": active_price,
        "price_kind": "strikethrough_only" if only_strike and active_price is None else price_kind,
        "price_currency": currency,
        "availability": _text(node.get("availability")),
        "item_condition": _text(node.get("itemCondition")),
        "sku": _text(node.get("sku")),
        "gtin": _gtin(node),
        "shipping": bool(shipping),
        "returns": bool(returns),
        "url": _text(node.get("url")),
    }


def _product_from(
    node: dict,
    syntax: str,
    id_map: dict[str, dict] | None = None,
    seen: frozenset[str] = frozenset(),
) -> dict | None:
    id_map = id_map or {}
    node = _resolve_node(node, id_map, seen)
    node_id = node.get("@id")
    next_seen = seen | {node_id.strip()} if isinstance(node_id, str) and node_id.strip() else seen
    types = _local_type(node.get("@type"))
    if not any(item in PRODUCT_TYPES for item in types):
        return None
    offers = []
    for item in _as_list(node.get("offers")):
        if isinstance(item, dict):
            parsed = _offer_from(item, id_map, next_seen)
            if parsed:
                offers.append(parsed)
    variants = []
    # schema.org puts purchasable variants on hasVariant or on Product.model (ProductModel).
    for key in ("hasVariant", "model"):
        for item in _as_list(node.get(key)):
            if isinstance(item, dict):
                ref = item.get("@id")
                if isinstance(ref, str) and ref.strip() in next_seen:
                    continue
                child = _product_from(item, syntax, id_map, next_seen)
                if child:
                    variants.append(child)
    varies = [_text(item) for item in _as_list(node.get("variesBy"))]
    varies = [item for item in varies if item]
    snippet = json.dumps(node, ensure_ascii=False)[:700]
    rating_node = _resolve_node(node.get("aggregateRating"), id_map, next_seen) if isinstance(node.get("aggregateRating"), dict) else node.get("aggregateRating")
    review_node = _resolve_node(node.get("review"), id_map, next_seen) if isinstance(node.get("review"), dict) else node.get("review")
    return {
        "syntax": syntax,
        "types": types,
        "name": _text(node.get("name")),
        "description": _text(node.get("description")),
        "images": _image_urls(node.get("image"), id_map, next_seen),
        "brand": _brand(node.get("brand"), id_map, next_seen),
        "sku": _text(node.get("sku")),
        "gtin": _gtin(node),
        "mpn": _text(node.get("mpn")),
        "color": _text(node.get("color")),
        "size": _text(node.get("size")),
        "material": _text(node.get("material")),
        "item_condition": _text(node.get("itemCondition")),
        "offers": offers,
        "rating": bool(rating_node),
        "review": bool(review_node),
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


def parse_jsonld(html: str, soup: BeautifulSoup | None = None) -> tuple[list[dict], list[str]]:
    doc = soup if soup is not None else BeautifulSoup(html, "lxml")
    products: list[dict] = []
    errors: list[str] = []
    payloads: list[Any] = []
    id_map: dict[str, dict] = {}
    for script in doc.find_all("script"):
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
        payloads.append(data)
        _collect_ids(data, id_map)
    variant_ref_ids: set[str] = set()
    for data in payloads:
        for node in _walk_jsonld(data):
            types = _local_type(node.get("@type"))
            if not any(item in PRODUCT_TYPES for item in types):
                continue
            for key in ("hasVariant", "model"):
                for item in _as_list(node.get(key)):
                    if isinstance(item, dict) and isinstance(item.get("@id"), str) and item["@id"].strip():
                        variant_ref_ids.add(item["@id"].strip())
    seen_product_ids: set[str] = set()
    for data in payloads:
        for node in _walk_jsonld(data):
            types = _local_type(node.get("@type"))
            if not any(item in PRODUCT_TYPES for item in types):
                continue
            node_id = node.get("@id")
            if isinstance(node_id, str) and node_id.strip():
                key = node_id.strip()
                if key in seen_product_ids or key in variant_ref_ids:
                    continue
                seen_product_ids.add(key)
            product = _product_from(node, "json-ld", id_map)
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


def parse_microdata(html: str, soup: BeautifulSoup | None = None) -> list[dict]:
    doc = soup if soup is not None else BeautifulSoup(html, "lxml")
    products = []
    for tag in doc.find_all(attrs={"itemscope": True}):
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


def parse_rdfa(html: str, soup: BeautifulSoup | None = None) -> list[dict]:
    doc = soup if soup is not None else BeautifulSoup(html, "lxml")
    products = []
    for tag in doc.find_all(attrs={"typeof": True}):
        if tag.find_parent(attrs={"typeof": True}):
            continue
        node = _rdfa_item(tag)
        product = _product_from(node, "rdfa")
        if product:
            products.append(product)
    return products


def parse_structured(html: str, soup: BeautifulSoup | None = None) -> dict:
    doc = soup if soup is not None else BeautifulSoup(html, "lxml")
    jsonld, errors = parse_jsonld(html, soup=doc)
    micro = parse_microdata(html, soup=doc)
    rdfa = parse_rdfa(html, soup=doc)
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
