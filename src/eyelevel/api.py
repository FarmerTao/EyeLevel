"""HTTP API and the built web app."""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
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

app = FastAPI(title="EyeLevel", version=__version__)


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
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
    max_age=600,
)


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, ip: str) -> bool:
        limit = max(1, int(os.environ.get("EYELEVEL_RATE_LIMIT", "6")))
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


limiter = RateLimiter()


class AuditRequest(BaseModel):
    url: str
    probe_ua: bool = False
    max_pages: int = Field(default=3, ge=1, le=10)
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
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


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
    candidate = (root / relative).resolve()
    if not str(candidate).startswith(str(root.resolve())):
        return None
    return candidate if candidate.is_file() else None


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "product": "EyeLevel", "version": __version__, "layer": "audit"}


@app.get("/api/meta")
def meta() -> dict:
    return {"product": "EyeLevel", "version": __version__, "layers": LAYERS, "bots": load_catalog()}


@app.post("/api/audit")
def post_audit(body: AuditRequest, request: Request) -> dict:
    if not limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail=say(body.lang, "请求太频繁，请稍后再试"))
    try:
        normalized = normalize_url(body.url, lang=body.lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    blocked = guard_url(normalized)
    if blocked:
        raise HTTPException(status_code=400, detail=say(body.lang, blocked))
    try:
        return audit_url(
            normalized,
            probe_ua=body.probe_ua,
            max_pages=min(body.max_pages, page_cap()),
            lang=body.lang,
            timeout_s=audit_budget(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/logs")
async def post_logs(file: UploadFile = File(...), lang: str = "en") -> dict:
    try:
        chosen = normalize_lang(lang)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    raw = await file.read(8_000_000)
    if not raw:
        raise HTTPException(status_code=400, detail=say(chosen, "日志文件是空的"))
    text = raw.decode("utf-8", errors="replace")
    return analyze_log(text, lang=chosen)


@app.get("/")
def index():
    docs = docs_root()
    if docs and (docs / "index.html").is_file():
        return FileResponse(docs / "index.html")
    dist = dist_dir()
    if dist and (dist / "index.html").is_file():
        return FileResponse(dist / "index.html")
    return {"product": "EyeLevel", "message": "前端还没有构建。API 在 /api/audit 。"}


@app.get("/{path:path}")
def assets(path: str):
    if path.startswith("api/"):
        raise HTTPException(status_code=404, detail="未知接口")
    docs = docs_root()
    if docs is not None:
        candidate = _file_under(docs, path)
        if candidate is not None:
            return FileResponse(candidate)
        index = docs / "index.html"
        if index.is_file() and "." not in Path(path).name:
            return FileResponse(index)
        raise HTTPException(status_code=404, detail="未找到")
    dist = dist_dir()
    if dist is None:
        raise HTTPException(status_code=404, detail="前端未构建")
    candidate = _file_under(dist, path)
    if candidate is not None:
        return FileResponse(candidate)
    index = dist / "index.html"
    if index.is_file():
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="未找到")
