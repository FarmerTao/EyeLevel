"""Markdown export for a log audit."""

from __future__ import annotations


def render_log_markdown(report: dict) -> str:
    summary = report.get("summary") or {}
    exposure = report.get("exposure") or {}
    lines = [
        "# EyeLevel 访问日志核对",
        "",
        f"> {report.get('disclaimer')}",
        "",
        f"- 读取行数：{summary.get('lines_read')}",
        f"- 解析成功：{summary.get('lines_parsed')}",
        f"- 跳过：{summary.get('lines_skipped')}",
        f"- AI UA 命中：{summary.get('ai_hits')}",
        f"- 已核实：{summary.get('verified')}",
        f"- 疑似伪造：{summary.get('spoofed')}",
        f"- 仅 UA、无法核 IP：{summary.get('ua_only')}",
        f"- IP 落在清单内但目录未核实：{summary.get('range_match_unverified')}",
        f"- 签名代理标识：{summary.get('signed_agents', 0)}",
        f"- 被拦截命中（401/403/429/5xx）：{summary.get('blocked_hits', 0)}",
        f"- 曝光独立 URL：{summary.get('unique_urls', 0)}（商品页：{summary.get('product_urls', 0)}）",
        f"- AI 来源点击：{summary.get('ai_referrals', 0)}",
        "",
        "## 按机器人",
        "",
        "| 机器人 | 运营商 | 命中 | 已核实 | 疑似伪造 | 仅 UA | 清单匹配但未核实 | 拦截 | 独立页面 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for bot in report.get("by_bot") or []:
        lines.append(
            f"| `{bot['id']}` | {bot['operator']} | {bot['hits']} | {bot['verified']} | {bot['spoofed']} "
            f"| {bot['ua_only']} | {bot['range_match_unverified']} | {bot.get('blocked_hits', 0)} | {bot.get('unique_urls', 0)} |"
        )
    top_pages = exposure.get("top_pages") or []
    if top_pages:
        lines.extend([
            "",
            "## 曝光页面",
            "",
            "| 路径 | 商品页 | 爬虫抓取 | 已核实 | 拦截 | AI 来源点击 | 机器人 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ])
        for page in top_pages[:20]:
            bots = ", ".join(page.get("bots") or []) or "-"
            is_prod = "是" if page.get("is_product") else "否"
            lines.append(
                f"| `{page['path']}` | {is_prod} | {page['crawler_hits']} | {page['verified_hits']} "
                f"| {page['blocked_hits']} | {page['ai_referrals']} | {bots} |"
            )
    referrals = exposure.get("by_referral") or []
    if referrals:
        lines.extend([
            "",
            "## AI 来源点击",
            "",
            "| 平台 | 点击次数 | 独立页面 | 商品页 |",
            "| --- | --- | --- | --- |",
        ])
        for ref in referrals:
            lines.append(f"| {ref['label']} | {ref['clicks']} | {ref['unique_urls']} | {ref['product_urls']} |")
    blocked = exposure.get("blocked_alerts") or []
    if blocked:
        lines.extend(["", "## 拦截告警", ""])
        for alert in blocked[:15]:
            lines.append(
                f"- `{alert['bot_id']}` HTTP {alert['status']} `{alert['path']}` （{alert['hits']} 次，已核实 {alert['verified_hits']} 次）"
            )
    lines.extend(["", "## IP 清单", ""])
    for item in report.get("ip_lists") or []:
        lines.append(f"- `{item['bot_id']}` {item['url']} ，成功={item['ok']} ，前缀 {item['prefix_count']} {item.get('error') or ''}")
    lines.extend(["", "## 命中", ""])
    for hit in (report.get("hits") or [])[:200]:
        lines.append(f"- {hit['verdict']} {hit['bot_id']} {hit['ip']} HTTP {hit['status']} {hit['url']}")
        lines.append(f"  - {hit['reason']}")
    if report.get("hits_truncated"):
        lines.append("")
        lines.append("命中明细只保留了前 1000 条，计数是完整的。")
    lines.append("")
    return "\n".join(lines)
