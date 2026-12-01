"""A plain-language verdict on top of the scored report.

It answers three questions, in the order an agent meets them:

1. fetch       Can an agent get the page at all?
2. understand  Can it read the product facts from the raw HTML?
3. recommend   Are the facts that help it pick and quote this product there?

The diagnosis reads the report after localization, so issue titles and fixes
are already in the report language. Its own sentences are written in both
languages here for the same reason.
"""

from __future__ import annotations

# Page states that say more about this run than about the page. A verdict
# built on them would be a guess, so the diagnosis calls them inconclusive.
TRANSIENT_STATES = frozenset({"rate_limited", "server_error", "network_error"})

STAGES = ("fetch", "understand", "recommend")
SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
ACTIONABLE = ("critical", "high", "medium")
UNDERSTAND_IDS = {
    "structured.product",
    "structured.name",
    "structured.image",
    "structured.offers",
    "structured.price",
    "structured.currency",
    "structured.availability",
    "structured.jsonld_error",
}
MAX_FIXES = 5

TEXT = {
    "q.fetch": {"en": "Can agents fetch it?", "zh": "代理能抓到吗？"},
    "q.understand": {"en": "Can they read the product facts?", "zh": "能读懂商品信息吗？"},
    "q.recommend": {"en": "Is it ready to be recommended?", "zh": "具备被推荐的条件吗？"},
    "s.pass": {"en": "Pass", "zh": "通过"},
    "s.warn": {"en": "Needs work", "zh": "待改进"},
    "s.fail": {"en": "Fail", "zh": "不通过"},
    "s.unknown": {"en": "Unknown", "zh": "未知"},
    "v.ready": {"en": "Ready", "zh": "已就绪"},
    "v.needs_work": {"en": "Needs work", "zh": "需要改进"},
    "v.blocked": {"en": "Blocked", "zh": "被挡住"},
    "v.inconclusive": {"en": "Inconclusive", "zh": "无法下结论"},
    "state.rate_limited": {"en": "the store rate-limited this audit (HTTP 429)", "zh": "店铺对这次审计限流了（HTTP 429）"},
    "state.server_error": {"en": "the server returned an error (HTTP {status})", "zh": "服务器返回了错误（HTTP {status}）"},
    "state.network_error": {"en": "the page could not be fetched ({error})", "zh": "这次没能抓到页面（{error}）"},
    "state.challenge": {"en": "a normal browser request got a bot-challenge page", "zh": "普通浏览器请求拿到的是人机验证页"},
    "state.forbidden": {"en": "the page answers HTTP {status} to a normal browser request", "zh": "页面对普通浏览器请求返回 HTTP {status}"},
    "state.not_found": {"en": "the page returns HTTP {status}", "zh": "页面返回 HTTP {status}"},
    "state.client_error": {"en": "the page returns HTTP {status}", "zh": "页面返回 HTTP {status}"},
    "state.refused": {"en": "the URL points to a private or internal address", "zh": "这个 URL 指向内网或保留地址"},
    "state.redirect": {"en": "the page redirects without a usable target", "zh": "页面跳转后没有可用的目标"},
    "state.not_html": {"en": "the URL does not return an HTML page", "zh": "这个 URL 返回的不是 HTML 页面"},
    "state.unreadable": {"en": "the HTML could not be read", "zh": "HTML 无法解析"},
    "fetch.pass": {
        "en": "The page answered a normal request with readable HTML, and robots.txt lets the shopping and answer crawlers in.",
        "zh": "页面对普通请求返回了可读的 HTML，robots.txt 也允许购物和问答爬虫抓取。",
    },
    "fetch.robots_unreachable": {
        "en": "robots.txt could not be fetched, so crawlers must treat the whole site as disallowed",
        "zh": "拿不到 robots.txt，爬虫只能按全站禁止处理",
    },
    "fetch.all_blocked": {
        "en": "robots.txt blocks every shopping and answer crawler EyeLevel checks",
        "zh": "robots.txt 挡住了 EyeLevel 检查的全部购物和问答爬虫",
    },
    "fetch.some_blocked": {"en": "robots.txt blocks {tokens}", "zh": "robots.txt 挡住了 {tokens}"},
    "understand.pass": {
        "en": "Name, price, currency and availability can be read from the raw HTML without running JavaScript.",
        "zh": "不运行 JavaScript，也能从原始 HTML 读到商品名、价格、币种和库存。",
    },
    "understand.no_price": {
        "en": "No price can be read from the raw HTML, in markup or on the page",
        "zh": "原始 HTML 里既没有机器可读的价格，也没有可见价格",
    },
    "unread": {"en": "Not evaluated: the product page was not read in this run.", "zh": "没有评价：这次没有读到商品页。"},
    "recommend.pass": {
        "en": "Identifiers, policies and descriptive detail that help an agent choose and quote this product are present.",
        "zh": "帮助代理挑选和报价的标识、政策和描述信息都在。",
    },
    "recommend.blocked_by_facts": {
        "en": "Agents cannot recommend what they cannot read. Fix the product facts first.",
        "zh": "代理读不到商品信息，就谈不上推荐。先把商品信息补上。",
    },
    "more": {"en": " (+{n} more)", "zh": "（另有 {n} 项）"},
    "h.ready": {
        "en": "Agents can fetch and read this page, and the facts that help a recommendation are in place.",
        "zh": "代理能抓到并读懂这个页面，推荐需要的主要信息也都齐了。",
    },
    "h.needs_work": {
        "en": "Agents can reach this page, but {n} {issues} make it harder to read or recommend. Start with: {first}.",
        "zh": "代理能抓到这个页面，但有 {n} 个问题会影响读懂或推荐。先处理：{first}。",
    },
    "h.needs_work_plain": {
        "en": "Agents can reach this page, but some product facts are missing or unclear.",
        "zh": "代理能抓到这个页面，但部分商品信息缺失或不清楚。",
    },
    "h.blocked": {"en": "Agents probably cannot get this page: {reason}.", "zh": "代理很可能拿不到这个页面：{reason}。"},
    "h.inconclusive": {
        "en": "{reason}, so this run cannot tell. Run the audit again later.",
        "zh": "{reason}，这次没法判断。请稍后重新审计。",
    },
    "md.title": {"en": "Diagnosis", "zh": "诊断"},
    "md.question": {"en": "Question", "zh": "问题"},
    "md.result": {"en": "Result", "zh": "结果"},
    "md.why": {"en": "Why", "zh": "原因"},
    "md.fixes": {"en": "Fix first", "zh": "先修这些"},
    "md.no_fixes": {"en": "Nothing to fix first in this run.", "zh": "这次没有需要优先处理的问题。"},
    "md.heuristic": {"en": "heuristic", "zh": "启发式"},
}


def say(key: str, lang: str, **values) -> str:
    text = TEXT[key]["zh" if lang == "zh" else "en"]
    return text.format(**values) if values else text


def stage_of(issue_id: str) -> str:
    """Which question an issue belongs to, by check id."""
    issue_id = issue_id or ""
    if issue_id.startswith("access.") or issue_id == "discovery.robots_file":
        return "fetch"
    if issue_id.startswith(("rendering.", "consistency.")) or issue_id in UNDERSTAND_IDS:
        return "understand"
    return "recommend"


def _clean(text: str) -> str:
    return (text or "").strip().rstrip("。.").strip()


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _with_more(items: list[dict], lang: str) -> str:
    first = _clean(items[0].get("title") or "")
    if len(items) > 1:
        first += say("more", lang, n=len(items) - 1)
    return first


def _state_reason(page: dict, state: str, lang: str) -> str:
    key = f"state.{state}"
    if key not in TEXT:
        key = "state.unreadable"
    return say(key, lang, status=page.get("status") or "?", error=_clean(page.get("error") or "") or "?")


def _blocked_crawlers(report: dict) -> list[dict]:
    rows = []
    for entry in (report.get("robots") or {}).get("entries") or []:
        if any(path.get("allowed") is False for path in entry.get("paths") or []):
            rows.append(
                {
                    "token": entry.get("token"),
                    "operator": entry.get("operator"),
                    "purpose": entry.get("purpose"),
                    "scored": bool(entry.get("affects_score")),
                }
            )
    return rows


def _fetch(report: dict, issues: list[dict], lang: str) -> tuple[str, str]:
    """Status and reason. A reason built from the page state is a clause, lower case first."""
    seed = (report.get("pages") or [{}])[0]
    state = seed.get("state") or ("ok" if seed.get("readable") else "unreadable")
    if state in TRANSIENT_STATES:
        return "unknown", _state_reason(seed, state, lang)
    if state != "ok":
        return "fail", _state_reason(seed, state, lang)
    robots = report.get("robots") or {}
    if robots.get("state") == "unreachable":
        return "fail", say("fetch.robots_unreachable", lang)
    own = [issue for issue in issues if stage_of(issue.get("id")) == "fetch"]
    critical = [issue for issue in own if issue.get("severity") == "critical"]
    if critical:
        return "fail", _with_more(critical, lang)
    entries = [entry for entry in robots.get("entries") or [] if entry.get("affects_score")]
    blocked = [row["token"] for row in _blocked_crawlers(report) if row["scored"]]
    if entries and len(blocked) == len(entries):
        return "fail", say("fetch.all_blocked", lang)
    if blocked:
        shown = ", ".join(blocked[:4]) + (say("more", lang, n=len(blocked) - 4) if len(blocked) > 4 else "")
        return "warn", say("fetch.some_blocked", lang, tokens=shown)
    worrying = [issue for issue in own if issue.get("severity") in ("high", "medium")]
    if worrying:
        return "warn", _with_more(worrying, lang)
    return "pass", say("fetch.pass", lang)


def _understand(report: dict, issues: list[dict], lang: str) -> tuple[str, str]:
    if not any(page.get("readable") for page in report.get("pages") or []):
        return "unknown", say("unread", lang)
    own = [issue for issue in issues if stage_of(issue.get("id")) == "understand"]
    critical = [issue for issue in own if issue.get("severity") == "critical"]
    if critical:
        return "fail", _with_more(critical, lang)
    ids = {issue.get("id") for issue in own}
    if {"rendering.price_machine", "rendering.price_visible"} <= ids:
        return "fail", say("understand.no_price", lang)
    worrying = [issue for issue in own if issue.get("severity") in ("high", "medium")]
    if worrying:
        return "warn", _with_more(worrying, lang)
    return "pass", say("understand.pass", lang)


def _recommend(report: dict, issues: list[dict], understand: str, lang: str) -> tuple[str, str]:
    if understand == "unknown":
        return "unknown", say("unread", lang)
    if understand == "fail":
        return "fail", say("recommend.blocked_by_facts", lang)
    own = [issue for issue in issues if stage_of(issue.get("id")) == "recommend" and issue.get("severity") in ACTIONABLE]
    if own:
        return "warn", _with_more(own, lang)
    return "pass", say("recommend.pass", lang)


def _top_fixes(issues: list[dict]) -> list[dict]:
    ranked = sorted(
        issues,
        key=lambda issue: (
            SEVERITY_RANK.get(issue.get("severity"), 9),
            STAGES.index(stage_of(issue.get("id"))),
            bool(issue.get("heuristic")),
        ),
    )
    picked = [issue for issue in ranked if issue.get("severity") in ACTIONABLE]
    if len(picked) < 3:
        picked += [issue for issue in ranked if issue.get("severity") == "low"][: 3 - len(picked)]
    return [
        {
            "id": issue.get("id"),
            "stage": stage_of(issue.get("id")),
            "severity": issue.get("severity"),
            "title": issue.get("title"),
            "fix": issue.get("fix"),
            "page_url": issue.get("page_url"),
            "heuristic": bool(issue.get("heuristic")),
        }
        for issue in picked[:MAX_FIXES]
    ]


def diagnose(report: dict, lang: str = "en") -> dict:
    """Return the verdict, one result per question, and the first fixes."""
    issues = list(report.get("issues") or [])
    fetch_status, fetch_reason = _fetch(report, issues, lang)
    seed_state = ((report.get("pages") or [{}])[0]).get("state")
    # State clauses read as sentences in the stage list; issue titles keep their own case (og:title).
    fetch_why = _cap(fetch_reason) if fetch_status in ("unknown", "fail") and seed_state not in (None, "ok") else fetch_reason
    understand_status, understand_why = _understand(report, issues, lang)
    recommend_status, recommend_why = _recommend(report, issues, understand_status, lang)
    stages = [
        ("fetch", fetch_status, fetch_why),
        ("understand", understand_status, understand_why),
        ("recommend", recommend_status, recommend_why),
    ]
    fixes = _top_fixes(issues)
    if fetch_status == "unknown":
        verdict = "inconclusive"
        headline = say("h.inconclusive", lang, reason=_cap(_clean(fetch_reason)))
        # Nothing else this run found is solid enough to act on; re-running is the fix.
        fixes = [fix for fix in fixes if fix["id"] == "access.status"]
    elif fetch_status == "fail":
        verdict = "blocked"
        headline = say("h.blocked", lang, reason=_clean(fetch_reason))
    elif all(status == "pass" for _, status, _ in stages):
        verdict = "ready"
        headline = say("h.ready", lang)
    else:
        verdict = "needs_work"
        actionable = [issue for issue in issues if issue.get("severity") in ACTIONABLE]
        if actionable and fixes:
            count = len(actionable)
            headline = say(
                "h.needs_work",
                lang,
                n=count,
                issues="issue" if count == 1 else "issues",
                first=_clean(fixes[0]["title"]),
            )
        else:
            headline = say("h.needs_work_plain", lang)
    seed = (report.get("pages") or [{}])[0]
    return {
        "verdict": verdict,
        "label": say(f"v.{verdict}", lang),
        "headline": headline,
        "score": (report.get("scores") or {}).get("overall"),
        "page_state": seed.get("state"),
        "stages": [
            {
                "id": stage,
                "question": say(f"q.{stage}", lang),
                "status": status,
                "status_label": say(f"s.{status}", lang),
                "summary": why,
            }
            for stage, status, why in stages
        ],
        "top_fixes": fixes,
        "blocked_crawlers": _blocked_crawlers(report),
    }


def _cell(text) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|")


def diagnosis_markdown(diagnosis: dict, lang: str = "en") -> list[str]:
    lines = [f"## {say('md.title', lang)}", "", f"**{diagnosis['label']}.** {diagnosis['headline']}", ""]
    lines.append(f"| {say('md.question', lang)} | {say('md.result', lang)} | {say('md.why', lang)} |")
    lines.append("| --- | --- | --- |")
    for stage in diagnosis.get("stages") or []:
        lines.append(f"| {_cell(stage['question'])} | {_cell(stage['status_label'])} | {_cell(stage['summary'])} |")
    lines.extend(["", f"**{say('md.fixes', lang)}**", ""])
    fixes = diagnosis.get("top_fixes") or []
    if not fixes:
        lines.append(say("md.no_fixes", lang))
    for number, fix in enumerate(fixes, 1):
        tag = f", {say('md.heuristic', lang)}" if fix.get("heuristic") else ""
        lines.append(f"{number}. **[{fix.get('severity')}{tag}]** {_cell(fix.get('title'))} — {_cell(fix.get('fix'))}")
    lines.append("")
    return lines


def insert_diagnosis(markdown: str, diagnosis: dict, lang: str = "en") -> str:
    """Put the diagnosis section before the first `## ` heading of the report."""
    block = "\n".join(diagnosis_markdown(diagnosis, lang))
    marker = "\n## "
    index = markdown.find(marker)
    if index < 0:
        return markdown.rstrip("\n") + "\n\n" + block + "\n"
    return markdown[: index + 1] + block + "\n" + markdown[index + 1 :]
