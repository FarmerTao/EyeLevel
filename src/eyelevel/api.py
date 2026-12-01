"""HTTP API and the built web app."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from eyelevel import __version__
from eyelevel.audit import audit_url
from eyelevel.bots import load_catalog
from eyelevel.i18n import normalize_lang, say
from eyelevel.layers import LAYERS
from eyelevel.logs import analyze_log

app = FastAPI(title="EyeLevel", version=__version__)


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


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "product": "EyeLevel", "version": __version__, "layer": "audit"}


@app.get("/api/meta")
def meta() -> dict:
    return {"product": "EyeLevel", "version": __version__, "layers": LAYERS, "bots": load_catalog()}


@app.post("/api/audit")
def post_audit(body: AuditRequest) -> dict:
    try:
        return audit_url(body.url, probe_ua=body.probe_ua, max_pages=body.max_pages, lang=body.lang)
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
    dist = dist_dir()
    if dist and (dist / "index.html").is_file():
        return FileResponse(dist / "index.html")
    return {"product": "EyeLevel", "message": "前端还没有构建。API 在 /api/audit 。"}


@app.get("/{path:path}")
def assets(path: str):
    if path.startswith("api/"):
        raise HTTPException(status_code=404, detail="未知接口")
    dist = dist_dir()
    if dist is None:
        raise HTTPException(status_code=404, detail="前端未构建")
    candidate = (dist / path).resolve()
    if not str(candidate).startswith(str(dist.resolve())):
        raise HTTPException(status_code=404, detail="路径无效")
    if candidate.is_file():
        return FileResponse(candidate)
    index = dist / "index.html"
    if index.is_file():
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="未找到")
