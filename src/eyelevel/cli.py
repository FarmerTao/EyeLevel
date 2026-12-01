"""Command line entry point.

    eyelevel audit URL [URL ...]   diagnose product pages
    eyelevel logs PATH             find AI crawlers in an access log
    eyelevel bots | layers         print the crawler catalog or the roadmap
    eyelevel serve                 run the API and the web page

Exit codes: 0 ok; 1 a --fail-on or --fail-under check failed; 2 bad input;
3 a check was asked for but the audit was inconclusive (rate limit, server
error, network), so it could not be confirmed either way.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

from eyelevel import __version__
from eyelevel.audit import audit_url
from eyelevel.bots import load_catalog
from eyelevel.i18n import say
from eyelevel.layers import LAYERS
from eyelevel.logs import analyze_log
from eyelevel.terminal import Painter, color_enabled, render_batch, render_summary, unicode_ok

EXIT_OK = 0
EXIT_CHECK_FAILED = 1
EXIT_BAD_INPUT = 2
EXIT_INCONCLUSIVE = 3
FAIL_ON = {"blocked": {"blocked"}, "needs-work": {"blocked", "needs_work"}}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eyelevel",
        description="Check whether AI shopping and answer agents can fetch, read and recommend a product page.",
        epilog="Run `eyelevel <command> --help` for the options of each command.",
    )
    parser.add_argument("--version", action="version", version=f"EyeLevel {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="command")

    audit = sub.add_parser(
        "audit",
        help="diagnose one or more product page URLs",
        description=(
            "Fetch each URL the way an agent would (raw HTML, no JavaScript), check robots.txt, "
            "structured data, sitemaps and vendor requirements, and print a verdict with the fixes to make first."
        ),
        epilog=(
            "exit codes: 0 ok; 1 --fail-on/--fail-under not met; 2 bad input; "
            "3 a check was requested but the audit was inconclusive."
        ),
    )
    audit.add_argument("urls", nargs="*", metavar="URL", help="product page URL; https:// is added when missing")
    audit.add_argument("--urls-file", metavar="FILE", help="read more URLs from a file, one per line (# starts a comment)")
    audit.add_argument("--lang", choices=("en", "zh"), default="en", help="report language (default: en)")
    audit.add_argument(
        "--format",
        choices=("summary", "markdown", "json"),
        default="summary",
        help="what to print: a short summary (default), the full Markdown report, or JSON",
    )
    audit.add_argument("--json", dest="json_out", metavar="FILE", help="also write the JSON report to FILE (one URL only)")
    audit.add_argument("--markdown", dest="md_out", metavar="FILE", help="also write the Markdown report to FILE (one URL only)")
    audit.add_argument("--out-dir", metavar="DIR", help="write <name>.json and <name>.md for every URL into DIR")
    audit.add_argument("--max-pages", type=int, default=3, metavar="N", help="for a home or collection page, audit up to N product pages (1-10, default 3)")
    audit.add_argument("--probe-ua", action="store_true", help="also request the page with each crawler user agent in the catalog (indicative only)")
    audit.add_argument("--timeout", type=float, default=120.0, metavar="SECONDS", help="stop new requests for one URL after this long (default 120)")
    audit.add_argument(
        "--fail-on",
        choices=tuple(FAIL_ON),
        help="exit 1 when a verdict is blocked; with needs-work, also when it needs work",
    )
    audit.add_argument("--fail-under", type=int, metavar="SCORE", help="exit 1 when the priority score is below SCORE")
    audit.add_argument("-q", "--quiet", action="store_true", help="no progress line on stderr")
    audit.add_argument("--no-color", action="store_true", help="plain text even on a terminal (NO_COLOR works too)")

    logs = sub.add_parser("logs", help="find AI crawlers in an access log and check their IP ranges")
    logs.add_argument("path", help="Combined log format, or Cloudflare / nginx JSON lines")
    logs.add_argument("--format", choices=("markdown", "json"), default="markdown", help="what to print (default: markdown)")
    logs.add_argument("--json", dest="json_out", metavar="FILE", help="also write the JSON report to FILE")
    logs.add_argument("--markdown", dest="md_out", metavar="FILE", help="also write the Markdown report to FILE")
    logs.add_argument("--lang", choices=("en", "zh"), default="en", help="report language (default: en)")

    bots = sub.add_parser("bots", help="list the AI crawler catalog")
    bots.add_argument("--json", action="store_true", help="print the raw catalog JSON")
    layers = sub.add_parser("layers", help="show which EyeLevel layers exist and which are planned")
    layers.add_argument("--json", action="store_true", help="print JSON")
    layers.add_argument("--lang", choices=("en", "zh"), default="en", help="language of the summaries (default: en)")

    serve = sub.add_parser("serve", help="serve the API and the docs/ web page")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8742)
    serve.add_argument("--docs", default="", help="directory of the static page (default: ./docs)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "serve":
        return _serve(args)
    if args.command == "bots":
        return _bots(args)
    if args.command == "layers":
        return _layers(args)
    if args.command == "audit":
        return _audit(args)
    return _logs(args)


def _serve(args) -> int:
    docs = Path(args.docs) if args.docs else Path.cwd() / "docs"
    os.environ["EYELEVEL_DOCS"] = str(docs.resolve())
    import uvicorn

    uvicorn.run("eyelevel.api:app", host=args.host, port=args.port)
    return EXIT_OK


def _bots(args) -> int:
    catalog = load_catalog()
    if args.json:
        json.dump(catalog, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return EXIT_OK
    rows = [("token", "operator", "purpose", "scored", "verified")]
    for bot in catalog["bots"]:
        rows.append(
            (
                bot["robots_token"],
                bot["operator"],
                bot["purpose"],
                "yes" if bot["affects_score"] else "no",
                "yes" if bot["verified"] else "no",
            )
        )
    _table(rows)
    return EXIT_OK


def _layers(args) -> int:
    if args.json:
        json.dump(LAYERS, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return EXIT_OK
    key = "summary" if args.lang == "zh" else "summary_en"
    rows = [("layer", "status", "summary")]
    rows.extend((layer["id"], layer["status"], layer[key]) for layer in LAYERS)
    _table(rows)
    return EXIT_OK


def _table(rows: list[tuple]) -> None:
    widths = [max(len(str(row[index])) for row in rows) for index in range(len(rows[0]) - 1)]
    for row in rows:
        cells = [str(cell).ljust(widths[index]) for index, cell in enumerate(row[:-1])]
        sys.stdout.write("  ".join(cells + [str(row[-1])]).rstrip() + "\n")


def _read_urls(args) -> list[str] | None:
    urls = [url for url in args.urls if url.strip()]
    if args.urls_file:
        try:
            text = Path(args.urls_file).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"eyelevel: cannot read {args.urls_file}: {exc.strerror or exc}", file=sys.stderr)
            return None
        for line in text.splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                urls.append(line)
    return urls


def _slug(url: str, taken: set[str]) -> str:
    parts = urlsplit(url if "://" in url else "https://" + url)
    base = re.sub(r"[^a-z0-9]+", "-", f"{parts.hostname or 'page'}{parts.path}".lower()).strip("-")[:80] or "page"
    name, number = base, 2
    while name in taken:
        name = f"{base}-{number}"
        number += 1
    taken.add(name)
    return name


class Progress:
    """One self-erasing status line on stderr while an audit runs."""

    def __init__(self, enabled: bool, lang: str):
        self.enabled = enabled
        self.lang = lang
        self.count = 0
        self.url = ""
        self.dot = " · " if unicode_ok(sys.stderr) else " - "

    def start(self, url: str) -> None:
        self.count = 0
        self.url = url
        self._write(("审计 " if self.lang == "zh" else "Auditing ") + url)

    def __call__(self, fetch: dict) -> None:
        self.count += 1
        result = fetch.get("status") or fetch.get("error") or "?"
        noun = "个请求" if self.lang == "zh" else ("request" if self.count == 1 else "requests")
        joiner = "" if self.lang == "zh" else " "
        self._write(f"{self.url}{self.dot}{self.count}{joiner}{noun}{self.dot}{fetch.get('label')} {result}")

    def done(self) -> None:
        if self.enabled:
            sys.stderr.write("\r\033[K")
            sys.stderr.flush()

    def _write(self, text: str) -> None:
        if not self.enabled:
            return
        columns = max(40, min(160, shutil.get_terminal_size((100, 24)).columns))
        sys.stderr.write("\r\033[K" + text[: columns - 1])
        sys.stderr.flush()


def _audit(args) -> int:
    urls = _read_urls(args)
    if urls is None:
        return EXIT_BAD_INPUT
    if not urls:
        print("eyelevel audit: give at least one URL, or --urls-file", file=sys.stderr)
        return EXIT_BAD_INPUT
    if len(urls) > 1 and (args.json_out or args.md_out):
        print("eyelevel audit: --json and --markdown take one URL; use --out-dir for several", file=sys.stderr)
        return EXIT_BAD_INPUT
    if not 1 <= args.max_pages <= 10:
        print("eyelevel audit: --max-pages must be between 1 and 10", file=sys.stderr)
        return EXIT_BAD_INPUT
    if args.fail_under is not None and not 0 <= args.fail_under <= 100:
        print("eyelevel audit: --fail-under must be between 0 and 100", file=sys.stderr)
        return EXIT_BAD_INPUT
    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)

    paint = Painter(color_enabled(sys.stdout, force_off=args.no_color), unicode_ok(sys.stdout))
    progress = Progress(not args.quiet and bool(getattr(sys.stderr, "isatty", lambda: False)()), args.lang)
    checking = bool(args.fail_on or args.fail_under is not None)
    codes: list[int] = []
    rows: list[dict] = []
    reports: list[dict] = []
    taken: set[str] = set()

    for url in urls:
        progress.start(url)
        try:
            report = audit_url(
                url,
                probe_ua=args.probe_ua,
                max_pages=args.max_pages,
                lang=args.lang,
                timeout_s=args.timeout,
                on_fetch=progress,
            )
        except ValueError as exc:
            progress.done()
            print(f"eyelevel audit: {url}: {exc}", file=sys.stderr)
            codes.append(EXIT_BAD_INPUT)
            rows.append({"url": url, "verdict": "", "label": "无效 URL" if args.lang == "zh" else "invalid URL", "score": None})
            continue
        progress.done()
        reports.append(report)
        diagnosis = report.get("diagnosis") or {}
        rows.append(
            {
                "url": report.get("input_url") or url,
                "verdict": diagnosis.get("verdict"),
                "label": diagnosis.get("label"),
                "score": (report.get("scores") or {}).get("overall"),
            }
        )
        codes.append(_exit_code(report, args) if checking else EXIT_OK)
        if args.json_out:
            _write(args.json_out, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        if args.md_out:
            _write(args.md_out, report["markdown"])
        if out_dir is not None:
            name = _slug(report.get("input_url") or url, taken)
            _write(str(out_dir / f"{name}.json"), json.dumps(report, ensure_ascii=False, indent=2) + "\n")
            _write(str(out_dir / f"{name}.md"), report["markdown"])
        if args.format == "summary":
            if len(urls) > 1 and len(reports) > 1:
                sys.stdout.write("\n" + "-" * 40 + "\n\n")
            sys.stdout.write(render_summary(report, lang=args.lang, paint=paint))
        elif args.format == "markdown":
            if len(reports) > 1:
                sys.stdout.write("\n---\n\n")
            sys.stdout.write(report["markdown"])
        sys.stdout.flush()

    if args.format == "json":
        payload = reports[0] if len(urls) == 1 and reports else reports
        json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    elif args.format == "summary" and len(urls) > 1:
        sys.stdout.write("\n" + render_batch(rows, lang=args.lang, paint=paint))
    return max(codes) if codes else EXIT_OK


def _exit_code(report: dict, args) -> int:
    diagnosis = report.get("diagnosis") or {}
    verdict = diagnosis.get("verdict")
    if verdict == "inconclusive":
        return EXIT_INCONCLUSIVE
    if args.fail_on and verdict in FAIL_ON[args.fail_on]:
        return EXIT_CHECK_FAILED
    score = (report.get("scores") or {}).get("overall")
    if args.fail_under is not None and (score is None or score < args.fail_under):
        return EXIT_CHECK_FAILED
    return EXIT_OK


def _logs(args) -> int:
    try:
        text = Path(args.path).read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        print(say(args.lang, "找不到日志文件：") + args.path, file=sys.stderr)
        return EXIT_BAD_INPUT
    report = analyze_log(text, lang=args.lang)
    if args.json_out:
        _write(args.json_out, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if args.md_out:
        _write(args.md_out, report["markdown"])
    if args.format == "json":
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(report["markdown"])
    return EXIT_OK


def _write(path: str | None, text: str) -> None:
    if not path:
        return
    target = Path(path)
    if target.parent and not target.parent.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
