"""Per-vendor readiness from cited official docs.

Feed files and checkout APIs are not called. A missing feed-only field is
`not_checked`, not a failed page requirement. Nothing is filled in from memory
when the cited page does not list it.
"""

from __future__ import annotations

from eyelevel.audit.diagnosis import TRANSIENT_STATES

CHECKED_ON = "2026-12-01"
UNREAD_EVIDENCE = "这次没有读到商品页，无法核对这个字段。"

OPENAI_BOTS = "https://developers.openai.com/api/docs/bots"
OPENAI_FEED = "https://developers.openai.com/commerce/specs/file-upload/products"
ACP_SPEC = "https://github.com/agentic-commerce-protocol/agentic-commerce-protocol"
ACP_STRIPE = "https://docs.stripe.com/agentic-commerce/protocols/acp"
GOOGLE_MERCHANT = "https://developers.google.com/search/docs/appearance/structured-data/merchant-listing"
GOOGLE_CRAWLERS = "https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers"
GOOGLE_SPECIAL_CRAWLERS = "https://developers.google.com/crawling/docs/crawlers-fetchers/google-special-case-crawlers"
GOOGLE_EXTENDED = "https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers#google-extended"
GOOGLE_UCP = "https://developers.google.com/merchant/ucp/guides/overview/native-checkout"
AP2_SPEC = "https://ap2-protocol.org/ap2/specification/"
XAI_SEARCH = "https://docs.x.ai/developers/tools/web-search"
PERPLEXITY_CRAWLERS = "https://docs.perplexity.ai/docs/resources/perplexity-crawlers"
PERPLEXITY_MERCHANT = "https://www.perplexity.ai/hub/blog/shop-like-a-pro"
BING_CRAWLERS = "https://www2.bing.com/webmasters/help/which-crawlers-does-bing-use-8c184ec0"
MS_SHOPPING = "https://about.ads.microsoft.com/content/dam/sites/msa-about/global/common/content-lib/pdf/prepare-for-the-age-of-ai-shop.pdf"
ANTHROPIC_BOTS = "https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler"
AMAZON_BOTS = "https://developer.amazon.com/docs/amazonbot/amazonbot"

READINESS_LABEL = {
    "ready": "已核对的项目通过",
    "partial": "必填项通过，推荐项有缺口",
    "gaps": "有必填项或购物爬虫缺口",
    "unknown": "官方没有公布可核对的要求，或这次无法判断",
    "not_checked": "这次商品页审计检查不到",
}


def _page(field_id: str, label: str, level: str, present: bool, evidence: str, source: str) -> dict:
    return {
        "id": field_id,
        "label": label,
        "level": level,
        "scope": "page",
        "status": "present" if present else "missing",
        "evidence": evidence,
        "source": source,
        "verified": True,
    }


def _unchecked(field_id: str, label: str, level: str, scope: str, evidence: str, source: str) -> dict:
    return {
        "id": field_id,
        "label": label,
        "level": level,
        "scope": scope,
        "status": "not_checked",
        "evidence": evidence,
        "source": source,
        "verified": True,
    }


def _protocol(protocol_id: str, name: str, source: str, note: str, fields: list[dict], *, verified: bool = True) -> dict:
    required = [field for field in fields if field["level"] == "required" and field["scope"] == "page"]
    recommended = [field for field in fields if field["level"] == "recommended" and field["scope"] == "page"]
    if not fields:
        result = "unknown"
    elif not required and not recommended and all(field["status"] == "not_checked" for field in fields):
        result = "not_checked"
    elif any(field["status"] == "missing" for field in required):
        result = "gaps"
    elif any(field["status"] == "missing" for field in recommended):
        result = "partial"
    elif required or recommended:
        result = "ready"
    else:
        result = "not_checked"
    return {
        "id": protocol_id,
        "name": name,
        "source": source,
        "verified": verified,
        "result": result,
        "result_label": READINESS_LABEL[result],
        "note": note,
        "fields": fields,
    }


def _crawlers(snapshot: dict, specs: list[dict]) -> list[dict]:
    robots = snapshot.get("robots") or {}
    parseable = bool(snapshot.get("robots_parseable"))
    unreachable = snapshot.get("robots_state") == "unreachable"
    rows = []
    for spec in specs:
        info = robots.get(spec["token"]) or {}
        allowed = info.get("allowed")
        if unreachable:
            # RFC 9309: no robots.txt because of 5xx/429/network means "disallow everything".
            status, evidence = "blocked", info.get("rule") or snapshot.get("robots_error") or "拿不到 robots.txt"
        elif not parseable:
            status, evidence = "unknown", snapshot.get("robots_error") or "robots.txt 这次不能解析"
        elif spec["token"] not in robots:
            status, evidence = "unknown", "这次没有检查这个 token"
        elif allowed is True:
            status, evidence = "allowed", info.get("rule") or "允许"
        elif allowed is False:
            status, evidence = "blocked", info.get("rule") or "拒绝"
        else:
            status, evidence = "unknown", info.get("rule") or "没有匹配规则"
        rows.append(
            {
                "token": spec["token"],
                "role": spec["role"],
                "affects_readiness": spec["affects"],
                "verified": spec["verified"],
                "source": spec["source"],
                "status": status,
                "evidence": evidence,
            }
        )
    return rows


def _rollup(crawlers: list[dict], protocols: list[dict]) -> str:
    affecting = [row for row in crawlers if row["affects_readiness"]]
    results = [item["result"] for item in protocols]
    if any(row["status"] == "blocked" for row in affecting) or "gaps" in results:
        return "gaps"
    if "partial" in results:
        return "partial"
    if "ready" in results:
        return "ready"
    if affecting and all(row["status"] == "allowed" for row in affecting):
        return "ready"
    if "unknown" in results or any(row["status"] == "unknown" for row in affecting):
        return "unknown"
    return "not_checked"


def _show(value) -> str:
    if value is None or value == "" or value == []:
        return "没有解析到"
    if isinstance(value, list):
        return ", ".join(str(item) for item in value[:3])
    return str(value)[:180]


def build_vendors(snapshot: dict) -> list[dict]:
    """Return one profile per vendor. `snapshot` is facts from this audit only."""
    name = snapshot.get("name")
    description = snapshot.get("description")
    brand = snapshot.get("brand")
    image = bool(snapshot.get("image"))
    sku = snapshot.get("sku")
    identifier = snapshot.get("gtin") or snapshot.get("mpn")
    price = snapshot.get("price")
    currency = snapshot.get("currency")
    availability = snapshot.get("availability")
    condition = snapshot.get("condition")
    shipping = bool(snapshot.get("shipping"))
    returns = bool(snapshot.get("returns"))
    url = snapshot.get("url")
    offer = bool(snapshot.get("offer"))

    vendors = [
        _vendor(
            "openai",
            "OpenAI",
            True,
            "购物相关爬虫是 OAI-SearchBot 与 ChatGPT-User。GPTBot 只影响训练，不计入就绪。商品 feed 的页面字段按 OpenAI 的 file-upload 规范核对；ACP 结账 API 这次没有调用。",
            [OPENAI_BOTS, OPENAI_FEED, ACP_SPEC],
            _crawlers(
                snapshot,
                [
                    {"token": "GPTBot", "role": "训练", "affects": False, "verified": True, "source": OPENAI_BOTS},
                    {"token": "OAI-SearchBot", "role": "搜索索引", "affects": True, "verified": True, "source": OPENAI_BOTS},
                    {"token": "ChatGPT-User", "role": "用户触发抓取", "affects": True, "verified": True, "source": OPENAI_BOTS},
                ],
            ),
            [
                _protocol(
                    "product_feed",
                    "ChatGPT product feed",
                    OPENAI_FEED,
                    "必填项里，seller_name、target_countries、store_country 属于 feed 文件，这次没有读取商家上传的 feed。item_id 只用页面上的 sku 当证据，没有 sku 就记缺失。",
                    [
                        _page("title", "title", "required", bool(name), f"title={_show(name)}", OPENAI_FEED),
                        _page("description", "description", "required", bool(description), f"description={_show(description)}", OPENAI_FEED),
                        _page("url", "url", "required", bool(url), f"url={_show(url)}", OPENAI_FEED),
                        _page("brand", "brand", "required", bool(brand), f"brand={_show(brand)}", OPENAI_FEED),
                        _page("image_url", "image_url", "required", image, "有 image" if image else "没有 image", OPENAI_FEED),
                        _page("availability", "availability", "required", bool(availability), f"availability={_show(availability)}", OPENAI_FEED),
                        _page("price", "price", "required", bool(price and currency), f"price={_show(price)} { _show(currency) if currency else '' }".strip(), OPENAI_FEED),
                        _page("item_id", "item_id", "required", bool(sku), f"用 sku 充当稳定 ID：{_show(sku)}", OPENAI_FEED),
                        _unchecked("seller_name", "seller_name", "required", "feed", "feed 字段。页面结构化数据没有单独核对卖家名。", OPENAI_FEED),
                        _unchecked("target_countries", "target_countries", "required", "feed", "feed 地理字段。标准上传文档写明常用 US，这次没有读取 feed 文件。", OPENAI_FEED),
                        _unchecked("store_country", "store_country", "required", "feed", "feed 地理字段，这次没有读取 feed 文件。", OPENAI_FEED),
                        _page("gtin", "gtin", "recommended", bool(snapshot.get("gtin")), f"gtin={_show(snapshot.get('gtin'))}", OPENAI_FEED),
                        _page("condition", "condition", "recommended", bool(condition), f"condition={_show(condition)}", OPENAI_FEED),
                    ],
                ),
                _protocol(
                    "acp",
                    "Agentic Commerce Protocol",
                    ACP_SPEC,
                    "ACP 由 OpenAI 与 Stripe 维护，当前规格在 beta。结账是商家实现的 REST API（创建、更新、完成 checkout session）。商品页 HTML 上看不到这些端点，本次不调用，也不把“没看到”当成失败。",
                    [
                        _unchecked("checkout_api", "checkout session API", "required", "api", "没有探测商家的 /checkout_sessions。", ACP_SPEC),
                    ],
                ),
            ],
        ),
        _vendor(
            "google",
            "Google",
            True,
            "Merchant listing 的必填项来自 Google Search Central。Google-Extended 只记录训练偏好，不计入就绪，也不控制 AI Overviews。UCP 结账 API 和 AP2 授权凭证这次都没有调用。",
            [GOOGLE_MERCHANT, GOOGLE_CRAWLERS, GOOGLE_SPECIAL_CRAWLERS, GOOGLE_EXTENDED, GOOGLE_UCP, AP2_SPEC],
            _crawlers(
                snapshot,
                [
                    {"token": "Googlebot", "role": "搜索索引", "affects": True, "verified": True, "source": GOOGLE_CRAWLERS},
                    {"token": "Storebot-Google", "role": "购物抓取", "affects": True, "verified": True, "source": GOOGLE_SPECIAL_CRAWLERS},
                    {"token": "Google-Extended", "role": "训练偏好", "affects": False, "verified": True, "source": GOOGLE_EXTENDED},
                ],
            ),
            [
                _protocol(
                    "merchant_listing",
                    "Merchant listing 结构化数据",
                    GOOGLE_MERCHANT,
                    "只对照文档里的 required / recommended。这不是 Google 的审核结果。AggregateOffer 不算商家自己出售时要求的 Offer。",
                    [
                        _page("name", "name", "required", bool(name), f"name={_show(name)}", GOOGLE_MERCHANT),
                        _page("image", "image", "required", image, "有 image" if image else "没有 image", GOOGLE_MERCHANT),
                        _page("offers", "Offer", "required", offer, "有 Offer" if offer else "没有可作为购买报价的 Offer", GOOGLE_MERCHANT),
                        _page("price", "offers.price", "required", bool(price), f"price={_show(price)}", GOOGLE_MERCHANT),
                        _page("priceCurrency", "priceCurrency", "required", bool(currency), f"priceCurrency={_show(currency)}", GOOGLE_MERCHANT),
                        _page("description", "description", "recommended", bool(description), f"description={_show(description)}", GOOGLE_MERCHANT),
                        _page("brand", "brand", "recommended", bool(brand), f"brand={_show(brand)}", GOOGLE_MERCHANT),
                        _page("sku", "sku", "recommended", bool(sku), f"sku={_show(sku)}", GOOGLE_MERCHANT),
                        _page("identifier", "gtin 或 mpn", "recommended", bool(identifier), f"gtin={_show(snapshot.get('gtin'))}; mpn={_show(snapshot.get('mpn'))}", GOOGLE_MERCHANT),
                        _page("availability", "availability", "recommended", bool(availability), f"availability={_show(availability)}", GOOGLE_MERCHANT),
                        _page("itemCondition", "itemCondition", "recommended", bool(condition), f"itemCondition={_show(condition)}", GOOGLE_MERCHANT),
                        _page("shippingDetails", "shippingDetails", "recommended", shipping, "有 shippingDetails" if shipping else "没有 shippingDetails", GOOGLE_MERCHANT),
                        _page("hasMerchantReturnPolicy", "hasMerchantReturnPolicy", "recommended", returns, "有退货政策标记" if returns else "没有 hasMerchantReturnPolicy", GOOGLE_MERCHANT),
                    ],
                ),
                _protocol(
                    "ucp",
                    "Universal Commerce Protocol",
                    GOOGLE_UCP,
                    "Google 的 UCP 结账要商家提供 REST checkout session API。本次只记录 /.well-known/ucp 是否返回了清单，没有调用结账接口。",
                    [
                        _ucp_field(snapshot),
                        _unchecked("native_checkout", "native checkout API", "required", "api", "没有调用创建 checkout session 的接口。", GOOGLE_UCP),
                    ],
                ),
                _protocol(
                    "ap2",
                    "Agent Payments Protocol",
                    AP2_SPEC,
                    "AP2 规范写明它兼容 UCP，并用 Checkout Mandate 与 Payment Mandate 做支付授权。本次没有验证任何签名凭证。缺少这些凭证不等于商品页不合格。",
                    [
                        _unchecked("mandates", "Checkout / Payment Mandate", "required", "api", "没有看到或验证 mandate。商品页通常不会公开这些凭证。", AP2_SPEC),
                    ],
                ),
            ],
        ),
        _vendor(
            "xai",
            "xAI / Grok",
            False,
            "已核对 xAI Web Search 文档。该页只说明 Grok 可以搜索并浏览网页，没有公布 User-Agent、robots token、IP 段或购物字段。第三方日志里的名字没有写进目录。",
            [XAI_SEARCH],
            [],
            [
                _protocol(
                    "crawler",
                    "爬虫与购物字段",
                    XAI_SEARCH,
                    "没有官方爬虫身份，也没有可引用的商品字段表。就绪结果是未知，不是失败。",
                    [],
                    verified=True,
                )
            ],
        ),
        _vendor(
            "perplexity",
            "Perplexity",
            True,
            "PerplexityBot 与 Perplexity-User 以官方爬虫文档为准。Merchant Program 的公告没有公布字段表，所以不编造 feed 必填项。",
            [PERPLEXITY_CRAWLERS, PERPLEXITY_MERCHANT],
            _crawlers(
                snapshot,
                [
                    {"token": "PerplexityBot", "role": "搜索索引", "affects": True, "verified": True, "source": PERPLEXITY_CRAWLERS},
                    {"token": "Perplexity-User", "role": "用户触发抓取", "affects": True, "verified": True, "source": PERPLEXITY_CRAWLERS},
                ],
            ),
            [
                _protocol(
                    "merchant_program",
                    "Perplexity Merchant Program",
                    PERPLEXITY_MERCHANT,
                    "2024-11-18 的公告说大型零售商可以提交商品规格，并提到 Buy with Pro。公告没有列出字段名或文件格式，本次只核对爬虫，不把缺字段当成不合规。",
                    [],
                    verified=True,
                )
            ],
        ),
        _vendor(
            "microsoft",
            "Microsoft Copilot / Bing",
            True,
            "Bingbot 以 Bing Webmaster 的爬虫页为准。购物字段来自 Microsoft Advertising 的 AI shopping 指南，那里把标题、描述、GTIN/MPN、库存和价格称为最重要的起点，但不是一份会拒收的 schema 表，所以标成推荐。Merchant Center 的 feed 文件本身没有下载。",
            [BING_CRAWLERS, MS_SHOPPING],
            _crawlers(
                snapshot,
                [
                    {"token": "Bingbot", "role": "搜索索引", "affects": True, "verified": True, "source": BING_CRAWLERS},
                ],
            ),
            [
                _protocol(
                    "merchant_center",
                    "Microsoft Merchant Center 指南",
                    MS_SHOPPING,
                    "指南要求把完整目录送到 Merchant Center，并写明这些字段最影响 AI 推荐。本次只用页面上已经解析到的值对照，没有读取 Merchant Center。",
                    [
                        _page("title", "title", "recommended", bool(name), f"title={_show(name)}", MS_SHOPPING),
                        _page("description", "description", "recommended", bool(description), f"description={_show(description)}", MS_SHOPPING),
                        _page("gtin_mpn", "GTIN 或 MPN", "recommended", bool(identifier), f"gtin={_show(snapshot.get('gtin'))}; mpn={_show(snapshot.get('mpn'))}", MS_SHOPPING),
                        _page("availability", "availability", "recommended", bool(availability), f"availability={_show(availability)}", MS_SHOPPING),
                        _page("price", "price", "recommended", bool(price and currency), f"price={_show(price)} {_show(currency) if currency else ''}".strip(), MS_SHOPPING),
                        _unchecked("feed_file", "Merchant Center feed", "required", "feed", "没有下载或查询 Merchant Center 里的 feed。", MS_SHOPPING),
                    ],
                )
            ],
        ),
        _vendor(
            "anthropic",
            "Anthropic",
            True,
            "ClaudeBot、Claude-SearchBot、Claude-User 的名字来自 Anthropic 帮助中心。该页没有给出完整 HTTP User-Agent 或 IP 列表，也没有商品 feed 字段。帮助中心不是第三方转载，但探针 UA 只含 token，因此目录里 example_ua_official 仍为 false。",
            [ANTHROPIC_BOTS],
            _crawlers(
                snapshot,
                [
                    {"token": "ClaudeBot", "role": "训练", "affects": False, "verified": True, "source": ANTHROPIC_BOTS},
                    {"token": "Claude-SearchBot", "role": "搜索", "affects": True, "verified": True, "source": ANTHROPIC_BOTS},
                    {"token": "Claude-User", "role": "用户触发抓取", "affects": True, "verified": True, "source": ANTHROPIC_BOTS},
                ],
            ),
            [
                _protocol(
                    "fields",
                    "商品字段",
                    ANTHROPIC_BOTS,
                    "帮助中心只说明如何用 robots.txt 管理这三个机器人，没有列出购物必填字段。",
                    [],
                    verified=True,
                )
            ],
        ),
        _vendor(
            "amazon",
            "Amazon",
            True,
            "Amazonbot、Amzn-SearchBot、Amzn-User 以 Amazon 开发者文档为准。文档没有列出购物 feed 字段。Amazonbot 可能用于训练，不计入就绪；Amzn-User 可能不遵守全部 robots 规则。",
            [AMAZON_BOTS],
            _crawlers(
                snapshot,
                [
                    {"token": "Amazonbot", "role": "产品改进 / 可能训练", "affects": False, "verified": True, "source": AMAZON_BOTS},
                    {"token": "Amzn-SearchBot", "role": "搜索", "affects": True, "verified": True, "source": AMAZON_BOTS},
                    {"token": "Amzn-User", "role": "用户触发抓取", "affects": True, "verified": True, "source": AMAZON_BOTS},
                ],
            ),
            [
                _protocol(
                    "fields",
                    "商品字段",
                    AMAZON_BOTS,
                    "已核对的 Amazonbot 文档只讲爬虫控制与校验，没有商品字段表。",
                    [],
                    verified=True,
                )
            ],
        ),
    ]
    state = snapshot.get("page_state") or "ok"
    for vendor in vendors:
        vendor["page_access"] = {"state": state, "status": snapshot.get("page_status")}
        if state != "ok":
            _mark_unread(vendor, state)
    return vendors


def _mark_unread(vendor: dict, state: str) -> None:
    """The product page was not read, so its fields are unchecked, not missing.

    A rate limit or server error leaves readiness unknown. A page that refuses
    or hides itself (403, challenge, 404) is a real gap for every agent.
    """
    for protocol in vendor["protocols"]:
        changed = False
        for field in protocol["fields"]:
            if field["scope"] == "page" and field["id"] != "well_known":
                field["status"] = "not_checked"
                field["evidence"] = UNREAD_EVIDENCE
                changed = True
        if changed and not any(field["status"] in {"present", "missing"} for field in protocol["fields"]):
            protocol["result"] = "not_checked"
            protocol["result_label"] = READINESS_LABEL["not_checked"]
    blocked = any(row["status"] == "blocked" and row["affects_readiness"] for row in vendor["crawlers"])
    readiness = "unknown" if state in TRANSIENT_STATES and not blocked else "gaps"
    vendor["readiness"] = readiness
    vendor["readiness_label"] = READINESS_LABEL[readiness]


def _ucp_field(snapshot: dict) -> dict:
    ucp = snapshot.get("ucp")
    if ucp:
        services = ", ".join(ucp.get("services") or []) or "无"
        return _page(
            "well_known",
            "/.well-known/ucp",
            "recommended",
            True,
            f"version={ucp.get('version') or '未知'}；services={services}",
            GOOGLE_UCP,
        )
    status = snapshot.get("ucp_status")
    return _page(
        "well_known",
        "/.well-known/ucp",
        "recommended",
        False,
        f"没有解析到 UCP 清单（HTTP {status or '无'}）。这只说明该 URL 这次没返回清单。",
        GOOGLE_UCP,
    )


def _vendor(vendor_id, name, verified, summary, sources, crawlers, protocols) -> dict:
    readiness = _rollup(crawlers, protocols)
    return {
        "id": vendor_id,
        "name": name,
        "verified": verified,
        "checked_on": CHECKED_ON,
        "readiness": readiness,
        "readiness_label": READINESS_LABEL[readiness],
        "summary": summary,
        "sources": sources,
        "crawlers": crawlers,
        "protocols": protocols,
    }
