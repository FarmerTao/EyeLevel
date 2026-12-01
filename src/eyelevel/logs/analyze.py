"""Compare access-log user agents with the catalog and published IP ranges."""

from __future__ import annotations

import ipaddress
import json
import re
from collections import Counter

import httpx

from eyelevel.bots import load_bots, match_bot
from eyelevel.i18n import localize, normalize_lang
from eyelevel.logs.report import render_log_markdown

COMBINED = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[[^\]]+\] "(?P<method>[A-Z]+) (?P<url>\S+) [^"]*" (?P<status>\d{3}) \S+ "(?P<referer>[^"]*)" "(?P<ua>.*)"\s*$'
)
IP_KEYS = ("clientip", "remote_addr", "true_client_ip", "cf_connecting_ip", "ip")
UA_KEYS = ("clientrequestuseragent", "http_user_agent", "user_agent", "useragent", "ua")
URL_KEYS = ("clientrequesturi", "request_uri", "uri", "path", "url")
STATUS_KEYS = ("edgeresponsestatus", "status", "response_status", "http_status")
LOG_DISCLAIMER = (
    "核对的是日志里的来源 IP 是否落在运营商公布的地址段内。没有做反向 DNS。"
    "目录里 verified=false 的机器人，即使 IP 落在来源清单内，也不会标成已核实。"
)


def analyze_log(text: str, *, bots: list[dict] | None = None, fetch_text=None, lang: str = "en") -> dict:
    catalog = bots if bots is not None else load_bots()
    fetcher = fetch_text or _fetch_text
    summary = {
        "lines_read": 0,
        "lines_parsed": 0,
        "lines_skipped": 0,
        "ai_hits": 0,
        "verified": 0,
        "spoofed": 0,
        "ua_only": 0,
        "range_match_unverified": 0,
    }
    parsed_hits = []
    for line in text.splitlines():
        summary["lines_read"] += 1
        if not line.strip():
            continue
        row = _parse_line(line)
        if row is None:
            summary["lines_skipped"] += 1
            continue
        summary["lines_parsed"] += 1
        bot = match_bot(row["ua"], catalog)
        if not bot:
            continue
        summary["ai_hits"] += 1
        parsed_hits.append({**row, "bot": bot})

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
        try:
            payload = fetcher(url)
            prefixes = _prefixes(payload)
            nets = []
            for prefix in prefixes:
                try:
                    nets.append(ipaddress.ip_network(prefix, strict=False))
                except ValueError:
                    continue
            networks[url] = nets
            ip_lists.append({"bot_id": bot_id, "url": url, "ok": True, "prefix_count": len(nets), "error": None})
        except Exception as exc:  # keep the rest of the log usable
            networks[url] = []
            ip_lists.append({"bot_id": bot_id, "url": url, "ok": False, "prefix_count": 0, "error": str(exc)})

    hits = []
    by_bot: dict[str, dict] = {}
    for item in parsed_hits:
        bot = item["bot"]
        verdict, reason = _verdict(item["ip"], bot, networks)
        summary[verdict] += 1
        bucket = by_bot.setdefault(
            bot["id"],
            {
                "id": bot["id"],
                "operator": bot["operator"],
                "verified_catalog": bot["verified"],
                "hits": 0,
                "verified": 0,
                "spoofed": 0,
                "ua_only": 0,
                "range_match_unverified": 0,
                "statuses": Counter(),
            },
        )
        bucket["hits"] += 1
        bucket[verdict] += 1
        bucket["statuses"][str(item["status"])] += 1
        hits.append(
            {
                "ip": item["ip"],
                "url": item["url"],
                "status": item["status"],
                "ua": item["ua"],
                "bot_id": bot["id"],
                "operator": bot["operator"],
                "catalog_verified": bot["verified"],
                "verdict": verdict,
                "reason": reason,
            }
        )
    by_bot_list = []
    for bucket in by_bot.values():
        bucket["statuses"] = dict(bucket["statuses"])
        by_bot_list.append(bucket)
    report = {
        "product": "EyeLevel",
        "kind": "logs",
        "disclaimer": LOG_DISCLAIMER,
        "summary": summary,
        "ip_lists": ip_lists,
        "by_bot": by_bot_list,
        "hits": hits[:1000],
        "hits_truncated": len(hits) > 1000,
    }
    chosen = normalize_lang(lang)
    report["markdown"] = render_log_markdown(report)
    return localize(report, chosen)


def _verdict(ip: str, bot: dict, networks: dict[str, list]) -> tuple[str, str]:
    url = bot.get("ip_list_url")
    if not url:
        return "ua_only", "目录里没有这个机器人的官方 IP 清单，只按 UA 认出。"
    nets = networks.get(url)
    if nets is None or (url in networks and not nets and not _list_ok(url, networks)):
        return "ua_only", "IP 清单没有取到，不能判断是不是伪造 UA。"
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return "ua_only", f"日志里的地址无法解析：{ip}"
    inside = any(addr in net for net in nets)
    if not nets:
        return "ua_only", "IP 清单为空或没有取到，不能判断。"
    if inside and bot.get("verified"):
        return "verified", "UA 匹配，且来源 IP 在已核实条目公布的地址段内。"
    if inside:
        return "range_match_unverified", "来源 IP 在所引清单的地址段内，但该目录条目本身未核实，所以不标成已核实。"
    return "spoofed", "UA 匹配，但来源 IP 不在已公布的地址段内。"


def _list_ok(url, networks) -> bool:
    return bool(networks.get(url))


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
            for key in ("ipv4Prefix", "ipv6Prefix", "prefix", "cidr", "ip"):
                if item.get(key):
                    prefixes.append(str(item[key]))
    return prefixes


def _parse_line(line: str) -> dict | None:
    stripped = line.strip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            return None
        if not isinstance(data, dict):
            return None
        lowered = {str(key).lower().replace("-", "_"): value for key, value in data.items()}
        ip = _first(lowered, IP_KEYS)
        ua = _first(lowered, UA_KEYS)
        url = _first(lowered, URL_KEYS)
        status = _first(lowered, STATUS_KEYS)
        request = lowered.get("request")
        if not url and isinstance(request, str):
            parts = request.split()
            if len(parts) >= 2:
                url = parts[1]
        if not ip or not ua:
            return None
        return {"ip": str(ip), "ua": str(ua), "url": str(url or ""), "status": _status(status)}
    match = COMBINED.match(stripped)
    if not match:
        return None
    return {
        "ip": match.group("ip"),
        "ua": match.group("ua"),
        "url": match.group("url"),
        "status": int(match.group("status")),
    }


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
