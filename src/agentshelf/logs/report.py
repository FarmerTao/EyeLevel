"""Markdown export for a log audit."""

from __future__ import annotations


def render_log_markdown(report: dict) -> str:
    summary = report.get("summary") or {}
    lines = [
        "# AgentShelf 访问日志核对",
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
        "",
        "## 按机器人",
        "",
        "| 机器人 | 运营商 | 命中 | 已核实 | 疑似伪造 | 仅 UA | 清单匹配但未核实 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for bot in report.get("by_bot") or []:
        lines.append(
            f"| `{bot['id']}` | {bot['operator']} | {bot['hits']} | {bot['verified']} | {bot['spoofed']} | {bot['ua_only']} | {bot['range_match_unverified']} |"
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
