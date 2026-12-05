"""Markdown export for an audit report."""

from __future__ import annotations

from eyelevel import DISCLAIMER


def _vendor_lines(vendors: list[dict]) -> list[str]:
    lines = ["## 厂商", ""]
    if not vendors:
        lines.append("这次没有生成厂商小节。")
        lines.append("")
        return lines
    lines.append("每一家只列出已核对文档里的爬虫和字段。`not_checked` 表示 feed 或 API 这次没有调用，不是页面失败。")
    lines.append("")
    for vendor in vendors:
        verified = "已核对官方文档" if vendor.get("verified") else "爬虫身份未核实"
        lines.append(f"### {vendor.get('name')} · {vendor.get('readiness_label')} ({vendor.get('readiness')})")
        lines.append("")
        lines.append(f"- 文档状态：{verified}，核对日期 {vendor.get('checked_on')}")
        lines.append(f"- 说明：{vendor.get('summary')}")
        sources = vendor.get("sources") or []
        if sources:
            lines.append("- 来源：" + " ".join(f"<{url}>" for url in sources))
        lines.append("")
        crawlers = vendor.get("crawlers") or []
        if crawlers:
            lines.append("| token | 角色 | 计入就绪 | 已核实 | 结果 | 证据 |")
            lines.append("| --- | --- | --- | --- | --- | --- |")
            for row in crawlers:
                lines.append(
                    f"| `{row.get('token')}` | {row.get('role')} | {'是' if row.get('affects_readiness') else '否'} | "
                    f"{'是' if row.get('verified') else '否'} | {row.get('status')} | {row.get('evidence')} |"
                )
            lines.append("")
        else:
            lines.append("没有写入爬虫 token。")
            lines.append("")
        for protocol in vendor.get("protocols") or []:
            lines.append(f"#### {protocol.get('name')} · {protocol.get('result_label')}")
            lines.append("")
            lines.append(f"- 来源：<{protocol.get('source')}>")
            lines.append(f"- 文档已核对：{'是' if protocol.get('verified') else '否'}")
            lines.append(f"- 说明：{protocol.get('note')}")
            fields = protocol.get("fields") or []
            if not fields:
                lines.append("- 字段：该来源没有给出可核对的字段表。")
            for field in fields:
                lines.append(
                    f"- `{field.get('id')}` {field.get('level')} / {field.get('scope')} / {field.get('status')}：{field.get('evidence')}"
                )
            lines.append("")
    return lines


def render_markdown(report: dict) -> str:
    lines = [
        "# EyeLevel 审计报告",
        "",
        f"> {report.get('disclaimer') or DISCLAIMER}",
        "",
        f"- 输入 URL：{report.get('input_url')}",
        f"- 审计时间：{report.get('audited_at')}",
        f"- 平台：{(report.get('platform') or {}).get('name')}",
        f"- 抓取页面：{report.get('page_count')}，其中商品页 {report.get('product_page_count')}",
        f"- UA 探测：{'已执行' if report.get('probe_ua') else '未执行'}",
        f"- 优先级分数：**{report.get('scores', {}).get('overall')}** / 100",
        "",
        report.get("scores", {}).get("formula") or "",
        "",
        "## 分项",
        "",
        "| 分类 | 分数 | 权重 | 说明 |",
        "| --- | --- | --- | --- |",
    ]
    categories = report.get("scores", {}).get("categories") or []
    for category in categories:
        score = "不适用" if category.get("score") is None else str(category["score"])
        heuristic = "启发式" if category.get("heuristic") else "按抓取结果"
        lines.append(f"| {category['label']} | {score} | {category['weight']} | {heuristic} |")
    lines.append("")
    for category in categories:
        lines.append(f"**{category['label']}的计分办法。** {category.get('rubric')}")
        lines.append("")
        for check in category.get("checks") or []:
            if not check.get("applicable", True):
                mark = "不适用"
            else:
                mark = f"{check.get('earned')}/{check.get('max_points')}"
            heuristic = "，启发式" if check.get("heuristic") else ""
            lines.append(f"- `{check['id']}` {check['label']}：{mark}{heuristic}")
            if check.get("evidence"):
                lines.append(f"  - 证据：{str(check['evidence']).replace(chr(10), ' ')}")
        lines.append("")

    lines.extend(["## 问题", ""])
    issues = report.get("issues") or []
    if not issues:
        lines.append("这次没有记下问题。")
        lines.append("")
    for issue in issues:
        tag = "启发式" if issue.get("heuristic") else "按抓取结果"
        lines.append(f"### [{issue.get('severity')}] {issue.get('title')}")
        lines.append("")
        lines.append(f"- 分类：`{issue.get('category')}`")
        lines.append(f"- 页面：{issue.get('page_url') or '站点'}")
        lines.append(f"- 性质：{tag}")
        lines.append(f"- 证据：{issue.get('evidence')}")
        lines.append(f"- 为什么和代理有关：{issue.get('why')}")
        lines.append(f"- 修复：{issue.get('fix')}")
        lines.append("")

    lines.extend(_vendor_lines(report.get("vendors") or []))

    if report.get("suggested_jsonld"):
        lines.extend(
            [
                "## JSON-LD 骨架",
                "",
                "下面只填了这次抓到的值。`REPLACE_WITH_*` 不是真实数据，不能原样上线。价格和库存若已填入，也请再对一次后台。",
                "",
                "```json",
                report["suggested_jsonld"],
                "```",
                "",
            ]
        )

    lines.extend(["## robots.txt", ""])
    robots = report.get("robots") or {}
    lines.append(f"文件：{robots.get('url')} ，HTTP {robots.get('status')} ，可解析：{robots.get('parseable')}")
    lines.append("")
    lines.append("| token | 运营商 | 用途 | 计入分数 | 已核实 | 结果 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for entry in robots.get("entries") or []:
        parts = []
        for row in entry.get("paths") or []:
            if row.get("allowed") is True:
                state = "允许"
            elif row.get("allowed") is False:
                state = row.get("rule") or "拒绝"
            else:
                state = "未能判断"
            parts.append(state)
        lines.append(
            f"| `{entry.get('token')}` | {entry.get('operator')} | {entry.get('purpose')} | "
            f"{'是' if entry.get('affects_score') else '否'} | {'是' if entry.get('verified') else '否'} | {'; '.join(parts) or '无'} |"
        )
    lines.append("")

    if report.get("probe"):
        probe = report["probe"]
        lines.extend(["## UA 探测", "", f"> {probe.get('disclaimer')}", ""])
        base = probe.get("baseline") or {}
        lines.append(f"浏览器 UA 基线：HTTP {base.get('status')} ，标题 {base.get('title')}")
        lines.append("")
        lines.append("| 机器人 | 已核实 | 计入分数 | HTTP | 挑战页 | 标题 | 说明 |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for row in probe.get("results") or []:
            official = "官方示例 UA" if row.get("example_ua_official") else "仅含 token 的探测 UA"
            lines.append(
                f"| `{row.get('id')}` | {'是' if row.get('verified') else '否'} | {'是' if row.get('affects_score') else '否'} | "
                f"{row.get('status') or row.get('error')} | {'是' if row.get('challenge') else '否'} | {row.get('title') or ''} | {official} |"
            )
        lines.append("")

    discovery = report.get("discovery") or {}
    lines.extend(["## 发现", ""])
    lines.append(f"- sitemap：{'；'.join(discovery.get('sitemaps_fetched') or ['没有记录'])}")
    lines.append(f"- 扫描 URL 数：{discovery.get('urls_scanned')}，截断：{discovery.get('truncated')}")
    for match in discovery.get("matches") or []:
        lines.append(f"- 命中 {match.get('url')} ，lastmod={match.get('lastmod') or '无'} ，来源 {match.get('sitemap')}")
    llms = discovery.get("llms_txt") or {}
    llms_text = " ".join(str(llms.get("excerpt") or llms.get("error") or "").split())
    lines.append(f"- llms.txt：HTTP {llms.get('status')} {llms_text}".rstrip())
    lines.append("")

    platform = report.get("platform") or {}
    lines.extend(["## 平台", ""])
    lines.append(f"- 判断：{platform.get('name')}。信号：{', '.join(platform.get('signals') or []) or '无'}")
    ucp = platform.get("ucp")
    if ucp:
        lines.append(f"- UCP：version={ucp.get('version')}，services={', '.join(ucp.get('services') or [])}")
    for endpoint in platform.get("endpoints") or []:
        lines.append(f"- `{endpoint.get('name')}` HTTP {endpoint.get('status')} {endpoint.get('url')}")
        if endpoint.get("sample"):
            lines.append(f"  - 抽样：{endpoint['sample']}")
    lines.append("")

    lines.extend(["## 页面", ""])
    for page in report.get("pages") or []:
        lines.append(
            f"- {page.get('final_url')} HTTP {page.get('status')} ，{page.get('elapsed_ms')} ms ，"
            f"商品页={page.get('is_product')} ，可读={page.get('readable')} ，标题={page.get('title')}"
        )
    lines.append("")
    lines.extend(["## 备注", ""])
    for note in report.get("notes") or []:
        lines.append(f"- {' '.join(str(note.get('text') or '').split())}")
    lines.append("")
    lines.extend(["## 局限", ""])
    for item in report.get("limitations") or []:
        lines.append(f"- {item}")
    lines.append("")
    lines.extend(["## 抓取记录", ""])
    for fetch in report.get("fetches") or []:
        lines.append(
            f"- `{fetch.get('label')}` {fetch.get('url')} → HTTP {fetch.get('status') or fetch.get('error')} ，{fetch.get('elapsed_ms')} ms"
        )
    lines.append("")
    return "\n".join(lines)
