"""robots.txt parser.

Group selection follows the usual specific-token-over-star rule. Inside the
chosen groups, the longest matching Allow/Disallow wins, and Allow wins a tie.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit


@dataclass
class Rule:
    kind: str
    pattern: str


@dataclass
class Group:
    agents: list[str] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)


@dataclass
class RobotsFile:
    groups: list[Group]
    sitemaps: list[str]
    crawl_delays: dict[str, str]
    parseable: bool
    error: str | None = None


def parse_robots(text: str) -> RobotsFile:
    if text is None:
        return RobotsFile([], [], {}, False, "没有正文")
    sample = text.lstrip()[:200].lower()
    if sample.startswith("<!doctype") or sample.startswith("<html") or "<title>" in sample[:300]:
        return RobotsFile([], [], {}, False, "正文是 HTML，不是 robots.txt")
    groups: list[Group] = []
    sitemaps: list[str] = []
    delays: dict[str, str] = {}
    agents: list[str] = []
    rules: list[Rule] = []
    seen_rule = False

    def flush() -> None:
        nonlocal agents, rules, seen_rule
        if agents:
            groups.append(Group(agents=list(agents), rules=list(rules)))
        agents = []
        rules = []
        seen_rule = False

    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if key == "user-agent":
            if seen_rule:
                flush()
            agents.append(value)
        elif key in {"allow", "disallow"}:
            if not agents:
                continue
            seen_rule = True
            rules.append(Rule(key, value))
        elif key == "sitemap":
            if value:
                sitemaps.append(value)
        elif key == "crawl-delay":
            for agent in agents or ["*"]:
                delays[agent.lower()] = value
    flush()
    return RobotsFile(groups, sitemaps, delays, True, None)


def _pattern_regex(pattern: str) -> re.Pattern[str]:
    anchored = pattern.endswith("$")
    core = pattern[:-1] if anchored else pattern
    body = "".join(".*" if char == "*" else re.escape(char) for char in core)
    if not anchored:
        body += ".*"
    return re.compile("^" + body + "$")


def path_of(url: str) -> str:
    parts = urlsplit(url)
    path = parts.path or "/"
    if parts.query:
        return f"{path}?{parts.query}"
    return path


def allowed_for(robots: RobotsFile, token: str, url: str) -> tuple[bool, str | None]:
    """Return (allowed, matched rule text). Missing or unparseable files do not invent a block."""
    if not robots.parseable:
        return True, None
    token_l = token.lower()
    specific = [group for group in robots.groups if any(agent.lower() == token_l for agent in group.agents)]
    chosen = specific or [group for group in robots.groups if any(agent == "*" for agent in group.agents)]
    rules: list[Rule] = []
    for group in chosen:
        rules.extend(group.rules)
    path = path_of(url)
    matches: list[Rule] = []
    for rule in rules:
        if rule.pattern == "":
            continue
        if _pattern_regex(rule.pattern).match(path):
            matches.append(rule)
    if not matches:
        return True, None
    best_len = max(len(rule.pattern) for rule in matches)
    best = [rule for rule in matches if len(rule.pattern) == best_len]
    allow = next((rule for rule in best if rule.kind == "allow"), None)
    winner = allow or best[0]
    text = f"{winner.kind.capitalize()}: {winner.pattern}"
    return winner.kind == "allow", text
