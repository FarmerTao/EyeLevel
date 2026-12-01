"""Load and validate the AI crawler catalog."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PURPOSES = {"training", "search_index", "user_triggered_fetch"}
SOURCE_KINDS = {"official_docs", "operator_help_center", "operator_ip_list", "third_party"}
VERIFIED_OPERATORS = {"OpenAI", "Perplexity", "Google", "Microsoft", "Amazon", "Anthropic"}
VERIFIED_SOURCES = {"official_docs", "operator_help_center"}
REQUIRED = {
    "id",
    "operator",
    "purpose",
    "robots_token",
    "ua_match",
    "example_ua",
    "example_ua_official",
    "http_probe",
    "respects_robots",
    "affects_score",
    "docs_url",
    "ip_list_url",
    "verified",
    "source",
    "source_kind",
    "notes",
}


def catalog_path() -> Path:
    return Path(__file__).resolve().parent / "data" / "bots.json"


@lru_cache(maxsize=1)
def load_catalog() -> dict:
    path = catalog_path()
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_catalog(data)
    if errors:
        raise ValueError("bots.json 无效: " + "; ".join(errors))
    return data


def load_bots() -> list[dict]:
    return list(load_catalog()["bots"])


def validate_catalog(data: dict) -> list[str]:
    errors: list[str] = []
    bots = data.get("bots")
    if not isinstance(bots, list) or not bots:
        return ["bots 必须是非空数组"]
    seen: set[str] = set()
    for bot in bots:
        if not isinstance(bot, dict):
            errors.append("条目不是对象")
            continue
        missing = REQUIRED - set(bot)
        label = str(bot.get("id") or "?")
        if missing:
            errors.append(f"{label} 缺少 {sorted(missing)}")
            continue
        if bot["id"] in seen:
            errors.append(f"重复 id {bot['id']}")
        seen.add(bot["id"])
        if bot["purpose"] not in PURPOSES:
            errors.append(f"{label} purpose 不在 {sorted(PURPOSES)}")
        if bot["source_kind"] not in SOURCE_KINDS:
            errors.append(f"{label} source_kind 无效")
        if bot["verified"]:
            if bot["operator"] not in VERIFIED_OPERATORS:
                errors.append(f"{label} verified 但运营商不在已核对名单")
            if bot["source_kind"] not in VERIFIED_SOURCES or not bot.get("docs_url"):
                errors.append(f"{label} verified 但没有运营商文档")
        if bot["http_probe"] and not bot.get("example_ua"):
            errors.append(f"{label} 需要探测却没有 example_ua")
        if bot["example_ua_official"] and not bot["verified"]:
            errors.append(f"{label} 未核实的条目不能把 example_ua 标成官方原文")
        if not bot.get("robots_token"):
            errors.append(f"{label} 缺少 robots_token")
    return errors


def match_bot(user_agent: str, bots: list[dict] | None = None) -> dict | None:
    """Longest ua_match wins, so Applebot-Extended beats Applebot."""
    if not user_agent:
        return None
    hay = user_agent.lower()
    hits = []
    for bot in bots if bots is not None else load_bots():
        token = bot.get("ua_match") or ""
        if token and token.lower() in hay:
            hits.append(bot)
    if not hits:
        return None
    hits.sort(key=lambda bot: len(bot.get("ua_match") or ""), reverse=True)
    return hits[0]
