"""Command line entry point: `eyelevel audit` and `eyelevel logs`."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from eyelevel import __version__
from eyelevel.audit import audit_url
from eyelevel.bots import load_catalog
from eyelevel.i18n import say
from eyelevel.layers import LAYERS
from eyelevel.logs import analyze_log


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eyelevel", description="EyeLevel 第 1 层：商品页可读性审计")
    parser.add_argument("--version", action="version", version=f"EyeLevel {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    audit = sub.add_parser("audit", help="审计一个页面 URL")
    audit.add_argument("url")
    audit.add_argument("--probe-ua", action="store_true", help="用目录中的 AI UA 再请求一次该页。结果只供参考。")
    audit.add_argument("--max-pages", type=int, default=3, help="首页或集合页最多再审计多少个商品页，1 到 10。")
    audit.add_argument("--json", dest="json_out", help="把 JSON 报告写到这个文件")
    audit.add_argument("--markdown", dest="md_out", help="把 Markdown 报告写到这个文件")
    audit.add_argument("--lang", choices=("en", "zh"), default="en", help="Report language. Default: en.")

    logs = sub.add_parser("logs", help="从访问日志里核对 AI 爬虫")
    logs.add_argument("path")
    logs.add_argument("--json", dest="json_out")
    logs.add_argument("--markdown", dest="md_out")
    logs.add_argument("--lang", choices=("en", "zh"), default="en", help="Report language. Default: en.")

    sub.add_parser("bots", help="打印机器人目录")
    sub.add_parser("layers", help="打印分层路线图")

    serve = sub.add_parser("serve", help="Serve the API and the docs/ page")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8742)
    serve.add_argument("--docs", default="", help="Directory of the static page. Default: ./docs")

    args = parser.parse_args(argv)
    if args.command == "serve":
        docs = Path(args.docs) if args.docs else Path.cwd() / "docs"
        os.environ["EYELEVEL_DOCS"] = str(docs.resolve())
        import uvicorn

        uvicorn.run("eyelevel.api:app", host=args.host, port=args.port)
        return 0
    if args.command == "bots":
        json.dump(load_catalog(), sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0
    if args.command == "layers":
        json.dump(LAYERS, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0
    if args.command == "audit":
        try:
            report = audit_url(args.url, probe_ua=args.probe_ua, max_pages=args.max_pages, lang=args.lang)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        _write(args.json_out, json.dumps(report, ensure_ascii=False, indent=2))
        _write(args.md_out, report["markdown"])
        if args.json_out and not args.md_out:
            json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
            sys.stdout.write("\n")
        else:
            sys.stdout.write(report["markdown"])
        return 0
    try:
        text = Path(args.path).read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        print(say(args.lang, "找不到日志文件：") + args.path, file=sys.stderr)
        return 2
    report = analyze_log(text, lang=args.lang)
    _write(args.json_out, json.dumps(report, ensure_ascii=False, indent=2))
    _write(args.md_out, report["markdown"])
    if args.json_out and not args.md_out:
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(report["markdown"])
    return 0


def _write(path: str | None, text: str) -> None:
    if not path:
        return
    Path(path).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
