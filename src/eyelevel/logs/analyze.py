"""Analyze access logs and live events for AI crawlers, page exposure, and AI referrals."""

from __future__ import annotations

import ipaddress
import json
import re
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

import httpx

from eyelevel.bots import load_bots, match_bot
from eyelevel.i18n import localize, normalize_lang
from eyelevel.logs.report import render_log_markdown

COMBINED = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] "(?P<method>[A-Z]+) (?P<url>\S+) [^"]*" '
    r'(?P<status>\d{3}) (?P<bytes>\S+) "(?P<referer>[^"]*)" "(?P<ua>[^"]*)"(?:\s+"(?P<sig>[^"]*)")?\s*$'
)
IP_KEYS = ("clientip", "remote_addr", "true_client_ip", "cf_connecting_ip", "ip")
UA_KEYS = ("clientrequestuseragent", "http_user_agent", "user_agent", "useragent", "ua")
URL_KEYS = ("clientrequesturi", "request_uri", "uri", "path", "url")
STATUS_KEYS = ("edgeresponsestatus", "status", "response_status", "http_status")
REFERER_KEYS = ("clientrequestreferer", "http_referer", "referer", "referrer")
SIG_AGENT_KEYS = ("signature_agent", "signatureagent", "http_signature_agent", "clientrequestsignatureagent")
TS_KEYS = ("edgestarttimestamp", "timestamp", "time", "ts", "datetime", "time_iso8601", "date")
BYTES_KEYS = ("edgeresponsebytes", "body_bytes_sent", "bytes", "bytes_sent", "size")

PRODUCT_PATH_RE = re.compile(
    r"(?:^|/)(?:products?|items?|goods|p|dp|catalog/product)/[^/?#]+",
    re.IGNORECASE,
)
STATIC_ASSET_RE = re.compile(
    r"\.(?:js|mjs|css|map|png|jpe?g|gif|webp|avif|svg|ico|woff2?|ttf|eot|otf|mp4|webm|pdf)(?:$|\?)",
    re.IGNORECASE,
)
SIG_AGENT_URL_RE = re.compile(r'https?://[^\s",;>]+', re.IGNORECASE)

AI_REFERRAL_DOMAINS: tuple[tuple[str, str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("openai", "ChatGPT / OpenAI", ("chatgpt.com", "chat.openai.com", "openai.com"), ("chatgpt.com", "chatgpt", "openai")),
    ("perplexity", "Perplexity", ("perplexity.ai",), ("perplexity", "perplexity.ai")),
    ("google_ai", "Google Gemini", ("gemini.google.com", "bard.google.com", "aistudio.google.com"), ("gemini", "gemini.google.com")),
    ("anthropic", "Claude / Anthropic", ("claude.ai", "anthropic.com"), ("claude", "claude.ai", "anthropic")),
    ("microsoft", "Microsoft Copilot", ("copilot.microsoft.com", "edgeservices.bing.com"), ("copilot", "copilot.microsoft.com")),
    ("xai", "Grok / xAI", ("grok.com", "x.ai"), ("grok", "grok.com", "xai")),
    ("meta_ai", "Meta AI", ("meta.ai",), ("meta.ai", "meta_ai")),
)

KNOWN_SIGNED_AGENTS: tuple[tuple[str, str, str], ...] = (
    ("chatgpt.com", "chatgpt-agent", "OpenAI"),
    ("openai.com", "chatgpt-agent", "OpenAI"),
    ("perplexity.ai", "perplexity-agent", "Perplexity"),
    ("claude.ai", "claude-agent", "Anthropic"),
    ("anthropic.com", "claude-agent", "Anthropic"),
)

LOG_DISCLAIMER = (
    "核对的是日志里的来源 IP 是否落在运营商公布的地址段内。没有做反向 DNS。"
    "目录里 verified=false 的机器人，即使 IP 落在来源清单内，也不会标成已核实。"
)


class IpRangeCache:
    """Thread-safe TTL cache for official crawler IP prefix lists."""

    def __init__(self, ttl_s: float = 6 * 3600.0, error_ttl_s: float = 300.0) -> None:
        self._ttl_s = ttl_s
        self._error_ttl_s = error_ttl_s
        self._lock = threading.Lock()
        self._entries: dict[str, tuple[float, list, bool, str | None]] = {}

    def get(self, url: str, *, fetch_text=None) -> tuple[list, bool, str | None]:
        if fetch_text is not None:
            return _load_networks(url, fetch_text)
        now = time.monotonic()
        with self._lock:
            cached = self._entries.get(url)
            if cached and cached[0] > now:
                return cached[1], cached[2], cached[3]
        nets, ok, error = _load_networks(url, _fetch_text)
        ttl = self._ttl_s if ok else self._error_ttl_s
        with self._lock:
            self._entries[url] = (time.monotonic() + ttl, nets, ok, error)
        return nets, ok, error

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


ip_cache = IpRangeCache()


def _load_networks(url: str, fetcher) -> tuple[list, bool, str | None]:
    try:
        payload = fetcher(url)
        head = (payload or "").lstrip()[:64].lower()
        if head.startswith("<!doctype") or head.startswith("<html"):
            return [], False, "IP list URL returned HTML instead of JSON"
        prefixes = _prefixes(payload)
        nets = []
        for prefix in prefixes:
            try:
                nets.append(ipaddress.ip_network(prefix, strict=False))
            except ValueError:
                continue
        return nets, True, None
    except Exception as exc:  # keep the rest of the log usable
        return [], False, str(exc)


def normalize_url_path(url: str | None) -> str:
    """Normalize a URL or path to a clean path for exposure grouping."""
    raw = (url or "").strip()
    if not raw:
        return "/"
    if raw.startswith(("http://", "https://")):
        parsed = urlparse(raw)
        path = parsed.path or "/"
    else:
        path = raw.split("?", 1)[0].split("#", 1)[0]
        if not path.startswith("/"):
            path = "/" + path
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    return path[:512]


def is_product_url(url_or_path: str | None) -> bool:
    """Heuristic check for product detail URLs, excluding static assets."""
    path = normalize_url_path(url_or_path)
    if STATIC_ASSET_RE.search(path):
        return False
    return bool(PRODUCT_PATH_RE.search(path))


def is_blocked_status(status: int | None) -> bool:
    if status is None:
        return False
    return status in (401, 403, 429) or 500 <= status <= 599


def is_ok_status(status: int | None) -> bool:
    if status is None:
        return False
    return 200 <= status < 400


def parse_timestamp(value) -> str | None:
    """Parse common log timestamps (Nginx CLF, ISO-8601, epoch s/ms/ns) into UTC ISO-8601."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        num = float(value)
        if num > 1e17:  # nanoseconds (e.g. Cloudflare Logpush EdgeStartTimestamp)
            num /= 1e9
        elif num > 1e14:  # microseconds
            num /= 1e6
        elif num > 1e11:  # milliseconds
            num /= 1e3
        if num <= 0:
            return None
        try:
            dt = datetime.fromtimestamp(num, tz=timezone.utc)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except (OSError, OverflowError, ValueError):
            return None
    text = str(value).strip()
    if not text:
        return None
    if text.isdigit():
        return parse_timestamp(int(text))
    # Nginx / Apache CLF: 30/Nov/2026:00:00:00 +0000
    for fmt in ("%d/%b/%Y:%H:%M:%S %z", "%d/%b/%Y:%H:%M:%S"):
        try:
            dt = datetime.strptime(text, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            pass
    # ISO-8601
    try:
        iso = text.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def match_ai_referral(referer: str | None, url: str | None = None) -> dict | None:
    """Identify human traffic referred by AI answer engines via Referer host or utm_source."""
    ref = (referer or "").strip()
    if ref and ref != "-":
        parsed = urlparse(ref if "://" in ref else f"https://{ref}")
        host = (parsed.hostname or "").lower()
        if host:
            for source_id, label, domains, _ in AI_REFERRAL_DOMAINS:
                if any(host == domain or host.endswith("." + domain) for domain in domains):
                    return {"id": source_id, "label": label, "matched_by": "referer", "host": host}
    raw_url = (url or "").strip()
    if "?" in raw_url:
        query = parse_qs(urlparse(raw_url).query)
        utms = [v.strip().lower() for v in query.get("utm_source", []) if v.strip()]
        for utm in utms:
            for source_id, label, _, tokens in AI_REFERRAL_DOMAINS:
                if utm in tokens:
                    return {"id": source_id, "label": label, "matched_by": "utm_source", "host": utm}
    return None


def match_signed_agent(signature_agent: str | None) -> dict | None:
    """Identify RFC 9421 Signature-Agent declarations (e.g. OpenAI Cloud Browser / ChatGPT Agent)."""
    raw = (signature_agent or "").strip()
    if not raw or raw == "-":
        return None
    url_match = SIG_AGENT_URL_RE.search(raw)
    candidate = url_match.group(0) if url_match else raw.strip('"\' ')
    parsed = urlparse(candidate if "://" in candidate else f"https://{candidate}")
    host = (parsed.hostname or "").lower()
    if not host or "." not in host:
        return None
    for domain, bot_id, operator in KNOWN_SIGNED_AGENTS:
        if host == domain or host.endswith("." + domain):
            return {
                "id": bot_id,
                "operator": operator,
                "purpose": "agent_browser",
                "verified": True,
                "ip_list_url": None,
                "signature_host": host,
            }
    return {
        "id": f"signed-agent:{host}",
        "operator": host,
        "purpose": "agent_browser",
        "verified": False,
        "ip_list_url": None,
        "signature_host": host,
    }


def verify_ip_against_bot(
    ip: str | None,
    bot: dict,
    *,
    networks: dict[str, list] | None = None,
    fetch_text=None,
) -> tuple[str, str]:
    """Verify whether an event's source IP falls within the bot's published official IP range."""
    url = bot.get("ip_list_url")
    if not url:
        return "ua_only", "目录里没有这个机器人的官方 IP 清单，只按 UA 认出。"
    if networks is not None and url in networks:
        nets = networks.get(url)
    else:
        nets, ok, _ = ip_cache.get(url, fetch_text=fetch_text)
        if not ok:
            return "ua_only", "IP 清单没有取到，不能判断是不是伪造 UA。"
    if not nets:
        return "ua_only", "IP 清单没有取到，不能判断是不是伪造 UA。"
    if not ip:
        return "ua_only", "日志里没有记录来源 IP，只按 UA 认出。"
    try:
        addr = ipaddress.ip_address(ip.strip())
    except ValueError:
        return "ua_only", f"日志里的地址无法解析：{ip}"
    inside = any(addr in net for net in nets)
    if inside and bot.get("verified"):
        return "verified", "UA 匹配，且来源 IP 在已核实条目公布的地址段内。"
    if inside:
        return "range_match_unverified", "来源 IP 在所引清单的地址段内，但该目录条目本身未核实，所以不标成已核实。"
    return "spoofed", "UA 匹配，但来源 IP 不在已公布的地址段内。"


def analyze_log(text: str, *, bots: list[dict] | None = None, fetch_text=None, lang: str = "en") -> dict:
    catalog = bots if bots is not None else load_bots()
    summary = {
        "lines_read": 0,
        "lines_parsed": 0,
        "lines_skipped": 0,
        "ai_hits": 0,
        "verified": 0,
        "spoofed": 0,
        "ua_only": 0,
        "range_match_unverified": 0,
        "signed_agents": 0,
        "ok_hits": 0,
        "blocked_hits": 0,
        "unique_urls": 0,
        "product_urls": 0,
        "ai_referrals": 0,
    }
    parsed_hits = []
    referral_rows = []
    for line in text.splitlines():
        summary["lines_read"] += 1
        if not line.strip():
            continue
        row = parse_log_line(line)
        if row is None:
            summary["lines_skipped"] += 1
            continue
        summary["lines_parsed"] += 1
        bot = match_bot(row["ua"], catalog) if row.get("ua") else None
        if bot:
            summary["ai_hits"] += 1
            parsed_hits.append({**row, "bot": bot, "match_kind": "bot"})
            continue
        signed = match_signed_agent(row.get("signature_agent"))
        if signed:
            summary["ai_hits"] += 1
            parsed_hits.append({**row, "bot": signed, "match_kind": "signed_agent"})
            continue
        referral = match_ai_referral(row.get("referer"), row.get("url"))
        if referral:
            summary["ai_referrals"] += 1
            referral_rows.append({**row, "referral": referral})

    needed = []
    seen_urls = set()
    for hit in parsed_hits:
        url = hit["bot"].get("ip_list_url")
        if url and url not in seen_urls:
            seen_urls.add(url)
            needed.append((hit["bot"]["id"], url))
    networks: dict[str, list] = {}
    ip_lists = []
    for bot_id, url in needed:
        nets, ok, error = ip_cache.get(url, fetch_text=fetch_text)
        networks[url] = nets if ok else []
        ip_lists.append({"bot_id": bot_id, "url": url, "ok": ok, "prefix_count": len(nets), "error": error})

    hits = []
    by_bot: dict[str, dict] = {}
    bot_urls: dict[str, set[str]] = {}
    pages: dict[str, dict] = {}
    blocked_map: dict[tuple[str, str, int], dict] = {}
    timeline_map: dict[str, dict] = {}
    crawled_urls: set[str] = set()
    crawled_product_urls: set[str] = set()

    def _page_bucket(path: str) -> dict:
        return pages.setdefault(
            path,
            {
                "path": path,
                "is_product": is_product_url(path),
                "crawler_hits": 0,
                "verified_hits": 0,
                "blocked_hits": 0,
                "ai_referrals": 0,
                "bots": Counter(),
                "referral_sources": Counter(),
                "statuses": Counter(),
                "last_seen": None,
            },
        )

    def _timeline_bucket(ts: str | None) -> dict | None:
        if not ts:
            return None
        day = ts[:10]
        return timeline_map.setdefault(
            day,
            {"day": day, "crawler_hits": 0, "verified_hits": 0, "blocked_hits": 0, "ai_referrals": 0},
        )

    for item in parsed_hits:
        bot = item["bot"]
        if item["match_kind"] == "signed_agent":
            verdict = "signed_agent"
            reason = "请求头携带 Signature-Agent 标识；离线日志未校验证书签名，仅记录声明身份。"
            summary["signed_agents"] += 1
        else:
            verdict, reason = verify_ip_against_bot(item["ip"], bot, networks=networks)
            summary[verdict] += 1

        status = item["status"]
        ok_flag = is_ok_status(status)
        blocked_flag = is_blocked_status(status)
        if ok_flag:
            summary["ok_hits"] += 1
        if blocked_flag:
            summary["blocked_hits"] += 1

        path = normalize_url_path(item["url"])
        prod = is_product_url(path)
        crawled_urls.add(path)
        if prod:
            crawled_product_urls.add(path)

        ts = item.get("ts")
        bucket = by_bot.setdefault(
            bot["id"],
            {
                "id": bot["id"],
                "operator": bot["operator"],
                "purpose": bot.get("purpose") or "unknown",
                "verified_catalog": bool(bot.get("verified")),
                "hits": 0,
                "verified": 0,
                "spoofed": 0,
                "ua_only": 0,
                "range_match_unverified": 0,
                "signed_agent": 0,
                "ok_hits": 0,
                "blocked_hits": 0,
                "unique_urls": 0,
                "last_seen": None,
                "statuses": Counter(),
            },
        )
        bucket["hits"] += 1
        bucket[verdict] += 1
        if ok_flag:
            bucket["ok_hits"] += 1
        if blocked_flag:
            bucket["blocked_hits"] += 1
        bucket["statuses"][str(status)] += 1
        if ts and (bucket["last_seen"] is None or ts > bucket["last_seen"]):
            bucket["last_seen"] = ts
        bot_urls.setdefault(bot["id"], set()).add(path)

        page = _page_bucket(path)
        page["crawler_hits"] += 1
        if verdict == "verified":
            page["verified_hits"] += 1
        if blocked_flag:
            page["blocked_hits"] += 1
        page["bots"][bot["id"]] += 1
        page["statuses"][str(status)] += 1
        if ts and (page["last_seen"] is None or ts > page["last_seen"]):
            page["last_seen"] = ts

        if blocked_flag and status is not None:
            bkey = (bot["id"], path, status)
            alert = blocked_map.setdefault(
                bkey,
                {
                    "bot_id": bot["id"],
                    "operator": bot["operator"],
                    "path": path,
                    "is_product": prod,
                    "status": status,
                    "hits": 0,
                    "verified_hits": 0,
                    "last_seen": None,
                },
            )
            alert["hits"] += 1
            if verdict == "verified":
                alert["verified_hits"] += 1
            if ts and (alert["last_seen"] is None or ts > alert["last_seen"]):
                alert["last_seen"] = ts

        tday = _timeline_bucket(ts)
        if tday is not None:
            tday["crawler_hits"] += 1
            if verdict == "verified":
                tday["verified_hits"] += 1
            if blocked_flag:
                tday["blocked_hits"] += 1

        hits.append(
            {
                "ts": ts,
                "ip": item["ip"],
                "url": item["url"],
                "path": path,
                "is_product": prod,
                "status": status,
                "ua": item["ua"],
                "referer": item.get("referer") or "",
                "signature_agent": item.get("signature_agent") or "",
                "bot_id": bot["id"],
                "operator": bot["operator"],
                "catalog_verified": bool(bot.get("verified")),
                "verdict": verdict,
                "reason": reason,
            }
        )

    by_referral_map: dict[str, dict] = {}
    referral_urls_map: dict[str, set[str]] = {}
    referral_prod_map: dict[str, set[str]] = {}
    for item in referral_rows:
        ref = item["referral"]
        path = normalize_url_path(item["url"])
        prod = is_product_url(path)
        ts = item.get("ts")
        source_id = ref["id"]
        rb = by_referral_map.setdefault(
            source_id,
            {
                "source": source_id,
                "label": ref["label"],
                "clicks": 0,
                "unique_urls": 0,
                "product_urls": 0,
                "last_seen": None,
            },
        )
        rb["clicks"] += 1
        if ts and (rb["last_seen"] is None or ts > rb["last_seen"]):
            rb["last_seen"] = ts
        referral_urls_map.setdefault(source_id, set()).add(path)
        if prod:
            referral_prod_map.setdefault(source_id, set()).add(path)

        page = _page_bucket(path)
        page["ai_referrals"] += 1
        page["referral_sources"][source_id] += 1
        if ts and (page["last_seen"] is None or ts > page["last_seen"]):
            page["last_seen"] = ts

        tday = _timeline_bucket(ts)
        if tday is not None:
            tday["ai_referrals"] += 1

    summary["unique_urls"] = len(crawled_urls)
    summary["product_urls"] = len(crawled_product_urls)

    by_bot_list = []
    for bot_id, bucket in by_bot.items():
        bucket["statuses"] = dict(bucket["statuses"])
        bucket["unique_urls"] = len(bot_urls.get(bot_id) or ())
        by_bot_list.append(bucket)
    by_bot_list.sort(key=lambda b: (-b["hits"], b["id"]))

    top_pages = []
    for page in pages.values():
        top_pages.append(
            {
                "path": page["path"],
                "is_product": page["is_product"],
                "crawler_hits": page["crawler_hits"],
                "verified_hits": page["verified_hits"],
                "blocked_hits": page["blocked_hits"],
                "ai_referrals": page["ai_referrals"],
                "bots": [bot_id for bot_id, _ in page["bots"].most_common(8)],
                "referral_sources": [src for src, _ in page["referral_sources"].most_common(6)],
                "statuses": dict(page["statuses"]),
                "last_seen": page["last_seen"],
            }
        )
    top_pages.sort(key=lambda p: (-(p["crawler_hits"] + p["ai_referrals"]), -p["verified_hits"], p["path"]))

    blocked_alerts = sorted(blocked_map.values(), key=lambda a: (-a["hits"], a["bot_id"], a["path"]))[:20]

    by_referral = []
    for source_id, rb in by_referral_map.items():
        rb["unique_urls"] = len(referral_urls_map.get(source_id) or ())
        rb["product_urls"] = len(referral_prod_map.get(source_id) or ())
        by_referral.append(rb)
    by_referral.sort(key=lambda r: (-r["clicks"], r["source"]))

    timeline = sorted(timeline_map.values(), key=lambda item: item["day"])

    report = {
        "product": "EyeLevel",
        "kind": "logs",
        "disclaimer": LOG_DISCLAIMER,
        "summary": summary,
        "ip_lists": ip_lists,
        "by_bot": by_bot_list,
        "exposure": {
            "unique_urls_crawled": len(crawled_urls),
            "product_urls_crawled": len(crawled_product_urls),
            "top_pages": top_pages[:30],
            "blocked_alerts": blocked_alerts,
            "by_referral": by_referral,
            "timeline": timeline,
        },
        "hits": hits[:1000],
        "hits_truncated": len(hits) > 1000,
    }
    chosen = normalize_lang(lang)
    report["markdown"] = render_log_markdown(report)
    return localize(report, chosen)


def _fetch_text(url: str) -> str:
    response = httpx.get(url, timeout=12.0, follow_redirects=True, headers={"User-Agent": "EyeLevel/0.1 log-audit"})
    response.raise_for_status()
    return response.text


def _prefixes(payload: str) -> list[str]:
    data = json.loads(payload)
    raw = []
    if isinstance(data, dict):
        raw = data.get("prefixes") or data.get("ipRanges") or data.get("ips") or []
    elif isinstance(data, list):
        raw = data
    prefixes = []
    for item in raw:
        if isinstance(item, str):
            prefixes.append(item)
        elif isinstance(item, dict):
            for key in ("ipv4Prefix", "ipv6Prefix", "ip_prefix", "ipv6_prefix", "prefix", "cidr", "ip"):
                if item.get(key):
                    prefixes.append(str(item[key]))
    return prefixes


def parse_log_line(line: str) -> dict | None:
    stripped = line.strip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            return None
        if not isinstance(data, dict):
            return None
        lowered = {str(key).lower().replace("-", "_"): value for key, value in data.items()}
        headers = lowered.get("headers") or lowered.get("request_headers")
        headers_lower = (
            {str(k).lower().replace("-", "_"): v for k, v in headers.items()}
            if isinstance(headers, dict)
            else {}
        )
        ip = _first(lowered, IP_KEYS)
        ua = _first(lowered, UA_KEYS) or _first(headers_lower, ("user_agent",))
        url = _first(lowered, URL_KEYS)
        status = _first(lowered, STATUS_KEYS)
        referer = _first(lowered, REFERER_KEYS) or _first(headers_lower, ("referer", "referrer"))
        signature_agent = _first(lowered, SIG_AGENT_KEYS) or _first(headers_lower, ("signature_agent",))
        ts = parse_timestamp(_first(lowered, TS_KEYS))
        raw_bytes = _first(lowered, BYTES_KEYS)
        request = lowered.get("request")
        if not url and isinstance(request, str):
            parts = request.split()
            if len(parts) >= 2:
                url = parts[1]
        if not ip and not url:
            return None
        if not ua and not signature_agent and not referer:
            return None
        return {
            "ip": str(ip or ""),
            "ua": str(ua or ""),
            "url": str(url or ""),
            "status": _status(status),
            "referer": "" if str(referer or "") == "-" else str(referer or ""),
            "signature_agent": "" if str(signature_agent or "") == "-" else str(signature_agent or ""),
            "ts": ts,
            "bytes": _status(raw_bytes),
        }
    match = COMBINED.match(stripped)
    if not match:
        return None
    referer = match.group("referer") or ""
    sig = match.group("sig") or ""
    return {
        "ip": match.group("ip"),
        "ua": match.group("ua"),
        "url": match.group("url"),
        "status": int(match.group("status")),
        "referer": "" if referer == "-" else referer,
        "signature_agent": "" if sig == "-" else sig,
        "ts": parse_timestamp(match.group("ts")),
        "bytes": _status(match.group("bytes")),
    }


# Keep private alias for internal callers
_parse_line = parse_log_line


def _first(data: dict, keys: tuple[str, ...]):
    for key in keys:
        if data.get(key) not in (None, ""):
            return data[key]
    return None


def _status(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
