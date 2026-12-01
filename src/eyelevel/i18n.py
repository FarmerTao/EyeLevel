"""Report language. Chinese strings are the source; English is a phrase map."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_HAN = None


def _han():
    global _HAN
    if _HAN is None:
        import re

        _HAN = re.compile(r"[\u4e00-\u9fff]")
    return _HAN


def normalize_lang(value: str | None) -> str:
    if value is None or str(value).strip() == "":
        return "en"
    token = str(value).strip().lower().replace("_", "-")
    if token == "en" or token.startswith("en-"):
        return "en"
    if token == "zh" or token.startswith("zh-"):
        return "zh"
    raise ValueError("lang must be en or zh")


@lru_cache(maxsize=1)
def _phrases() -> list[tuple[str, str]]:
    path = Path(__file__).resolve().parent / "data" / "en_phrases.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    extra = {
        "；Shopify JSON ": "; Shopify JSON ",
        "可访问性": "Accessibility",
        "请求太频繁，请稍后再试": "Too many audits from this network. Wait a few minutes and try again.",
        "服务器正在处理其他审计，请一分钟后再试": "The server is busy with other audits. Try again in a minute.",
    }
    raw.update(extra)
    items = [(zh, en) for zh, en in raw.items() if zh and len(zh) >= 2]
    items.sort(key=lambda pair: len(pair[0]), reverse=True)
    return items


def translate_text(text: str) -> str:
    if not text or not _han().search(text):
        return text
    out = text
    for zh, en in _phrases():
        if zh in out:
            out = out.replace(zh, en)
    import re

    out = re.sub(r"(?<![\u4e00-\u9fff])是(?![\u4e00-\u9fff])", "yes", out)
    out = re.sub(r"(?<![\u4e00-\u9fff])否(?![\u4e00-\u9fff])", "no", out)
    out = re.sub(r"(?<![\u4e00-\u9fff])无(?![\u4e00-\u9fff])", "none", out)
    out = out.replace("；", "; ").replace("：", ": ").replace("，", ", ").replace("、", ", ")
    # Full-width stops and brackets left between translated pieces.
    out = re.sub(r"。(?=\s|$)", ".", out).replace("。", ". ")
    out = re.sub(r"[ \t]*（", " (", out).replace("）", ")")
    return out


def say(lang: str, zh: str) -> str:
    return translate_text(zh) if normalize_lang(lang) == "en" else zh


def localize(report: dict, lang: str) -> dict:
    """Return the report in `lang`. Chinese is the generated source."""
    chosen = normalize_lang(lang)
    report = dict(report)
    report["lang"] = "zh"
    if chosen == "zh":
        return report
    return _walk(report) | {"lang": "en"}


def _walk(value):
    if isinstance(value, dict):
        return {key: value[key] if key == "suggested_jsonld" else _walk(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_walk(item) for item in value]
    if isinstance(value, str):
        return translate_text(value)
    return value
