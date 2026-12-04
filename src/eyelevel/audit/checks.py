"""Turn fetched facts into scored checks and issues.

Points are a priority rubric. They are not a probability that any agent will
recommend the product.
"""

from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from urllib.parse import urlsplit

from eyelevel.audit.diagnosis import TRANSIENT_STATES
from eyelevel.audit.structured import first_present, flatten_offers

MERCHANT_DOC = "https://developers.google.com/search/docs/appearance/structured-data/merchant-listing"
WEIGHTS = {
    "access": 0.20,
    "rendering": 0.15,
    "structured_data": 0.30,
    "consistency": 0.15,
    "discovery": 0.10,
    "content": 0.10,
}
RUBRICS = {
    "access": "按本次 HTTP 状态、耗时、meta robots、X-Robots-Tag，以及购物/问答相关 robots token 是否允许该路径计分。训练类 token 只做记录，不因为商家拒绝训练而扣分。未开启 UA 探测时，不把现场拦截算进这一项。",
    "rendering": "只看原始 HTML，不执行 JavaScript。价格或库存若只出现在 JSON-LD 或内嵌 JSON 里，会如实注明，不会被当成浏览器里已经看见。",
    "structured_data": f"对照 Google merchant listing 文档里的 required / recommended 属性，检查原始 HTML 中的 Product / ProductGroup。文档：{MERCHANT_DOC} 。这不是 Google 的审核结果。",
    "consistency": "只比较这次实际解析到的结构化价格、可见价格、Open Graph 和 Shopify .json。对不上就记差异；缺一边就记为无法比对，不编造一致。",
    "discovery": "看 robots.txt、实际抓到的 sitemap 分片、canonical 和 hreflang。sitemap 没扫完时，不会把“未找到”说成“没有收录”。llms.txt 只做信息，不计分。",
    "content": "启发式。用标题长度、描述长度、规格、兼容信息和政策链接估计代理能不能对上购买意图。失败不等于页面不能被推荐。",
}
LABELS = {
    "access": "可访问性",
    "rendering": "原始 HTML",
    "structured_data": "结构化数据",
    "consistency": "一致性",
    "discovery": "可发现性",
    "content": "内容质量",
}
SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _check(**kwargs) -> dict:
    kwargs.setdefault("applicable", True)
    kwargs.setdefault("heuristic", False)
    kwargs.setdefault("issue_title", None)
    kwargs.setdefault("why", "")
    kwargs.setdefault("fix", "")
    kwargs.setdefault("severity", "medium")
    kwargs.setdefault("page_url", None)
    return kwargs


def _norm_title(value: str | None) -> str:
    text = re.sub(r"\s+", " ", value or "").strip().lower()
    if " | " in text:
        text = text.split(" | ", 1)[0].strip()
    return text


def _titles_align(left: str | None, right: str | None) -> bool | None:
    a, b = _norm_title(left), _norm_title(right)
    if not a or not b:
        return None
    if a in b or b in a:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.55


def _same_price(left: str, right: str) -> bool:
    try:
        a = float(left)
        b = float(right)
    except (TypeError, ValueError):
        return False
    if abs(a - b) < 0.011:
        return True
    # Only allow a 100x heuristic match when one side looks like integer cents (no decimal point)
    # and the other is a decimal currency amount, avoiding false matches like $10.00 vs $1000.00.
    left_int = "." not in str(left)
    right_int = "." not in str(right)
    if left_int != right_int and a and b:
        if left_int and abs(a - b * 100) < 0.2:
            return True
        if right_int and abs(b - a * 100) < 0.2:
            return True
    return False


def _price_set(values: list[str]) -> list[str]:
    out = []
    for value in values:
        if value and value not in out:
            out.append(value)
    return out


def _directives(values: list[str]) -> str:
    return "; ".join(values).lower()


def _fraction(have: int, total: int, points: float) -> float:
    if total <= 0:
        return 0
    return round(points * have / total, 2)


def checks_for_page(page: dict) -> list[dict]:
    url = page.get("final_url") or page.get("requested_url")
    facts = page.get("facts") or {}
    readable = bool(page.get("readable"))
    checks: list[dict] = []

    final_url = page.get("final_url") or ""
    https = final_url.startswith("https://")
    checks.append(
        _check(
            id="access.https",
            category="access",
            label="最终 URL 使用 HTTPS",
            max_points=10,
            earned=10 if https and page.get("status") else 0,
            evidence=final_url or page.get("error") or "没有最终 URL",
            severity="high",
            issue_title="最终 URL 不是 HTTPS",
            why="购物代理和浏览器都会把明文 HTTP 当成不完整的落地页，跳转或混合内容也会让抓取中断。",
            fix="让商品页和图片、canonical 都落在 HTTPS 上，并用 301 把 HTTP 收到 HTTPS。",
            page_url=url,
            # Without a response there is no final URL to judge.
            applicable=bool(final_url) and page.get("status") is not None,
        )
    )
    status = page.get("status")
    state = page.get("state")
    transient = state in TRANSIENT_STATES
    status_why = "不是 200 的落地页，代理通常拿不到商品正文。"
    status_fix = "保证商品 URL 直接返回 200。如果必须跳转，跳到最终的 HTTPS 商品页，不要停在 404、软 404 或挑战页。"
    if page.get("error"):
        status_earned, status_title = 0, "页面请求失败"
        status_sev = "high" if state == "network_error" else "critical"
        status_evidence = page["error"]
        if state == "network_error":
            status_why = "这次请求没有拿到响应。可能是对方服务器的问题，也可能只是这次网络不通；代理遇到同样的情况也拿不到页面。"
            status_fix = "稍后重新审计。如果仍然失败，检查服务器、DNS 和 CDN 是否对外正常。"
    elif status == 200:
        status_earned, status_sev, status_title = 20, "info", None
        status_evidence = "HTTP 200"
    elif status and 200 <= status < 300:
        status_earned, status_sev, status_title = 16, "low", f"HTTP 状态是 {status}"
        status_evidence = f"HTTP {status}"
    elif status == 429:
        status_earned, status_sev, status_title = 0, "high", "店铺对这次审计限流了：HTTP 429"
        status_evidence = "HTTP 429"
        status_why = "按差不多节奏抓取的代理也可能被拒绝。限流可能只是暂时的，所以这次的结果不能说明页面本身有问题。"
        status_fix = "稍后重新审计确认。如果经常出现，检查 WAF 或 CDN 的速率限制，给购物和问答爬虫的官方 IP 段留出额度。"
    elif status and status >= 500:
        status_earned, status_sev, status_title = 0, "high", f"服务器出错：HTTP {status}"
        status_evidence = f"HTTP {status}"
        status_why = "服务器出错时，代理拿不到商品页。如果只是偶发，这次的结果不能说明页面本身有问题。"
        status_fix = "稍后重新审计确认。如果仍然出错，查看服务器日志，确认商品页对普通请求和爬虫请求都返回 200。"
    else:
        status_earned, status_sev, status_title = 0, "critical", f"HTTP 状态是 {status}"
        status_evidence = f"HTTP {status}"
    checks.append(
        _check(
            id="access.status",
            category="access",
            label="HTTP 状态",
            max_points=20,
            earned=status_earned,
            evidence=status_evidence,
            severity=status_sev,
            issue_title=status_title,
            why=status_why,
            fix=status_fix,
            page_url=url,
        )
    )
    elapsed = int(page.get("elapsed_ms") or 0)
    if transient or (not readable and page.get("error")):
        time_earned = 0
    elif elapsed < 800:
        time_earned = 10
    elif elapsed < 2000:
        time_earned = 7
    elif elapsed < 5000:
        time_earned = 4
    else:
        time_earned = 0
    checks.append(
        _check(
            id="access.timing",
            category="access",
            label="响应时间",
            max_points=10,
            earned=time_earned,
            # A refused or failed request has no meaningful response time.
            applicable=not transient,
            evidence=f"{elapsed} ms" if not transient else f"{elapsed} ms。这次没有正常响应，不评价速度。",
            severity="low",
            issue_title="响应偏慢" if time_earned < 10 else None,
            why="代理抓取有超时。页面越慢，越容易在报价前被放弃。",
            fix="先把 TTFB 和 HTML 体积降下来，商品关键字段不要等第三方脚本。",
            page_url=url,
        )
    )
    challenge = bool(page.get("challenge"))
    checks.append(
        _check(
            id="access.challenge",
            category="access",
            label="浏览器 UA 未被挑战页拦住",
            max_points=15,
            earned=0 if challenge else 15,
            evidence="响应像 Cloudflare 等挑战页" if challenge else "没有看到挑战页标记",
            severity="critical",
            issue_title="浏览器 UA 拿到的是挑战页" if challenge else None,
            why="很多购物代理不会完成浏览器验证码。挑战页后面的价格和库存它们看不到。",
            fix="对搜索和购物爬虫放行，或按运营商公布的 IP 段做 WAF 例外。不要只放行 UA 字符串。",
            page_url=url,
        )
    )
    meta_blob = _directives((facts or {}).get("meta_robots") or [])
    x_blob = (page.get("headers") or {}).get("x-robots-tag", "")
    checks.append(_robots_meta_check("access.meta_robots", "meta robots", meta_blob, url, 10))
    checks.append(_robots_meta_check("access.x_robots", "X-Robots-Tag", x_blob.lower(), url, 10))

    if not readable:
        checks.append(
            _check(
                id="rendering.js_shell",
                category="rendering",
                label="原始 HTML 可解析",
                max_points=20,
                earned=0,
                evidence=page.get("error") or status_evidence or "没有可解析的 HTML",
                severity="critical",
                issue_title=None,
                why="",
                fix="",
                page_url=url,
            )
        )
        checks.append(
            _check(
                id="structured.product",
                category="structured_data",
                label="Product 或 ProductGroup",
                max_points=12,
                earned=0,
                evidence="页面没有可读 HTML，无法检查结构化数据",
                severity="critical",
                # A rate limit or server error says nothing about the HTML; the status issue covers it.
                issue_title=None if transient else "没有可读的商品 HTML",
                why="代理如果被挑战页、错误状态或非 HTML 挡住，就读不到商品字段。",
                fix="先让普通抓取拿到商品 HTML，再补 JSON-LD。",
                page_url=url,
            )
        )
        return checks

    products = facts.get("products") or []
    offers = flatten_offers(products)
    title = facts.get("title")
    h1 = facts.get("h1")
    checks.append(
        _check(
            id="rendering.title",
            category="rendering",
            label="title",
            max_points=10,
            earned=10 if title else 0,
            evidence=title or "没有 <title>",
            severity="high",
            issue_title="缺少 title" if not title else None,
            why="title 是代理和搜索抓取都会读的页面名称。",
            fix="给商品页一个包含商品名的 <title>。",
            page_url=url,
        )
    )
    checks.append(
        _check(
            id="rendering.h1",
            category="rendering",
            label="h1",
            max_points=10,
            earned=10 if h1 else 0,
            evidence=h1 or "没有 h1",
            severity="medium",
            issue_title="缺少 h1" if not h1 else None,
            why="h1 是可见商品名，用来和结构化数据里的 name 对照。",
            fix="页面上放一个与在售商品一致的 h1。",
            page_url=url,
        )
    )
    visible_len = int(facts.get("visible_text_len") or 0)
    if visible_len >= 400:
        visible_earned = 15
    elif visible_len >= 120:
        visible_earned = 8
    else:
        visible_earned = 0
    checks.append(
        _check(
            id="rendering.visible_text",
            category="rendering",
            label="可见文本长度",
            max_points=15,
            earned=visible_earned,
            evidence=f"去掉 script/style 后约 {visible_len} 个字符。摘录：{(facts.get('visible_excerpt') or '')[:180]}",
            severity="medium",
            issue_title="可见文本很少" if visible_earned < 15 else None,
            why="不跑 JavaScript 的代理主要靠 HTML 里的文本和结构化数据。正文过短时，它们缺少可引用的描述。",
            fix="把商品名、价格、兼容型号和主要规格写进服务端输出的 HTML，而不是只放进前端状态。",
            page_url=url,
        )
    )
    visible_prices = [item["value"] for item in facts.get("prices") or [] if item.get("value")]
    checks.append(
        _check(
            id="rendering.price_visible",
            category="rendering",
            label="原始 HTML 中的可见或 meta 价格",
            max_points=15,
            earned=15 if visible_prices else 0,
            evidence=_price_evidence(facts.get("prices") or []) or "没有从 meta、itemprop、class*=price 或可见文本里的货币金额解析到价格",
            severity="high",
            issue_title="原始 HTML 里没有可见价格" if not visible_prices else None,
            why="只存在于接口响应里、不在 HTML 中的价格，不执行脚本的代理读不到。",
            fix="在 HTML 里输出当前售价，并配上 product:price:amount 与 product:price:currency。",
            page_url=url,
        )
    )
    machine_prices = [offer.get("price") for offer in offers if offer.get("price")]
    for embedded in facts.get("embedded_products") or []:
        for variant in embedded.get("variants") or []:
            if variant.get("price"):
                machine_prices.append(variant["price"])
    checks.append(
        _check(
            id="rendering.price_machine",
            category="rendering",
            label="原始 HTML 中的机器可读价格",
            max_points=15,
            earned=15 if machine_prices else 0,
            evidence=("结构化数据或内嵌 JSON 价格: " + ", ".join(_price_set(machine_prices)[:6])) if machine_prices else "JSON-LD / Microdata / RDFa / 内嵌商品 JSON 都没有价格",
            severity="high",
            issue_title="原始 HTML 里没有机器可读价格" if not machine_prices else None,
            why="购物代理优先读 Offer.price，而不是从散文里猜数字。",
            fix="在 JSON-LD 的 offers.price 写当前售价，币种单独放在 priceCurrency。",
            page_url=url,
        )
    )
    avail_signals = [item for item in facts.get("availability") or [] if item.get("bucket")]
    checks.append(
        _check(
            id="rendering.availability",
            category="rendering",
            label="原始 HTML 中的库存信号",
            max_points=15,
            earned=15 if avail_signals else 0,
            evidence="; ".join(f"{item['source']}={item['value']}" for item in avail_signals[:4]) or "没有解析到库存短语、itemprop 或内嵌 JSON 的 available",
            severity="medium",
            issue_title="原始 HTML 里没有库存信号" if not avail_signals else None,
            why="代理需要知道现在能不能买。只在按钮点击后出现的状态，它们看不到。",
            fix="在 HTML 中写明 In stock / Sold out，并在 Offer 上提供 availability。",
            page_url=url,
        )
    )
    main_len = int(facts.get("main_text_len") if facts.get("main_text_len") is not None else visible_len)
    shell = (
        not products
        and not facts.get("embedded_products")
        and (
            (visible_len < 120 and (facts.get("app_root") or "javascript" in (facts.get("noscript_text") or "").lower()))
            or (bool(facts.get("app_root")) and main_len < 120 and not visible_prices and not avail_signals)
        )
    )
    checks.append(
        _check(
            id="rendering.js_shell",
            category="rendering",
            label="不是只有 JavaScript 壳",
            max_points=20,
            earned=0 if shell else 20,
            evidence=(
                f"可见文本 {visible_len} 字符（主体文本 {main_len} 字符），app root={facts.get('app_root')}，noscript={facts.get('noscript_text')[:120]!r}"
                if shell
                else f"可见文本 {visible_len} 字符；结构化商品 {len(products)} 个；内嵌商品 JSON {len(facts.get('embedded_products') or [])} 个"
            ),
            severity="critical",
            issue_title="页面像 JavaScript 空壳" if shell else None,
            why="不执行脚本的代理只会看到空节点。商品名和价格如果是客户端渲染的，这次抓取里就不存在。",
            fix="用服务端渲染或静态 HTML 输出商品主体，至少包含 name、price、availability 和 JSON-LD。",
            page_url=url,
        )
    )

    checks.extend(_structured_checks(facts, products, offers, url))
    checks.extend(_consistency_checks(facts, products, offers, page.get("shopify_prices") or [], url))
    checks.extend(_content_checks(facts, products, url))
    checks.extend(_page_discovery_checks(facts, url))
    for error in facts.get("jsonld_errors") or []:
        checks.append(
            _check(
                id="structured.jsonld_error",
                category="structured_data",
                label="JSON-LD 语法",
                max_points=0,
                earned=0,
                applicable=False,
                evidence=error,
            severity="high",
            issue_title="JSON-LD 无法解析",
            why="坏掉的 script 会被代理整段跳过。",
            fix="让每个 application/ld+json 都是合法 JSON，不要在里面写注释或尾逗号。",
            page_url=url,
            emit_unscored=True,
        )
        )
    return checks


_TRAINING_HEADER_BOTS = {
    "gptbot",
    "google-extended",
    "claudebot",
    "amazonbot",
    "applebot-extended",
    "ccbot",
    "meta-externalagent",
}


def _effective_robots_directives(blob: str) -> tuple[str, bool]:
    """Filter out training-only bot scopes from X-Robots-Tag / meta robots blobs."""
    if not blob:
        return "", False
    # Split on commas or newlines, keeping bot-scoped groups like "gptbot: noindex, nofollow" together.
    active: list[str] = []
    ignored_training = False
    current_training = False
    for part in re.split(r"[\n,;]+", blob):
        token = part.strip().lower()
        if not token:
            continue
        if ":" in token:
            prefix, rest = token.split(":", 1)
            bot = prefix.strip()
            if bot in _TRAINING_HEADER_BOTS:
                current_training = True
                ignored_training = True
                continue
            current_training = False
            if rest.strip():
                active.append(rest.strip())
        elif not current_training:
            active.append(token)
    return " ".join(active), ignored_training


def _robots_meta_check(check_id: str, label: str, blob: str, url: str, points: float) -> dict:
    effective, ignored_training = _effective_robots_directives(blob)
    if re.search(r"\b(noindex|none)\b", effective):
        earned, title, severity = 0, f"{label} 含有 noindex", "critical"
    elif re.search(r"\bnosnippet\b", effective):
        earned, title, severity = points * 0.4, f"{label} 含有 nosnippet", "medium"
    else:
        earned, title, severity = points, None, "info"
    evidence = blob or f"没有 {label}"
    if ignored_training and title is None:
        evidence = f"{evidence}（已忽略仅针对训练爬虫的指令）"
    return _check(
        id=check_id,
        category="access",
        label=label,
        max_points=points,
        earned=earned,
        evidence=evidence[:300],
        severity=severity,
        issue_title=title,
        why="noindex 会让搜索和部分答案索引跳过该页。nosnippet 会限制能被引用的摘要。",
        fix="商品页使用 index, follow。不要在 meta robots 或 X-Robots-Tag 里放 noindex / nosnippet，除非这页本来就不该被引用。",
        page_url=url,
    )


def _structured_checks(facts: dict, products: list[dict], offers: list[dict], url: str) -> list[dict]:
    if not products:
        return [
            _check(
                id="structured.product",
                category="structured_data",
                label="Product 或 ProductGroup",
                max_points=12,
                earned=0,
                evidence="原始 HTML 中没有解析到 Product / ProductGroup（JSON-LD、Microdata、RDFa 都没有）",
                severity="critical",
                issue_title="缺少 Product 结构化数据",
                why="购物代理用类型化字段理解商品，而不是只靠页面散文。",
                fix="在 HTML 里加入 schema.org Product 的 JSON-LD，至少包含 name、image 和带 price、priceCurrency 的 Offer。",
                page_url=url,
            )
        ]
    syntax = ", ".join(facts.get("syntaxes") or []) or "未知语法"
    names = [product.get("name") for product in products if product.get("name")]
    images = []
    for product in products:
        images.extend(product.get("images") or [])
    checks = [
        _check(
            id="structured.product",
            category="structured_data",
            label="Product 或 ProductGroup",
            max_points=12,
            earned=12,
            evidence=f"{len(products)} 个商品节点，语法: {syntax}；类型: {products[0].get('types')}",
            severity="info",
            issue_title=None,
            page_url=url,
        )
    ]

    def presence(check_id, label, points, ok, evidence, severity, title, why, fix):
        checks.append(
            _check(
                id=check_id,
                category="structured_data",
                label=label,
                max_points=points,
                earned=points if ok else 0,
                evidence=evidence,
                severity=severity,
                issue_title=None if ok else title,
                why=why,
                fix=fix,
                page_url=url,
            )
        )

    presence(
        "structured.name",
        "name",
        8,
        bool(names),
        names[0] if names else "没有 name",
        "high",
        "结构化数据缺少 name",
        "name 是 merchant listing 文档中的必填属性。",
        "把在售商品名写到 Product.name，并与 h1 保持一致。",
    )
    presence(
        "structured.image",
        "image",
        8,
        bool(images),
        images[0] if images else "没有 image",
        "high",
        "结构化数据缺少 image",
        "image 是 merchant listing 文档中的必填属性，且图片 URL 本身也要能被抓取。",
        "提供可公开访问的商品图 URL，不要只放需要登录的 CDN 地址。",
    )
    offer_types = {offer.get("type") for offer in offers}
    real_offers = [offer for offer in offers if offer.get("type") != "AggregateOffer"]
    if not offers:
        offer_ok, offer_ev = False, "没有 offers"
    elif not real_offers:
        offer_ok, offer_ev = False, "只有 AggregateOffer。merchant listing 文档要求商家自己出售时使用 Offer"
    else:
        offer_ok, offer_ev = True, f"{len(real_offers)} 个 Offer，类型 {sorted(offer_types)}"
    presence(
        "structured.offers",
        "offers",
        8,
        offer_ok,
        offer_ev,
        "high",
        "缺少可作为购买报价的 Offer",
        "merchant listing 需要嵌套 Offer，而不是只给一个汇总价。",
        "为当前售卖的每个变体提供 Offer，或用 ProductGroup.hasVariant。",
    )
    priced = [offer for offer in real_offers if offer.get("price")]
    aggregate_prices = _price_set([offer.get("price") for offer in offers if offer.get("type") == "AggregateOffer" and offer.get("price")])
    if priced:
        price_evidence = "价格: " + ", ".join(_price_set([offer["price"] for offer in priced])[:8])
    elif aggregate_prices:
        price_evidence = "没有 Offer.price。AggregateOffer 汇总价: " + ", ".join(aggregate_prices[:6])
    else:
        price_evidence = "Offer 上没有当前售价。划线价不能代替售价。"
    checks.append(
        _check(
            id="structured.price",
            category="structured_data",
            label="offers.price",
            max_points=10,
            earned=_fraction(len(priced), len(real_offers), 10) if real_offers else 0,
            evidence=price_evidence,
            severity="high",
            issue_title=None if not real_offers or len(priced) == len(real_offers) else "Offer 缺少当前售价",
            why="代理用 offers.price 或 priceSpecification.price 报价。只写划线价会被当成没有在售价格。",
            fix="在 Offer 上写大于 0 的当前售价。促销时把原价放进 priceType 为 StrikethroughPrice 的 priceSpecification，售价本身不要加 priceType。",
            page_url=url,
        )
    )
    with_currency = [offer for offer in real_offers if offer.get("price_currency")]
    checks.append(
        _check(
            id="structured.currency",
            category="structured_data",
            label="offers.priceCurrency",
            max_points=8,
            earned=_fraction(len(with_currency), len(real_offers), 8) if real_offers else 0,
            evidence=("币种: " + ", ".join(_price_set([offer["price_currency"] for offer in with_currency])[:6])) if with_currency else "没有 priceCurrency",
            severity="high",
            issue_title=None if not real_offers or len(with_currency) == len(real_offers) else "Offer 缺少 priceCurrency",
            why="没有 ISO 4217 币种时，同样的数字可以是美元也可以是另一种货币。",
            fix="每个 Offer 写三位 priceCurrency，例如 USD。不要把货币符号塞进 price。",
            page_url=url,
        )
    )
    description = first_present(products, "description")
    presence("structured.description", "description", 5, bool(description), (description or "没有 description")[:180], "medium", "缺少 description", "描述帮助代理区分相近商品。", "写一段真实的商品描述，不要只重复标题。")
    brand = first_present(products, "brand")
    presence("structured.brand", "brand", 5, bool(brand), brand or "没有 brand", "medium", "缺少 brand", "品牌是实体匹配的重要字段。", "用 Brand.name 写品牌，不要只放在标题里。")
    sku = first_present(products, "sku") or next((offer.get("sku") for offer in offers if offer.get("sku")), None)
    presence("structured.sku", "sku", 4, bool(sku), sku or "没有 sku", "low", "缺少 sku", "SKU 帮助把页面和feed、变体对齐。", "在 Product 或 Offer 上写商家 SKU。")
    gtin = first_present(products, "gtin") or next((offer.get("gtin") for offer in offers if offer.get("gtin")), None)
    mpn = first_present(products, "mpn")
    presence(
        "structured.identifier",
        "gtin 或 mpn",
        6,
        bool(gtin or mpn),
        f"gtin={gtin or '无'}; mpn={mpn or '无'}",
        "medium",
        "缺少 gtin / mpn",
        "条码或制造商编号是跨站点认出同一商品的主要办法。后续的标识覆盖层会看得更细，这一层只检查有没有。",
        "有条码就写 gtin13 或 gtin12；没有条码再写真实的 mpn。不要编造。",
    )
    with_avail = [offer for offer in real_offers if offer.get("availability")]
    checks.append(
        _check(
            id="structured.availability",
            category="structured_data",
            label="offers.availability",
            max_points=6,
            earned=_fraction(len(with_avail), len(real_offers), 6) if real_offers else 0,
            evidence=f"{len(with_avail)}/{len(real_offers) or 0} 个 Offer 有 availability" + (f"；示例 {with_avail[0]['availability']}" if with_avail else ""),
            severity="medium",
            issue_title=None if not real_offers or len(with_avail) == len(real_offers) else "Offer 缺少 availability",
            why="价格对了但库存是错的，代理会把不能买的商品推荐出去。",
            fix="每个 Offer 写 https://schema.org/InStock 或 OutOfStock 等真实状态。",
            page_url=url,
        )
    )
    with_condition = [offer for offer in real_offers if offer.get("item_condition")]
    product_condition = first_present(products, "item_condition")
    if real_offers and len(with_condition) == len(real_offers):
        condition_earned, condition_title, condition_evidence = 3, None, f"{len(with_condition)}/{len(real_offers)} 个 Offer 有 itemCondition；示例 {with_condition[0]['item_condition']}"
    elif product_condition:
        condition_earned = 2 if real_offers else 1.5
        condition_title = "itemCondition 写在商品上，没有写在每个 Offer 上"
        condition_evidence = f"商品 itemCondition={product_condition}；{len(with_condition)}/{len(real_offers) or 0} 个 Offer 有该字段"
    elif not real_offers:
        condition_earned, condition_title, condition_evidence = 0, None, "没有 Offer，无法检查 itemCondition"
    else:
        condition_earned, condition_title, condition_evidence = _fraction(len(with_condition), len(real_offers), 3), "Offer 缺少 itemCondition", f"{len(with_condition)}/{len(real_offers)} 个 Offer 有 itemCondition"
    checks.append(
        _check(
            id="structured.condition",
            category="structured_data",
            label="offers.itemCondition",
            max_points=3,
            earned=condition_earned,
            evidence=condition_evidence,
            severity="low",
            issue_title=condition_title,
            why="新品和翻新的价格不能混在同一个未说明的 Offer 里。",
            fix="把页面上的真实成色写到每个 Offer 的 itemCondition，使用 schema.org 的成色枚举，不要猜。",
            page_url=url,
        )
    )
    shipping = any(offer.get("shipping") for offer in offers)
    returns = any(offer.get("returns") for offer in offers)
    presence("structured.shipping", "shippingDetails", 4, shipping, "有 shippingDetails" if shipping else "没有 shippingDetails", "medium", "缺少 shippingDetails", "运费和到货时间会影响代理能不能把商品放进可购买的答案里。", "按商家真实运费填写 OfferShippingDetails，不要留空对象充数。")
    presence("structured.returns", "hasMerchantReturnPolicy", 4, returns, "有退货政策" if returns else "没有 hasMerchantReturnPolicy", "medium", "缺少 hasMerchantReturnPolicy", "退货条件是购物代理展示购买建议时常用的字段。", "把退货天数、费用和方式写进 MerchantReturnPolicy，并链到真实政策页。")
    rating = any(product.get("rating") or product.get("review") for product in products)
    presence("structured.rating", "aggregateRating 或 review", 2, rating, "有评分或评论" if rating else "没有 aggregateRating / review", "low", "没有评分或评论标记", "有真实评论时，评分能帮助代理排序。没有评论就不要写 0 分。", "仅在页面上真的有评论时添加 aggregateRating，ratingValue 和 reviewCount 都要来自页面。")
    color = first_present(products, "color")
    size = first_present(products, "size")
    material = first_present(products, "material")
    attrs = [name for name, value in (("color", color), ("size", size), ("material", material)) if value]
    presence(
        "structured.attributes",
        "color / size / material",
        3,
        bool(attrs),
        ", ".join(f"{name}={value}" for name, value in (("color", color), ("size", size), ("material", material)) if value) or "这三个属性都没有",
        "info",
        "没有 color / size / material",
        "配件类商品经常靠颜色、尺寸和材质区分变体。",
        "变体属性写在对应的 Product 或 hasVariant 上，并与页面选项一致。",
    )
    multi = len(real_offers) >= 2 or any(product.get("has_variant") for product in products)
    group = any("ProductGroup" in (product.get("types") or []) or product.get("has_variant") for product in products)
    controls = int(facts.get("variant_controls") or 0)
    embedded_options = max((item.get("option_count") or 0) for item in facts.get("embedded_products") or [{"option_count": 0}])
    if controls <= 1 and embedded_options <= 1 and len(real_offers) <= 1:
        variant_earned, variant_title, variant_sev, variant_ev = 4, None, "info", "没有看到多变体控件，结构化数据里也只有一个 Offer"
    elif group:
        variant_earned, variant_title, variant_sev, variant_ev = 4, None, "info", "有 ProductGroup、hasVariant 或 model"
    elif len(real_offers) >= 2:
        variant_earned, variant_title, variant_sev, variant_ev = 2.4, "变体写成了多个 Offer，不是 ProductGroup", "low", f"{len(real_offers)} 个 Offer，没有 ProductGroup / hasVariant"
    else:
        variant_earned, variant_title, variant_sev, variant_ev = 0, "页面有变体，但结构化数据没有展开", "medium", f"变体控件 {controls}，内嵌选项 {embedded_options}，Offer {len(real_offers)}"
    checks.append(
        _check(
            id="structured.variants",
            category="structured_data",
            label="变体",
            max_points=4,
            earned=variant_earned,
            evidence=variant_ev,
            severity=variant_sev,
            issue_title=variant_title,
            why="代理按变体匹配型号。只有一个 Offer 时，其它颜色或机型不会被单独报价。",
            fix="用 ProductGroup，variesBy 标明 color 或 size，每个 hasVariant 带自己的 sku、offers.price 和 availability。多个 Offer 也能用，但不如 ProductGroup 清楚。",
            page_url=url,
        )
    )
    return checks


def _consistency_checks(facts, products, offers, shopify_prices, url):
    schema_prices = _price_set([offer.get("price") for offer in offers if offer.get("price") and offer.get("price_kind") != "strikethrough_only"])
    visible = _price_set([item["value"] for item in facts.get("prices") or []])
    shopify = _price_set(shopify_prices)
    targets = []
    if visible:
        targets.append(("可见/meta 价格", visible))
    if shopify:
        targets.append(("Shopify product JSON", shopify))
    mismatches = []
    for name, values in targets:
        if not any(_same_price(left, right) for left in schema_prices for right in values):
            mismatches.append(name)
    cents = False
    if schema_prices and not mismatches and targets:
        for name, values in targets:
            exact = any(abs(float(a) - float(b)) < 0.011 for a in schema_prices for b in values)
            loose = any(_same_price(a, b) for a in schema_prices for b in values)
            cents = cents or (loose and not exact)
    if not schema_prices and not targets:
        earned, title, sev = 20, "没有可比较的价格", "info"
    elif not schema_prices:
        earned, title, sev = 10, "页面有价格，但结构化数据里没有", "medium"
    elif not targets:
        earned, title, sev = 20, "只有结构化价格，看不到可对照的可见价格", "info"
    elif mismatches:
        earned, title, sev = 0, "结构化价格和页面价格不一致", "high"
    else:
        earned, title, sev = 40, None, "info"
    evidence = f"结构化价格 {schema_prices or '无'}；可见/meta {visible or '无'}；Shopify JSON {shopify or '无'}"
    if cents:
        evidence += "。有一组数值相差约 100 倍，按主单位和最小货币单位视为同一价格（启发式）。"
    checks = [
        _check(
            id="consistency.price",
            category="consistency",
            label="价格一致",
            max_points=40,
            earned=earned,
            evidence=evidence,
            heuristic=cents,
            severity=sev,
            issue_title=title,
            why="代理可能同时读到 JSON-LD 和页面上的数字。两边不一样时，它无法判断该报哪一个价。",
            fix="让 Offer.price、meta product:price:amount、可见价格和 /products/<handle>.json 的当前售价相同。划线价不要写进 price。",
            page_url=url,
        )
    ]
    schema_buckets = { _bucket_avail(offer.get("availability")) for offer in offers }
    schema_buckets.discard(None)
    page_buckets = {item.get("bucket") for item in facts.get("availability") or [] if item.get("bucket")}
    if not schema_buckets or not page_buckets:
        avail_earned, avail_title, avail_sev = 15, "库存无法两边对照", "info"
        avail_ev = f"结构化 {schema_buckets or '无'}；页面 {page_buckets or '无'}"
    elif schema_buckets.isdisjoint(page_buckets):
        avail_earned, avail_title, avail_sev = 0, "库存状态互相矛盾", "high"
        avail_ev = f"结构化 {sorted(schema_buckets)}；页面 {sorted(page_buckets)}"
    else:
        avail_earned, avail_title, avail_sev = 30, None, "info"
        avail_ev = f"两边都有 {sorted(schema_buckets & page_buckets)}"
    checks.append(
        _check(
            id="consistency.availability",
            category="consistency",
            label="库存一致",
            max_points=30,
            earned=avail_earned,
            evidence=avail_ev,
            severity=avail_sev,
            issue_title=avail_title,
            why="结构化数据写有货、页面写售罄时，代理会给出错误的购买建议。",
            fix="Offer.availability 与按钮、库存文案使用同一个状态。",
            page_url=url,
        )
    )
    schema_name = first_present(products, "name")
    aligned = _titles_align(schema_name, facts.get("h1"))
    if aligned is None:
        title_earned, title_issue, title_sev = 10, "标题无法对照", "info"
        title_ev = f"name={schema_name or '无'}；h1={facts.get('h1') or '无'}"
    elif aligned:
        title_earned, title_issue, title_sev = 20, None, "info"
        title_ev = f"name 与 h1 对齐：{schema_name}"
    else:
        title_earned, title_issue, title_sev = 0, "结构化 name 和 h1 不一致", "medium"
        title_ev = f"name={schema_name}；h1={facts.get('h1')}"
    checks.append(
        _check(
            id="consistency.title",
            category="consistency",
            label="name 与 h1",
            max_points=20,
            earned=title_earned,
            evidence=title_ev,
            severity=title_sev,
            issue_title=title_issue,
            why="两个名字不一样时，代理不知道该把哪个当成商品名。",
            fix="让 Product.name、h1 和 og:title 指向同一个商品名。站点名可以留在 title 的后半段。",
            page_url=url,
        )
    )
    og = facts.get("og_title")
    og_aligned = _titles_align(og, facts.get("h1") or schema_name)
    if not og:
        og_earned, og_issue, og_sev = 4, "没有 og:title", "low"
        og_ev = "没有 og:title"
    elif og_aligned is False:
        og_earned, og_issue, og_sev = 0, "og:title 与商品名不一致", "medium"
        og_ev = f"og:title={og}"
    else:
        og_earned, og_issue, og_sev = 10, None, "info"
        og_ev = f"og:title={og}"
    checks.append(
        _check(
            id="consistency.og_title",
            category="consistency",
            label="og:title",
            max_points=10,
            earned=og_earned,
            evidence=og_ev,
            severity=og_sev,
            issue_title=og_issue,
            why="部分抓取会先读 Open Graph。它和页面商品名冲突时，引用标题会错。",
            fix="og:title 使用商品名，不要只写站点口号。",
            page_url=url,
        )
    )
    return checks


def _bucket_avail(value: str | None) -> str | None:
    if not value:
        return None
    low = value.lower()
    if "outofstock" in low or "soldout" in low or "discontinued" in low:
        return "out"
    if "instock" in low or "preorder" in low or "limitedavailability" in low or "backorder" in low:
        return "in"
    return None


def _content_checks(facts, products, url):
    name = first_present(products, "name") or facts.get("h1") or facts.get("title") or ""
    length = len(name)
    if 25 <= length <= 120:
        title_earned = 20
    elif 12 <= length <= 160:
        title_earned = 10
    else:
        title_earned = 0
    generic = _norm_title(name) in {"product", "shop", "home", "untitled", "商品", "products"}
    checks = [
        _check(
            id="content.title_length",
            category="content",
            label="标题长度",
            max_points=20,
            earned=title_earned,
            heuristic=True,
            evidence=f"用作判断的标题（{length} 字符）: {name[:140]}",
            severity="low",
            issue_title="标题长度不在常见区间" if title_earned < 20 else None,
            why="启发式：过短的标题缺少型号和属性，过长的标题会在引用时被截断。",
            fix="标题里保留品牌、商品类型和关键属性，例如机型或接口，一般几十个字符就够。",
            page_url=url,
        ),
        _check(
            id="content.title_specific",
            category="content",
            label="标题不是占位词",
            max_points=15,
            earned=0 if generic or length < 8 else 15,
            heuristic=True,
            evidence=name or "没有标题",
            severity="medium",
            issue_title="标题太泛" if generic or length < 8 else None,
            why="启发式：名为 Product 或 Shop 的页面无法被匹配到具体配件。",
            fix="把标题换成购买者会搜索的商品名。",
            page_url=url,
        ),
    ]
    description = first_present(products, "description") or facts.get("meta_description") or facts.get("og_description") or ""
    dlen = len(description)
    if dlen >= 150:
        desc_earned = 20
    elif dlen >= 60:
        desc_earned = 10
    else:
        desc_earned = 0
    checks.append(
        _check(
            id="content.description",
            category="content",
            label="描述长度",
            max_points=20,
            earned=desc_earned,
            heuristic=True,
            evidence=f"{dlen} 字符。来源摘录: {description[:160]}",
            severity="low",
            issue_title="描述偏短" if desc_earned < 20 else None,
            why="启发式：太短的描述没有兼容性、材质或包装信息，代理只能重复标题。",
            fix="用真实规格写描述：兼容机型、接口、尺寸和保修。不要堆关键词。",
            page_url=url,
        )
    )
    checks.append(
        _check(
            id="content.specs",
            category="content",
            label="规格表或规格标题",
            max_points=15,
            earned=15 if facts.get("spec_heading") else 0,
            heuristic=True,
            evidence="找到 table、dl 或规格标题" if facts.get("spec_heading") else "没有 table / dl / 规格标题",
            severity="low",
            issue_title="没有明显的规格区" if not facts.get("spec_heading") else None,
            why="启发式：配件是否匹配，常常取决于接口、尺寸和兼容列表，而不是营销句。",
            fix="用表格或定义列表写出规格，并给它一个 Specifications 或“规格”标题。",
            page_url=url,
        )
    )
    accessory = bool(facts.get("accessory_like"))
    compat = bool(facts.get("compatibility_text"))
    checks.append(
        _check(
            id="content.compatibility",
            category="content",
            label="兼容信息",
            max_points=15,
            earned=15 if compat else 0,
            applicable=accessory,
            heuristic=True,
            evidence=("页面文本里有机型或接口" if compat else "配件页上没有看到 iPhone、USB-C、MagSafe 等兼容信息")
            + ("。已按配件页计分。" if accessory else "。不像配件页，这项不计分。"),
            severity="medium",
            issue_title=None if compat or not accessory else "配件页缺少兼容型号",
            why="启发式：手机配件如果没写兼容机型，代理很难把它配到正确的手机。",
            fix="在标题、描述和规格里写明兼容机型或接口，例如 iPhone 16 Pro 或 USB-C。",
            page_url=url,
        )
    )
    checks.append(
        _check(
            id="content.faq",
            category="content",
            label="FAQ",
            max_points=5,
            earned=5 if facts.get("faq") else 0,
            heuristic=True,
            evidence="找到 FAQ 标题或 FAQPage" if facts.get("faq") else "没有 FAQ",
            severity="info",
            issue_title="没有 FAQ" if not facts.get("faq") else None,
            why="启发式：问答块能直接回答退货、兼容和包装问题。",
            fix="增加真实 FAQ。如果用 FAQPage，问题和答案必须在页面上可见。",
            page_url=url,
        )
    )
    policies = facts.get("policy_links") or []
    checks.append(
        _check(
            id="content.policy",
            category="content",
            label="退货或配送政策链接",
            max_points=10,
            earned=10 if policies else 0,
            heuristic=True,
            evidence=policies[0] if policies else "页面链接里没有 refund / return / shipping / policies/",
            severity="medium",
            issue_title="没有退货或配送政策链接" if not policies else None,
            why="启发式：代理在回答能不能买时，会找退货和运费页面。Shopify 的代理渠道也要求政策页存在。",
            fix="在页脚放指向退货和配送政策的链接。Shopify 可使用 /policies/refund-policy 和 /policies/shipping-policy。",
            page_url=url,
        )
    )
    return checks


def _page_discovery_checks(facts, url):
    canonical = facts.get("canonical")
    same_host = False
    if canonical and url:
        same_host = urlsplit(canonical).netloc.lower() == urlsplit(url).netloc.lower()
    if not canonical:
        can_earned, can_title, can_sev = 0, "缺少 canonical", "medium"
        can_ev = "没有 rel=canonical"
    elif not same_host:
        can_earned, can_title, can_sev = 0, "canonical 指向了另一个主机", "high"
        can_ev = canonical
    else:
        can_earned, can_title, can_sev = 20, None, "info"
        can_ev = canonical
    hreflang = facts.get("hreflang") or []
    if hreflang:
        lang_earned, lang_title, lang_ev = 10, None, f"{len(hreflang)} 个 hreflang，示例 {hreflang[0]}"
    elif facts.get("html_lang"):
        lang_earned, lang_title, lang_ev = 10, None, f"html lang={facts.get('html_lang')}，没有 hreflang。单语言页面通常可以接受。"
    else:
        lang_earned, lang_title, lang_ev = 0, "没有 html lang，也没有 hreflang", f"url={url}"
    return [
        _check(
            id="discovery.canonical",
            category="discovery",
            label="canonical",
            max_points=20,
            earned=can_earned,
            evidence=can_ev,
            severity=can_sev,
            issue_title=can_title,
            why="错误的 canonical 会让代理和搜索把这个商品页当成另一个 URL。",
            fix="商品页的 canonical 指向自己的最终 HTTPS URL。变体如果要合并，指向你确实想被索引的那一个。",
            page_url=url,
        ),
        _check(
            id="discovery.hreflang",
            category="discovery",
            label="语言",
            max_points=10,
            earned=lang_earned,
            evidence=lang_ev,
            severity="low",
            issue_title=lang_title,
            why="多语言站点如果没有 hreflang，代理可能引用错误语言的价格。单语言站点声明 html lang 即可。",
            fix="单语言页面设置 <html lang>。多语言页面为每个语言版本添加 rel=alternate hreflang。",
            page_url=url,
        ),
    ]


def hostpath(url: str) -> str:
    parts = urlsplit((url or "").strip())
    path = parts.path or "/"
    if path != "/":
        path = path.rstrip("/")
    return f"{parts.netloc.lower()}{path}"


def site_checks(ctx: dict) -> list[dict]:
    robots = ctx["robots"]
    discovery = ctx["discovery"]
    checks = []
    state = robots.get("state")
    file_why = "抓不到规则文件时，无法确认购物爬虫是否被明确允许。挑战页也不等于一份 robots.txt。"
    file_fix = "在站点根目录提供文本 robots.txt，并为购物/问答 token 写明 Allow。"
    if robots.get("parseable") and robots.get("status") == 200:
        file_earned, file_title, file_sev = 15, None, "info"
        file_ev = f"HTTP 200，规则组已解析。Sitemap 指令 {len(robots.get('sitemaps') or [])} 条。"
    elif robots.get("status") == 404:
        file_earned, file_title, file_sev = 15, None, "info"
        file_ev = "HTTP 404。按 robots 约定，没有文件等于没有额外限制。"
    elif state == "missing" and robots.get("status") in (None, 410):
        file_earned, file_title, file_sev = 15, None, "info"
        seen = f"HTTP {robots.get('status')}" if robots.get("status") else "重定向次数过多"
        file_ev = f"{seen}。按 RFC 9309，拿不到文件等于没有 robots 限制。"
    elif state == "missing":
        file_earned, file_title, file_sev = 10, f"robots.txt 返回 HTTP {robots.get('status')}", "low"
        file_ev = f"HTTP {robots.get('status')}。按 RFC 9309，4xx 等于没有 robots 限制。"
        file_why = "爬虫会把 4xx 的 robots.txt 当成没有限制；但 401 或 403 往往说明防火墙也在拦截，商品页可能同样被挡。"
        file_fix = "让 robots.txt 对所有请求返回 200 的纯文本，并为购物/问答 token 写明 Allow。"
    elif state == "unreachable":
        file_earned, file_title, file_sev = 0, "拿不到 robots.txt，爬虫会按全站禁止处理", "critical"
        file_ev = robots.get("error") or f"HTTP {robots.get('status')}"
        file_why = "按 RFC 9309，robots.txt 返回 5xx、429 或连不上时，爬虫必须假定整站都不许抓。Google 也是这样处理的。"
        file_fix = "让 robots.txt 稳定返回 200 的纯文本或 404。不要让 WAF 或限流挡住这个文件。"
    else:
        file_earned, file_title, file_sev = 0, "robots.txt 不可用", "high"
        file_ev = robots.get("error") or f"HTTP {robots.get('status')}"
    checks.append(
        _check(
            id="discovery.robots_file",
            category="discovery",
            label="robots.txt",
            max_points=15,
            earned=file_earned,
            evidence=file_ev,
            severity=file_sev,
            issue_title=file_title,
            why=file_why,
            fix=file_fix,
            page_url=robots.get("url"),
        )
    )
    paths = discovery.get("target_urls") or []
    matched = discovery.get("matched") or {}
    found_sitemap = bool(discovery.get("sitemap_found"))
    skipped_discovery = bool(discovery.get("skipped"))
    incomplete_sitemap = bool(discovery.get("incomplete") or discovery.get("truncated"))

    def listed(url: str) -> bool:
        return hostpath(url) in matched

    if skipped_discovery:
        listed_applicable = False
        listed_earned = 0
        listed_ev = "主页面未成功返回，跳过 sitemap 检查"
    elif not paths:
        listed_applicable = False
        listed_earned = 0
        listed_ev = "没有商品 URL 需要在 sitemap 里查找"
    elif not found_sitemap:
        listed_applicable = False
        listed_earned = 0
        listed_ev = "没有拿到 sitemap，所以没有查找商品 URL"
    else:
        hits = [url for url in paths if listed(url)]
        missing = [url for url in paths if not listed(url)]
        listed_ev = f"在已抓取的 sitemap 中找到 {len(hits)}/{len(paths)}。"
        if incomplete_sitemap and missing:
            # Only a slice of the sitemap was scanned; avoid penalizing large stores for un-fetched shards.
            listed_applicable = False
            listed_earned = 0
            listed_ev += " 只抓了部分分片，未找到不等于全站 sitemap 都没有这个 URL。"
        else:
            listed_applicable = True
            listed_earned = _fraction(len(hits), len(paths), 25)
            if incomplete_sitemap:
                listed_ev += " 只抓了部分分片，未找到不等于全站 sitemap 都没有这个 URL。"
            if missing:
                listed_ev += " 未在已抓分片出现: " + ", ".join(missing[:3])
    checks.append(
        _check(
            id="discovery.sitemap",
            category="discovery",
            label="sitemap",
            max_points=20,
            earned=20 if found_sitemap else 0,
            applicable=not skipped_discovery,
            evidence="主页面未成功返回，跳过 sitemap 检查" if skipped_discovery else (discovery.get("sitemap_evidence") or "没有 sitemap"),
            severity="medium",
            issue_title=None if (found_sitemap or skipped_discovery) else "没有拿到 sitemap",
            why="商品 URL 如果不在 sitemap 里，新页面会更慢被发现。代理也会少一条核对 lastmod 的途径。",
            fix="在 robots.txt 里声明 Sitemap，并为商品 URL 提供带 lastmod 的 urlset。",
            page_url=discovery.get("sitemap_url"),
        )
    )
    checks.append(
        _check(
            id="discovery.url_listed",
            category="discovery",
            label="商品 URL 是否出现在已抓取的 sitemap 分片",
            max_points=25,
            earned=listed_earned,
            applicable=listed_applicable,
            evidence=listed_ev,
            severity="medium",
            issue_title="已抓取的 sitemap 分片里没有这个商品 URL" if listed_applicable and listed_earned < 25 else None,
            why="这里只报告实际下载的分片。没有全量抓取时，不能说该 URL 一定不在 sitemap 中。",
            fix="把商品最终 URL 放进 sitemap，并在下次审计时确认它出现在抓到的分片里。",
            page_url=paths[0] if paths else None,
        )
    )
    if skipped_discovery or not found_sitemap or not paths:
        last_applicable = False
        last_earned = 0
        last_ev = "主页面未成功返回，跳过 sitemap 检查" if skipped_discovery else "没有已匹配的 sitemap URL，不评价 lastmod"
        last_title = None
    else:
        hits = [matched[hostpath(url)] for url in paths if hostpath(url) in matched]
        if not hits:
            last_applicable = False
            last_earned = 0
            last_ev = "没有匹配项，不评价 lastmod"
            last_title = None
        else:
            with_last = [item for item in hits if item.get("lastmod")]
            last_applicable = True
            last_earned = _fraction(len(with_last), len(hits), 10)
            last_ev = f"{len(with_last)}/{len(hits)} 个匹配 URL 有 lastmod" + (f"，示例 {with_last[0]['lastmod']}" if with_last else "")
            last_title = "匹配到的 sitemap URL 没有 lastmod" if last_earned < 10 else None
    checks.append(
        _check(
            id="discovery.lastmod",
            category="discovery",
            label="lastmod",
            max_points=10,
            earned=last_earned,
            applicable=last_applicable,
            evidence=last_ev,
            severity="low",
            issue_title=last_title,
            why="lastmod 让抓取方知道价格或库存是否更新过。没有它，只能整页重抓。",
            fix="商品 URL 的 sitemap 记录加上真实的 lastmod。",
            page_url=paths[0] if paths else None,
        )
    )
    scoring = [entry for entry in robots.get("entries") or [] if entry.get("affects_score")]
    ratio_applicable = state != "error"
    if state == "error":
        ratio_earned = 0
        ratio_ev = f"这次请求 robots.txt 没有拿到响应（{robots.get('error') or '无'}），无法判断规则。"
    elif state == "unreachable":
        ratio_earned = 0
        ratio_ev = "拿不到 robots.txt，按 RFC 9309 所有 token 都视为拒绝。"
    elif state == "missing":
        ratio_earned = 25
        ratio_ev = f"robots.txt 返回 HTTP {robots.get('status')}，按 RFC 9309 视为没有限制。"
    elif not scoring or not robots.get("parseable"):
        ratio_earned = 0 if robots.get("status") not in {200, 404} else 25
        if robots.get("status") == 404 or (robots.get("parseable") and robots.get("status") == 200 and not scoring):
            ratio_earned = 25
        ratio_ev = "没有可计分的 token，或规则文件不可解析。404 按约定视为允许。"
        if not robots.get("parseable") and robots.get("status") != 404:
            ratio_earned = 0
            ratio_ev = robots.get("error") or "robots.txt 不能解析"
    else:
        ratios = []
        for entry in scoring:
            paths_info = entry.get("paths") or []
            if not paths_info:
                continue
            allowed = sum(1 for item in paths_info if item.get("allowed"))
            ratios.append(allowed / len(paths_info))
        ratio_earned = round(25 * (sum(ratios) / len(ratios)), 2) if ratios else 25
        blocked = [entry["token"] for entry in scoring if any(not item.get("allowed") for item in entry.get("paths") or [])]
        ratio_ev = f"计分 token {len(scoring)} 个。被拒绝: {', '.join(blocked) if blocked else '无'}。"
    checks.append(
        _check(
            id="access.robots_shopping",
            category="access",
            label="购物/问答相关 robots token",
            max_points=25,
            earned=ratio_earned,
            applicable=ratio_applicable,
            evidence=ratio_ev,
            severity="high",
            issue_title=None,
            why="这一项只统计会影响购物或问答抓取的 token。训练类 token 另行列出。",
            fix="不要用 User-agent: * Disallow: / 挡住购物爬虫。为 OAI-SearchBot、Googlebot、Storebot-Google、PerplexityBot 等写 Allow。",
            page_url=robots.get("url"),
        )
    )
    probe = ctx.get("probe")
    if probe:
        scored = [item for item in probe.get("results") or [] if item.get("affects_score")]
        ok = [item for item in scored if item.get("status") and item["status"] < 400 and not item.get("challenge") and not item.get("error")]
        earned = round(20 * len(ok) / len(scored), 2) if scored else 0
        checks.append(
            _check(
                id="access.probe",
                category="access",
                label="UA 探测",
                max_points=20,
                earned=earned,
                evidence=f"计分 UA {len(ok)}/{len(scored)} 返回了非挑战的 2xx/3xx。训练类 UA 不计入这 20 分。",
                severity="high",
                issue_title="部分购物/问答 UA 没有拿到正常页面" if scored and earned < 20 else None,
                why=probe.get("disclaimer") or "",
                fix="如果正常浏览器 UA 可以访问，而某个爬虫 UA 被 403 或挑战，检查 WAF 是不是按 UA 拦截。官方 IP 的真实爬虫仍可能不同。",
            page_url=probe.get("url"),
        )
    )
    for entry in robots.get("entries") or []:
        if state == "unreachable":
            break  # one critical robots.txt issue says it; a row per token would only repeat it
        blocked = [item for item in entry.get("paths") or [] if item.get("allowed") is False]
        if not blocked or not entry.get("affects_score"):
            continue
        rule = blocked[0].get("rule") or "Disallow"
        checks.append(
            _check(
                id=f"access.robots.{entry['id']}",
                category="access",
                label=f"robots {entry['token']}",
                max_points=0,
                earned=0,
                applicable=False,
                emit_unscored=True,
                evidence="; ".join(f"{item['url']} → {item.get('rule') or '拒绝'}" for item in blocked[:4]),
                severity="high",
                issue_title=f"robots.txt 拒绝了 {entry['token']}",
                why=_robot_why(entry),
                fix=f"在 robots.txt 为 User-agent: {entry['token']} 增加 Allow 规则，或删掉挡住该路径的 {rule}。目录核实状态：{'已对照官方文档' if entry.get('verified') else '未核实'}。",
                page_url=blocked[0]["url"],
            )
        )
    return checks


def _robot_why(entry: dict) -> str:
    purpose = entry.get("purpose")
    token = entry.get("token")
    if token == "ChatGPT-User":
        return "OpenAI 文档说 ChatGPT-User 是用户触发抓取，robots.txt 可能不适用，但显式拒绝仍会让一部分抓取失败。它不决定 ChatGPT 搜索是否收录。"
    if token == "Perplexity-User":
        return "Perplexity 文档说 Perplexity-User 一般忽略 robots.txt。规则仍会显示在这里，因为文件里确实写了拒绝。"
    if purpose == "user_triggered_fetch":
        return "这是用户触发抓取的 token。拒绝它可能让问答时代理拿不到页面。"
    if entry.get("verified"):
        return "这是已对照运营商文档的购物或搜索抓取 token。拒绝后，对应产品更难把该页放进答案。"
    return "该 token 在目录里尚未核实，但 robots.txt 里确实有这条规则。它被计入购物/问答分数，因为 token 本身和问答抓取有关。"


def jsonld_skeleton(page: dict) -> str | None:
    facts = page.get("facts") or {}
    if not page.get("readable"):
        return None
    products = facts.get("products") or []
    product = products[0] if products else {}
    offers = flatten_offers(products)
    offer = next((item for item in offers if item.get("price")), offers[0] if offers else {})
    visible = (facts.get("prices") or [{}])[0]

    def pick(*values, placeholder: str):
        for value in values:
            if value:
                return value
        return placeholder

    name = pick(product.get("name"), facts.get("h1"), facts.get("title"), placeholder="REPLACE_WITH_REAL_NAME")
    image = (product.get("images") or [None])[0] or "REPLACE_WITH_REAL_IMAGE_URL"
    description = pick(product.get("description"), facts.get("meta_description"), placeholder="REPLACE_WITH_REAL_DESCRIPTION")
    brand = pick(product.get("brand"), placeholder="REPLACE_WITH_REAL_BRAND")
    sku = pick(product.get("sku"), offer.get("sku"), placeholder="REPLACE_WITH_REAL_SKU")
    gtin = pick(product.get("gtin"), offer.get("gtin"), placeholder="REPLACE_WITH_REAL_GTIN")
    price = pick(offer.get("price"), visible.get("value"), placeholder="REPLACE_WITH_REAL_PRICE")
    currency = pick(offer.get("price_currency"), visible.get("currency"), placeholder="REPLACE_WITH_REAL_CURRENCY")
    availability = offer.get("availability") or "REPLACE_WITH_SCHEMA_AVAILABILITY"
    payload = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": name,
        "image": [image],
        "description": description,
        "sku": sku,
        "gtin13": gtin,
        "brand": {"@type": "Brand", "name": brand},
        "offers": {
            "@type": "Offer",
            "url": page.get("final_url"),
            "price": price,
            "priceCurrency": currency,
            "availability": availability,
            "itemCondition": offer.get("item_condition") or "REPLACE_WITH_REAL_CONDITION",
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _price_evidence(prices: list[dict]) -> str:
    if not prices:
        return ""
    return "; ".join(f"{item['source']}={item['value']} {item.get('currency') or ''}".strip() for item in prices[:6])


def _issue_from(check: dict) -> dict | None:
    if not check.get("issue_title"):
        return None
    if not check.get("applicable", True):
        if not check.get("emit_unscored"):
            return None
    elif check["max_points"] > 0 and check["earned"] + 1e-6 >= check["max_points"]:
        return None
    return {
        "id": check["id"],
        "severity": check.get("severity") or "info",
        "category": check["category"],
        "title": check["issue_title"],
        "evidence": check.get("evidence") or "",
        "why": check.get("why") or "",
        "fix": check.get("fix") or "",
        "heuristic": bool(check.get("heuristic")),
        "page_url": check.get("page_url"),
    }


def _aggregate(checks: list[dict]) -> dict:
    groups: dict[str, list[dict]] = {}
    for check in checks:
        groups.setdefault(check["id"], []).append(check)
    aggregated = []
    for check_id, items in groups.items():
        applicable = [item for item in items if item.get("applicable", True)]
        base = dict(items[0])
        if not applicable:
            base["applicable"] = False
            base["earned"] = 0
            base["evidence"] = items[0].get("evidence") or ""
            base["issue_title"] = None
        else:
            base["applicable"] = True
            base["earned"] = round(sum(item["earned"] for item in applicable) / len(applicable), 2)
            base["max_points"] = applicable[0]["max_points"]
            bits = []
            for item in applicable:
                prefix = item.get("page_url") or ""
                bits.append(f"{prefix}: {item.get('evidence')}".strip(": "))
            base["evidence"] = "\n".join(bits)[:900]
            if base["earned"] + 1e-6 >= base["max_points"]:
                base["issue_title"] = None
        aggregated.append(base)
    return aggregated


def evaluate(ctx: dict) -> dict:
    originals = []
    for page in ctx["score_pages"]:
        originals.extend(checks_for_page(page))
    originals.extend(site_checks(ctx))
    issues = []
    for check in originals:
        issue = _issue_from(check)
        if issue:
            issues.append(issue)
    issues.sort(key=lambda item: (SEVERITY_RANK.get(item["severity"], 9), item["id"]))
    deduped = []
    seen = set()
    for issue in issues:
        key = (issue["id"], issue.get("page_url"), issue["title"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(issue)
    aggregated = _aggregate(originals)
    categories = []
    for category, weight in WEIGHTS.items():
        items = [item for item in aggregated if item["category"] == category]
        applicable = [item for item in items if item.get("applicable")]
        if not applicable:
            score = None
            earned = 0
            maximum = 0
        else:
            earned = sum(item["earned"] for item in applicable)
            maximum = sum(item["max_points"] for item in applicable)
            score = int(earned / maximum * 100 + 0.5) if maximum else None
        categories.append(
            {
                "id": category,
                "label": LABELS[category],
                "score": score,
                "weight": weight,
                "heuristic": category == "content",
                "rubric": RUBRICS[category],
                "earned": round(earned, 2),
                "max_points": round(maximum, 2),
                "checks": [
                    {
                        "id": item["id"],
                        "label": item["label"],
                        "earned": item["earned"],
                        "max_points": item["max_points"],
                        "applicable": item.get("applicable", True),
                        "heuristic": item.get("heuristic", False),
                        "evidence": item.get("evidence") or "",
                    }
                    for item in items
                ],
            }
        )
    usable = [item for item in categories if item["score"] is not None]
    weight_sum = sum(item["weight"] for item in usable) or 1
    overall = int(sum(item["score"] * item["weight"] for item in usable) / weight_sum + 0.5) if usable else 0
    formula = "总体分 = 各有效分类得分 × 权重 / 权重之和。不适用的检查不进入该分类分母；没有得分的分类不进入总体分。"
    notes = list(ctx.get("notes") or [])
    skeleton = None
    for page in ctx["score_pages"]:
        if page.get("readable"):
            skeleton = jsonld_skeleton(page)
            break
    return {
        "overall": overall,
        "formula": formula,
        "categories": categories,
        "issues": deduped,
        "notes": notes,
        "suggested_jsonld": skeleton,
    }
