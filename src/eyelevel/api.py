"""HTTP API and the built web app."""

from __future__ import annotations

import json
import os
import threading
import time
from collections import OrderedDict
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from eyelevel import __version__
from eyelevel.audit import audit_url
from eyelevel.audit.engine import normalize_url
from eyelevel.bots import load_catalog
from eyelevel.http_client import guard_url
from eyelevel.i18n import normalize_lang, say
from eyelevel.layers import LAYERS
from eyelevel.logs import analyze_log
from eyelevel.monitor import MonitorStore, SiteLimitError, build_snippets

app = FastAPI(title="EyeLevel", version=__version__)

PUBLIC_INGEST_PATHS = {"/api/monitor/beacon", "/api/monitor/ingest"}


def cors_origins() -> list[str]:
    origins = ["https://farmertao.github.io"]
    extra = os.environ.get("EYELEVEL_CORS_ORIGINS", "")
    for item in extra.split(","):
        item = item.strip().rstrip("/")
        if item and item not in origins:
            origins.append(item)
    return origins


app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-EyeLevel-Key", "X-EyeLevel-View-Token", "Authorization"],
    max_age=600,
)


@app.middleware("http")
async def permissive_ingest_cors(request: Request, call_next):
    """Allow storefront beacons & edge workers from any merchant origin to post telemetry."""
    if request.url.path in PUBLIC_INGEST_PATHS:
        if request.method == "OPTIONS":
            return Response(
                status_code=204,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "POST, OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type, X-EyeLevel-Key, Authorization",
                    "Access-Control-Max-Age": "600",
                },
            )
        response = await call_next(request)
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-EyeLevel-Key, Authorization"
        return response
    return await call_next(request)


class RateLimiter:
    def __init__(self, limit_env: str = "EYELEVEL_RATE_LIMIT", default_limit: int = 6) -> None:
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()
        self._limit_env = limit_env
        self._default_limit = default_limit

    def allow(self, ip: str) -> bool:
        limit = max(1, int(os.environ.get(self._limit_env, str(self._default_limit))))
        window = max(1.0, float(os.environ.get("EYELEVEL_RATE_WINDOW", "600")))
        now = time.monotonic()
        with self._lock:
            hits = [stamp for stamp in self._hits.get(ip, []) if now - stamp < window]
            if len(hits) >= limit:
                self._hits[ip] = hits
                return False
            hits.append(now)
            self._hits[ip] = hits
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def prune(self) -> None:
        """Drop addresses with no hit inside the window, so the table cannot grow forever."""
        window = max(1.0, float(os.environ.get("EYELEVEL_RATE_WINDOW", "600")))
        now = time.monotonic()
        with self._lock:
            for ip in [ip for ip, hits in self._hits.items() if not hits or now - hits[-1] >= window]:
                del self._hits[ip]


class AuditSlots:
    """Caps audits running at once. Each one holds a worker thread for up to the audit budget."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active = 0

    def acquire(self) -> bool:
        try:
            limit = max(1, int(os.environ.get("EYELEVEL_MAX_CONCURRENT", "3")))
        except ValueError:
            limit = 3
        with self._lock:
            if self._active >= limit:
                return False
            self._active += 1
            return True

    def release(self) -> None:
        with self._lock:
            self._active = max(0, self._active - 1)

    def reset(self) -> None:
        with self._lock:
            self._active = 0


class ReportCache:
    """Recent reports by (url, lang, probe, pages), so repeat requests do not refetch a store."""

    def __init__(self, size: int = 64) -> None:
        self._items: OrderedDict[tuple, tuple[float, dict]] = OrderedDict()
        self._lock = threading.Lock()
        self._size = size

    @staticmethod
    def ttl() -> float:
        try:
            return max(0.0, float(os.environ.get("EYELEVEL_CACHE_TTL", "300")))
        except ValueError:
            return 300.0

    def get(self, key: tuple) -> tuple[dict, int] | None:
        ttl = self.ttl()
        if ttl <= 0:
            return None
        now = time.monotonic()
        with self._lock:
            found = self._items.get(key)
            if not found:
                return None
            stamp, report = found
            if now - stamp >= ttl:
                del self._items[key]
                return None
            self._items.move_to_end(key)
            return report, int(now - stamp)

    def put(self, key: tuple, report: dict) -> None:
        if self.ttl() <= 0:
            return
        with self._lock:
            self._items[key] = (time.monotonic(), report)
            self._items.move_to_end(key)
            while len(self._items) > self._size:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


limiter = RateLimiter()
site_limiter = RateLimiter(limit_env="EYELEVEL_SITE_RATE_LIMIT", default_limit=15)
log_limiter = RateLimiter(limit_env="EYELEVEL_LOG_RATE_LIMIT", default_limit=20)
ingest_limiter = RateLimiter(limit_env="EYELEVEL_INGEST_RATE_LIMIT", default_limit=300)
slots = AuditSlots()
cache = ReportCache()

_store_lock = threading.Lock()
_store: MonitorStore | None = None
_store_path: str | None = None


def get_monitor_store() -> MonitorStore:
    global _store, _store_path
    wanted = os.environ.get("EYELEVEL_DB_PATH") or "/tmp/eyelevel-monitor.db"
    with _store_lock:
        if _store is None or _store_path != wanted:
            _store = MonitorStore(wanted)
            _store_path = wanted
        return _store


def reset_monitor_store() -> None:
    global _store, _store_path
    with _store_lock:
        _store = None
        _store_path = None


class AuditRequest(BaseModel):
    url: str
    probe_ua: bool = False
    max_pages: int = Field(default=3, ge=1, le=10)
    lang: str = "en"
    fresh: bool = False

    @field_validator("lang")
    @classmethod
    def _lang(cls, value: str) -> str:
        return normalize_lang(value)


class LogTextRequest(BaseModel):
    text: str
    lang: str = "en"

    @field_validator("lang")
    @classmethod
    def _lang(cls, value: str) -> str:
        return normalize_lang(value)


class CreateSiteRequest(BaseModel):
    domain: str
    name: str = ""
    seed_sample: bool = False
    lang: str = "en"

    @field_validator("lang")
    @classmethod
    def _lang(cls, value: str) -> str:
        return normalize_lang(value)


def dist_dir() -> Path | None:
    override = os.environ.get("EYELEVEL_WEB_DIST")
    if override:
        path = Path(override)
        return path if path.is_dir() else None
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "web" / "dist"
        if candidate.is_dir():
            return candidate
    return None


def docs_root() -> Path | None:
    override = os.environ.get("EYELEVEL_DOCS", "")
    if not override:
        return None
    path = Path(override)
    return path if path.is_dir() else None


def client_ip(request: Request) -> str:
    """The address the rate limit counts.

    EYELEVEL_CLIENT_IP_HEADER lists headers to try, in order. The default puts
    CF-Connecting-IP first: Render sits behind Cloudflare, which sets it at the
    edge, so a client cannot forge it. X-Forwarded-For comes second because a
    client can prepend to it. An empty value uses the socket peer only.
    """
    names = os.environ.get("EYELEVEL_CLIENT_IP_HEADER", "cf-connecting-ip,x-forwarded-for")
    for name in (part.strip().lower() for part in names.split(",")):
        if not name:
            continue
        first = request.headers.get(name, "").split(",")[0].strip()
        if first:
            return first
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _bearer_token(request: Request) -> str:
    auth = (request.headers.get("authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return ""


def _ingest_key_from(request: Request, fallback: str = "") -> str:
    return (
        (request.headers.get("x-eyelevel-key") or "").strip()
        or _bearer_token(request)
        or (fallback or "").strip()
    )


def _view_token_from(request: Request, query_token: str = "") -> str:
    return (
        (request.headers.get("x-eyelevel-view-token") or "").strip()
        or (request.headers.get("x-eyelevel-key") or "").strip()
        or _bearer_token(request)
        or (query_token or "").strip()
    )


def _public_api_base(request: Request) -> str:
    override = (os.environ.get("EYELEVEL_PUBLIC_API_BASE") or "").strip().rstrip("/")
    if override:
        return override
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "https").split(",")[0].strip()
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc).split(",")[0].strip()
    if host:
        return f"{proto}://{host}"
    return str(request.base_url).rstrip("/")


def page_cap() -> int:
    try:
        cap = int(os.environ.get("EYELEVEL_MAX_PAGES", "3"))
    except ValueError:
        cap = 3
    return max(1, min(10, cap))


def audit_budget() -> float:
    try:
        budget = float(os.environ.get("EYELEVEL_AUDIT_TIMEOUT", "90"))
    except ValueError:
        budget = 90.0
    return max(5.0, budget)


def _file_under(root: Path, relative: str) -> Path | None:
    base = root.resolve()
    candidate = (base / relative).resolve()
    # is_relative_to, not a string prefix: /app/docs-old must not pass for /app/docs.
    if not candidate.is_relative_to(base):
        return None
    return candidate if candidate.is_file() else None


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "product": "EyeLevel", "version": __version__, "layer": "audit+monitor"}


@app.get("/api/meta")
def meta() -> dict:
    return {"product": "EyeLevel", "version": __version__, "layers": LAYERS, "bots": load_catalog()}


@app.post("/api/audit")
def post_audit(body: AuditRequest, request: Request) -> dict:
    try:
        normalized = normalize_url(body.url, lang=body.lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    pages = min(body.max_pages, page_cap())
    key = (normalized, body.lang, body.probe_ua, pages)
    if not body.fresh:
        hit = cache.get(key)
        if hit is not None:
            report, age = hit
            return {**report, "cache": {"hit": True, "age_seconds": age}}
    limiter.prune()
    if not limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say(body.lang, "请求太频繁，请稍后再试"))
    # After the rate limit: the guard resolves DNS, which should not be free to spam.
    blocked = guard_url(normalized)
    if blocked:
        raise HTTPException(status_code=400, detail=say(body.lang, blocked))
    if not slots.acquire():
        raise HTTPException(
            status_code=503,
            detail=say(body.lang, "服务器正在处理其他审计，请一分钟后再试"),
            headers={"Retry-After": "30"},
        )
    try:
        report = audit_url(
            normalized,
            probe_ua=body.probe_ua,
            max_pages=pages,
            lang=body.lang,
            timeout_s=audit_budget(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        slots.release()
    # An inconclusive run (the store rate-limited us, say) is worth retrying, so it is not kept.
    if (report.get("diagnosis") or {}).get("verdict") != "inconclusive":
        cache.put(key, report)
    return {**report, "cache": {"hit": False, "age_seconds": 0}}


@app.post("/api/logs")
async def post_logs(request: Request, file: UploadFile = File(...), lang: str = "en") -> dict:
    try:
        chosen = normalize_lang(lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    log_limiter.prune()
    if not log_limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say(chosen, "请求太频繁，请稍后再试"))
    raw = await file.read(8_000_000)
    if not raw:
        raise HTTPException(status_code=400, detail=say(chosen, "日志文件是空的"))
    text = raw.decode("utf-8", errors="replace")
    return analyze_log(text, lang=chosen)


@app.post("/api/logs/text")
def post_logs_text(body: LogTextRequest, request: Request) -> dict:
    log_limiter.prune()
    if not log_limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say(body.lang, "请求太频繁，请稍后再试"))
    if not body.text or not body.text.strip():
        raise HTTPException(status_code=400, detail=say(body.lang, "日志内容为空"))
    if len(body.text.encode("utf-8")) > 8_000_000:
        raise HTTPException(status_code=413, detail="Log payload exceeds 8 MB limit")
    return analyze_log(body.text, lang=body.lang)


@app.post("/api/monitor/sites")
def create_monitor_site(body: CreateSiteRequest, request: Request) -> dict:
    site_limiter.prune()
    if not site_limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say(body.lang, "请求太频繁，请稍后再试"))
    store = get_monitor_store()
    try:
        site = store.create_site(body.domain, body.name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=say(body.lang, str(exc))) from exc
    except SiteLimitError as exc:
        raise HTTPException(status_code=503, detail=say(body.lang, str(exc))) from exc
    seeded = None
    if body.seed_sample:
        seeded = store.seed_sample(site["site_id"], site["domain"])
    api_base = _public_api_base(request)
    snippets = build_snippets(site["site_id"], site["ingest_key"], site["domain"], api_base)
    return {
        **site,
        "api_base": api_base,
        "snippets": snippets,
        "seeded": seeded,
    }


@app.get("/api/monitor/sites/{site_id}/summary")
def monitor_site_summary(site_id: str, request: Request, days: int = 14, token: str = "", lang: str = "en") -> dict:
    try:
        chosen = normalize_lang(lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    tok = _view_token_from(request, token)
    if not tok:
        raise HTTPException(status_code=401, detail=say(chosen, "缺少查看令牌"))
    store = get_monitor_store()
    site = store.get_site_by_view_token(site_id, tok)
    if site is None:
        raise HTTPException(status_code=401, detail=say(chosen, "监控站点不存在或凭证无效"))
    can_write = store.get_site_by_ingest_key(tok, site_id=site_id) is not None
    report = store.summary(site, days=days)
    report["can_write"] = can_write
    if can_write:
        report["snippets"] = build_snippets(site["site_id"], tok, site["domain"], _public_api_base(request))
    return report


@app.post("/api/monitor/ingest")
async def monitor_ingest(request: Request) -> dict:
    ingest_limiter.prune()
    if not ingest_limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say("en", "请求太频繁，请稍后再试"))
    raw_bytes = await request.body()
    if len(raw_bytes) > 2_000_000:
        raise HTTPException(status_code=413, detail="Payload exceeds 2 MB limit")
    try:
        payload = json.loads(raw_bytes.decode("utf-8", errors="replace") or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="JSON body must be an object")

    key = _ingest_key_from(request, str(payload.get("key") or ""))
    if not key:
        raise HTTPException(status_code=401, detail=say("en", "缺少采集密钥"))
    store = get_monitor_store()
    site = store.get_site_by_ingest_key(key, site_id=payload.get("site_id"))
    if site is None:
        raise HTTPException(status_code=401, detail=say("en", "监控站点不存在或凭证无效"))

    if "events" in payload:
        events = payload["events"]
        if not isinstance(events, list):
            raise HTTPException(status_code=400, detail="events must be a list")
    else:
        events = [payload]

    if len(events) > 500:
        raise HTTPException(status_code=400, detail=say("en", "请求包含过多事件"))

    verify_ip = payload.get("verify_ip", True) is not False
    counts = store.ingest_events(site["site_id"], events, verify_ip=verify_ip)
    return {"ok": True, "site_id": site["site_id"], **counts}


@app.post("/api/monitor/beacon")
async def monitor_beacon(request: Request) -> dict:
    ingest_limiter.prune()
    if not ingest_limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say("en", "请求太频繁，请稍后再试"))
    raw_bytes = await request.body()
    if len(raw_bytes) > 64_000:
        raise HTTPException(status_code=413, detail="Beacon payload too large")
    try:
        payload = json.loads(raw_bytes.decode("utf-8", errors="replace") or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON beacon") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Beacon body must be a JSON object")

    key = _ingest_key_from(request, str(payload.get("key") or ""))
    if not key:
        raise HTTPException(status_code=401, detail=say("en", "缺少采集密钥"))
    store = get_monitor_store()
    site = store.get_site_by_ingest_key(key, site_id=payload.get("site_id"))
    if site is None:
        raise HTTPException(status_code=401, detail=say("en", "监控站点不存在或凭证无效"))

    event = {
        "ts": payload.get("ts") or payload.get("timestamp"),
        "url": payload.get("url") or payload.get("path") or "/",
        "referer": payload.get("referer") or payload.get("referrer") or "",
        "ua": payload.get("ua") or request.headers.get("user-agent") or "",
        "ip": payload.get("ip") or client_ip(request),
        "status": payload.get("status", 200),
        "signature_agent": payload.get("signature_agent") or request.headers.get("signature-agent") or "",
    }
    counts = store.ingest_events(site["site_id"], [event], verify_ip=True)
    return {"ok": True, "site_id": site["site_id"], **counts}


@app.post("/api/monitor/sites/{site_id}/import-log")
async def monitor_import_log(site_id: str, request: Request, lang: str = "en") -> dict:
    try:
        chosen = normalize_lang(lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    log_limiter.prune()
    if not log_limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say(chosen, "请求太频繁，请稍后再试"))
    key = _ingest_key_from(request)
    if not key:
        raise HTTPException(status_code=401, detail=say(chosen, "缺少采集密钥"))
    store = get_monitor_store()
    site = store.get_site_by_ingest_key(key, site_id=site_id)
    if site is None:
        raise HTTPException(status_code=401, detail=say(chosen, "监控站点不存在或凭证无效"))

    content_type = (request.headers.get("content-type") or "").lower()
    text = ""
    if "multipart/form-data" in content_type:
        form = await request.form()
        upload = form.get("file")
        if upload is not None and hasattr(upload, "read"):
            raw = await upload.read(8_000_000)
            text = raw.decode("utf-8", errors="replace")
        elif isinstance(form.get("text"), str):
            text = str(form.get("text"))
    elif "application/json" in content_type:
        raw = await request.body()
        if len(raw) > 8_000_000:
            raise HTTPException(status_code=413, detail="Log payload exceeds 8 MB limit")
        try:
            data = json.loads(raw.decode("utf-8", errors="replace") or "{}")
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid JSON") from exc
        if isinstance(data, dict):
            text = str(data.get("text") or "")
    else:
        raw = await request.body()
        if len(raw) > 8_000_000:
            raise HTTPException(status_code=413, detail="Log payload exceeds 8 MB limit")
        text = raw.decode("utf-8", errors="replace")

    if not text.strip():
        raise HTTPException(status_code=400, detail=say(chosen, "日志内容为空"))

    result = store.import_log(site["site_id"], text)
    return {"ok": True, "site_id": site["site_id"], **result}


@app.post("/api/monitor/sites/{site_id}/sample")
def monitor_seed_sample(site_id: str, request: Request, lang: str = "en") -> dict:
    try:
        chosen = normalize_lang(lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    key = _ingest_key_from(request)
    if not key:
        raise HTTPException(status_code=401, detail=say(chosen, "缺少采集密钥"))
    store = get_monitor_store()
    site = store.get_site_by_ingest_key(key, site_id=site_id)
    if site is None:
        raise HTTPException(status_code=401, detail=say(chosen, "监控站点不存在或凭证无效"))
    counts = store.seed_sample(site["site_id"], site["domain"])
    return {"ok": True, "site_id": site["site_id"], **counts}


@app.delete("/api/monitor/sites/{site_id}/events")
def monitor_clear_events(site_id: str, request: Request, lang: str = "en") -> dict:
    try:
        chosen = normalize_lang(lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    key = _ingest_key_from(request)
    if not key:
        raise HTTPException(status_code=401, detail=say(chosen, "缺少采集密钥"))
    store = get_monitor_store()
    site = store.get_site_by_ingest_key(key, site_id=site_id)
    if site is None:
        raise HTTPException(status_code=401, detail=say(chosen, "监控站点不存在或凭证无效"))
    deleted = store.clear_events(site["site_id"])
    return {"ok": True, "site_id": site["site_id"], "deleted": deleted}


@app.get("/")
def index():
    docs = docs_root()
    if docs and (docs / "index.html").is_file():
        return FileResponse(docs / "index.html")
    dist = dist_dir()
    if dist and (dist / "index.html").is_file():
        return FileResponse(dist / "index.html")
    return {
        "product": "EyeLevel",
        "version": __version__,
        "message": "No web page is configured. POST /api/audit to run an audit; the API reference is at /docs.",
    }


@app.get("/{path:path}")
def assets(path: str):
    if path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Unknown API route")
    docs = docs_root()
    if docs is not None:
        candidate = _file_under(docs, path)
        if candidate is not None:
            return FileResponse(candidate)
        index = docs / "index.html"
        if index.is_file() and "." not in Path(path).name:
            return FileResponse(index)
        raise HTTPException(status_code=404, detail="Not found")
    dist = dist_dir()
    if dist is None:
        raise HTTPException(status_code=404, detail="No web page is configured")
    candidate = _file_under(dist, path)
    if candidate is not None:
        return FileResponse(candidate)
    index = dist / "index.html"
    if index.is_file():
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="Not found")
