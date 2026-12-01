"""Terminal summary of an audit report: the verdict first, then what to fix."""

from __future__ import annotations

import os
import shutil
import sys
import textwrap
import unicodedata

WORDS = {
    "en": {
        "score": "Priority score",
        "score_note": "ranks what to fix; not a chance of being recommended",
        "fixes": "Fix first",
        "no_fixes": "Nothing to fix first in this run.",
        "vendors": "Vendors",
        "blocked": "Blocked by robots.txt",
        "training": "training, not scored",
        "blocked_all": "all {n} crawlers, because robots.txt could not be fetched",
        "heuristic": "heuristic",
        "na": "n/a",
        "more": "Full report: add --format markdown, or --json report.json",
        "cached": "cached result",
        "verdict": "Verdict",
        "score_col": "Score",
        "url": "URL",
        "ready": "ready",
        "partial": "partial",
        "gaps": "gaps",
        "unknown": "unknown",
        "not_checked": "not checked",
    },
    "zh": {
        "score": "优先级分数",
        "score_note": "用来排修复顺序，不是被推荐的概率",
        "fixes": "先修这些",
        "no_fixes": "这次没有需要优先处理的问题。",
        "vendors": "厂商",
        "blocked": "被 robots.txt 挡住",
        "training": "训练用，不计分",
        "blocked_all": "全部 {n} 个爬虫，因为拿不到 robots.txt",
        "heuristic": "启发式",
        "na": "不适用",
        "more": "完整报告：加 --format markdown，或 --json report.json",
        "cached": "缓存结果",
        "verdict": "结论",
        "score_col": "分数",
        "url": "URL",
        "ready": "就绪",
        "partial": "部分满足",
        "gaps": "有缺口",
        "unknown": "未知",
        "not_checked": "未检查",
    },
}

COLORS = {
    "ready": "32",
    "pass": "32",
    "needs_work": "33",
    "warn": "33",
    "partial": "33",
    "blocked": "31",
    "fail": "31",
    "gaps": "31",
    "inconclusive": "36",
    "unknown": "36",
    "not_checked": "2",
    "critical": "31;1",
    "high": "31",
    "medium": "33",
    "low": "2",
    "info": "2",
    "dim": "2",
    "bold": "1",
}


def color_enabled(stream=None, *, force_off: bool = False) -> bool:
    stream = stream or sys.stdout
    if force_off or os.environ.get("NO_COLOR"):
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def cells(text: str) -> int:
    """Terminal columns: CJK characters take two."""
    return sum(2 if unicodedata.east_asian_width(char) in ("W", "F") else 1 for char in str(text or ""))


def pad(text: str, size: int) -> str:
    return str(text or "") + " " * max(0, size - cells(text))


def width() -> int:
    return max(60, min(100, shutil.get_terminal_size((100, 24)).columns))


class Painter:
    def __init__(self, enabled: bool, unicode_ok: bool = True):
        self.enabled = enabled
        self.unicode_ok = unicode_ok

    def __call__(self, text: str, key: str) -> str:
        code = COLORS.get(key)
        if not self.enabled or not code:
            return text
        return f"\033[{code}m{text}\033[0m"

    def bar(self, score: int | None, size: int = 20) -> str:
        if score is None:
            return " " * size
        filled = round(size * max(0, min(100, score)) / 100)
        full, empty = ("█", "░") if self.unicode_ok else ("#", "-")
        return full * filled + empty * (size - filled)


def unicode_ok(stream=None) -> bool:
    encoding = getattr(stream or sys.stdout, "encoding", None) or ""
    try:
        "█░—·".encode(encoding or "ascii")
    except (LookupError, UnicodeEncodeError):
        return False
    return True


def _flow(lead: str, lead_len: int, pieces: list[tuple[str, str]], sep: str, total: int) -> list[str]:
    """Lay out (plain, painted) pieces after a lead word, wrapping by visible width."""
    indent = lead_len + 2
    lines: list[str] = []
    current, length = lead + "  ", indent
    first = True
    for plain, painted in pieces:
        extra = (0 if first else cells(sep)) + cells(plain)
        if not first and length + extra > total:
            lines.append(current.rstrip())
            current, length, first = " " * indent, indent, True
            extra = cells(plain)
        current += ("" if first else sep) + painted
        length += extra
        first = False
    lines.append(current.rstrip())
    return lines


def _wrap(text: str, indent: int, total: int) -> list[str]:
    body = " ".join(str(text or "").split())
    if not body:
        return []
    # textwrap counts the indent inside the width.
    return textwrap.wrap(body, width=max(indent + 30, total), initial_indent=" " * indent, subsequent_indent=" " * indent)


def render_summary(report: dict, *, lang: str = "en", paint: Painter | None = None, columns: int | None = None) -> str:
    """Return the summary as text. The report is one from `audit_url`."""
    words = WORDS["zh" if lang == "zh" else "en"]
    paint = paint or Painter(False)
    columns = columns or width()
    dot = " · " if paint.unicode_ok else " - "
    diagnosis = report.get("diagnosis") or {}
    lines: list[str] = []

    url = report.get("input_url") or ""
    header = paint("EyeLevel", "bold") + dot + url
    if (report.get("cache") or {}).get("hit"):
        header += paint(f"  ({words['cached']})", "dim")
    lines.append(header)

    verdict = diagnosis.get("verdict") or "unknown"
    label = (diagnosis.get("label") or verdict).upper() if lang != "zh" else (diagnosis.get("label") or verdict)
    lines.append("")
    indent = cells(label) + 2
    headline = _wrap(diagnosis.get("headline"), indent, columns) or [" " * indent]
    lines.append(paint(label, verdict) + "  " + headline[0].lstrip())
    lines.extend(headline[1:])
    lines.append("")

    stage_width = max([cells(stage.get("status_label")) for stage in diagnosis.get("stages") or []] + [6]) + 2
    for stage in diagnosis.get("stages") or []:
        status_label = pad(stage.get("status_label"), stage_width)
        lines.append("  " + paint(status_label, stage.get("status") or "") + (stage.get("question") or ""))
        lines.extend(_wrap(stage.get("summary"), 2 + stage_width, columns))
    lines.append("")

    scores = report.get("scores") or {}
    lines.append(f"{paint(words['score'], 'bold')} {scores.get('overall')}/100  " + paint(f"({words['score_note']})", "dim"))
    categories = scores.get("categories") or []
    label_width = max([cells(category.get("label")) for category in categories] + [10]) + 2
    for category in categories:
        score = category.get("score")
        shown = words["na"] if score is None else str(score)
        tag = paint(f"  {words['heuristic']}", "dim") if category.get("heuristic") else ""
        key = "dim" if score is None else ("pass" if score >= 80 else "warn" if score >= 50 else "fail")
        lines.append(f"  {pad(category.get('label'), label_width)}{paint(paint.bar(score), key)} {' ' * max(0, 3 - cells(shown))}{shown}{tag}")
    lines.append("")

    lines.append(paint(words["fixes"], "bold"))
    fixes = diagnosis.get("top_fixes") or []
    if not fixes:
        lines.append("  " + words["no_fixes"])
    for number, fix in enumerate(fixes, 1):
        severity = fix.get("severity") or "info"
        tag = f"{severity}, {words['heuristic']}" if fix.get("heuristic") else severity
        lines.append(f"  {number}. " + paint(f"[{tag}]", severity) + " " + (fix.get("title") or ""))
        lines.extend(_wrap(fix.get("fix"), 5, columns))
    lines.append("")

    vendors = report.get("vendors") or []
    if vendors:
        lead = words["vendors"]
        pieces = []
        for vendor in vendors:
            readiness = vendor.get("readiness") or ""
            word = words.get(readiness, readiness)
            pieces.append((f"{vendor.get('name')} {word}", f"{vendor.get('name')} {paint(word, readiness)}"))
        lines.extend(_flow(paint(lead, "bold"), cells(lead), pieces, dot, columns))
    blocked = diagnosis.get("blocked_crawlers") or []
    if blocked and (report.get("robots") or {}).get("state") == "unreachable":
        lines.extend(_wrap(f"{words['blocked']}: " + words["blocked_all"].format(n=len(blocked)), 0, columns))
    elif blocked:
        shown = []
        for row in blocked:
            note = "" if row.get("scored") else f" ({words['training']})"
            shown.append(f"{row.get('token')}{note}")
        lines.extend(_wrap(f"{words['blocked']}: " + ", ".join(shown), 0, columns))
    lines.append("")
    lines.append(paint(words["more"], "dim"))
    return "\n".join(lines) + "\n"


def render_batch(rows: list[dict], *, lang: str = "en", paint: Painter | None = None) -> str:
    """One line per audited URL: verdict, score, URL."""
    words = WORDS["zh" if lang == "zh" else "en"]
    paint = paint or Painter(False)
    label_width = max([cells(row.get("label")) for row in rows] + [cells(words["verdict"])]) + 2
    score_head = " " * max(0, 5 - cells(words["score_col"])) + words["score_col"]
    lines = [f"{pad(words['verdict'], label_width)}{score_head}  {words['url']}"]
    for row in rows:
        label = pad(row.get("label"), label_width)
        score = "" if row.get("score") is None else str(row["score"])
        lines.append(f"{paint(label, row.get('verdict') or '')}{score.rjust(5)}  {row.get('url')}")
    return "\n".join(lines) + "\n"
