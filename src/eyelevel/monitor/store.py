"""SQLite-backed AI crawler & exposure monitoring store."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from eyelevel.bots import load_bots, match_bot
from eyelevel.logs.analyze import (
    is_blocked_status,
    is_ok_status,
    is_product_url,
    match_ai_referral,
    match_signed_agent,
    normalize_url_path,
    parse_log_line,
    parse_timestamp,
    verify_ip_against_bot,
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sites (
    site_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT NOT NULL,
    ingest_key_hash TEXT NOT NULL UNIQUE,
    view_token_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    day TEXT NOT NULL,
    kind TEXT NOT NULL,
    bot_id TEXT NOT NULL,
    operator TEXT NOT NULL,
    purpose TEXT NOT NULL,
    verdict TEXT NOT NULL,
    referral_source TEXT NOT NULL,
    referral_label TEXT NOT NULL,
    ip TEXT NOT NULL,
    url TEXT NOT NULL,
    path TEXT NOT NULL,
    is_product INTEGER NOT NULL,
    status INTEGER,
    bytes INTEGER,
    elapsed_ms INTEGER,
    ua TEXT NOT NULL,
    referer TEXT NOT NULL,
    signature_agent TEXT NOT NULL,
    FOREIGN KEY (site_id) REFERENCES sites(site_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_events_site_ts ON events(site_id, ts DESC);
CREATE INDEX IF NOT EXISTS idx_events_site_day ON events(site_id, day);
CREATE INDEX IF NOT EXISTS idx_events_site_bot ON events(site_id, bot_id);
"""


def _hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_iso(dt: datetime | None = None) -> str:
    return (dt or _utc_now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_domain(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        raise ValueError("域名或站点名称无效")
    if "://" not in text:
        text = "https://" + text
    parsed = urlparse(text)
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host or "." not in host or len(host) > 253 or any(ch.isspace() for ch in host):
        raise ValueError("域名或站点名称无效")
    return host


class SiteLimitError(RuntimeError):
    """Raised when the configured maximum number of monitor sites is reached."""


class MonitorStore:
    """Lightweight SQLite store for real-time AI crawler and exposure telemetry."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        raw_path = db_path or os.environ.get("EYELEVEL_DB_PATH") or "/tmp/eyelevel-monitor.db"
        self.db_path = Path(raw_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(SCHEMA_SQL)
                conn.commit()
            finally:
                conn.close()

    @staticmethod
    def _max_sites() -> int:
        try:
            return max(10, int(os.environ.get("EYELEVEL_MAX_SITES", "500")))
        except ValueError:
            return 500

    @staticmethod
    def _max_events_per_site() -> int:
        try:
            return max(500, int(os.environ.get("EYELEVEL_MAX_EVENTS_PER_SITE", "25000")))
        except ValueError:
            return 25000

    def create_site(self, domain: str, name: str | None = None) -> dict:
        clean_domain = normalize_domain(domain)
        clean_name = (name or "").strip()[:80] or clean_domain
        site_id = "site_" + secrets.token_hex(6)
        ingest_key = "elk_" + secrets.token_urlsafe(24)
        view_token = "elv_" + secrets.token_urlsafe(24)
        created_at = _utc_iso()

        with self._lock:
            conn = self._connect()
            try:
                count = conn.execute("SELECT COUNT(*) FROM sites").fetchone()[0]
                if count >= self._max_sites():
                    raise SiteLimitError("监控站点数量已达当前服务器上限")
                conn.execute(
                    """
                    INSERT INTO sites (site_id, name, domain, ingest_key_hash, view_token_hash, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        site_id,
                        clean_name,
                        clean_domain,
                        _hash_secret(ingest_key),
                        _hash_secret(view_token),
                        created_at,
                    ),
                )
                conn.commit()
            finally:
                conn.close()

        return {
            "site_id": site_id,
            "name": clean_name,
            "domain": clean_domain,
            "ingest_key": ingest_key,
            "view_token": view_token,
            "created_at": created_at,
        }

    def get_site_by_ingest_key(self, ingest_key: str, *, site_id: str | None = None) -> dict | None:
        key = (ingest_key or "").strip()
        if not key:
            return None
        key_hash = _hash_secret(key)
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT site_id, name, domain, ingest_key_hash, created_at FROM sites WHERE ingest_key_hash = ?",
                    (key_hash,),
                ).fetchone()
            finally:
                conn.close()
        if row is None:
            return None
        if not hmac.compare_digest(row["ingest_key_hash"], key_hash):
            return None
        if site_id and row["site_id"] != site_id:
            return None
        return {
            "site_id": row["site_id"],
            "name": row["name"],
            "domain": row["domain"],
            "created_at": row["created_at"],
        }

    def get_site_by_view_token(self, site_id: str, token: str) -> dict | None:
        tok = (token or "").strip()
        if not site_id or not tok:
            return None
        tok_hash = _hash_secret(tok)
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT site_id, name, domain, ingest_key_hash, view_token_hash, created_at FROM sites WHERE site_id = ?",
                    (site_id,),
                ).fetchone()
            finally:
                conn.close()
        if row is None:
            return None
        # Accept either the read-only view_token or the owner's ingest_key
        if not (
            hmac.compare_digest(row["view_token_hash"], tok_hash)
            or hmac.compare_digest(row["ingest_key_hash"], tok_hash)
        ):
            return None
        return {
            "site_id": row["site_id"],
            "name": row["name"],
            "domain": row["domain"],
            "created_at": row["created_at"],
        }

    def ingest_events(
        self,
        site_id: str,
        raw_events: list[dict],
        *,
        verify_ip: bool = True,
        fetch_text=None,
        bots: list[dict] | None = None,
    ) -> dict:
        catalog = bots if bots is not None else load_bots()
        rows_to_insert: list[tuple] = []
        counts = {
            "accepted": 0,
            "ignored": 0,
            "crawler_events": 0,
            "signed_agent_events": 0,
            "referral_events": 0,
        }

        for raw in raw_events:
            if not isinstance(raw, dict):
                counts["ignored"] += 1
                continue
            ua = str(raw.get("ua") or raw.get("user_agent") or "").strip()[:600]
            referer = str(raw.get("referer") or raw.get("referrer") or "").strip()[:1000]
            if referer == "-":
                referer = ""
            sig_agent = str(raw.get("signature_agent") or "").strip()[:300]
            if sig_agent == "-":
                sig_agent = ""
            ip = str(raw.get("ip") or "").strip()[:64]
            url = str(raw.get("url") or raw.get("path") or "/").strip()[:1000] or "/"
            path = normalize_url_path(url)
            prod = 1 if is_product_url(path) else 0
            ts = parse_timestamp(raw.get("ts") or raw.get("timestamp")) or _utc_iso()
            day = ts[:10]
            status = _opt_int(raw.get("status"))
            size = _opt_int(raw.get("bytes"))
            elapsed_ms = _opt_int(raw.get("elapsed_ms"))

            bot = match_bot(ua, catalog) if ua else None
            if bot:
                if verify_ip:
                    verdict, _ = verify_ip_against_bot(ip, bot, fetch_text=fetch_text)
                else:
                    verdict = "ua_only"
                rows_to_insert.append(
                    (
                        site_id,
                        ts,
                        day,
                        "crawler",
                        bot["id"],
                        bot["operator"],
                        bot.get("purpose") or "unknown",
                        verdict,
                        "",
                        "",
                        ip,
                        url,
                        path,
                        prod,
                        status,
                        size,
                        elapsed_ms,
                        ua,
                        referer,
                        sig_agent,
                    )
                )
                counts["accepted"] += 1
                counts["crawler_events"] += 1
                continue

            signed = match_signed_agent(sig_agent)
            if signed:
                rows_to_insert.append(
                    (
                        site_id,
                        ts,
                        day,
                        "signed_agent",
                        signed["id"],
                        signed["operator"],
                        signed.get("purpose") or "agent_browser",
                        "signed_agent",
                        "",
                        "",
                        ip,
                        url,
                        path,
                        prod,
                        status,
                        size,
                        elapsed_ms,
                        ua,
                        referer,
                        sig_agent,
                    )
                )
                counts["accepted"] += 1
                counts["signed_agent_events"] += 1
                continue

            ref = match_ai_referral(referer, url)
            if ref:
                rows_to_insert.append(
                    (
                        site_id,
                        ts,
                        day,
                        "referral",
                        "",
                        "",
                        "referral",
                        "referral",
                        ref["id"],
                        ref["label"],
                        ip,
                        url,
                        path,
                        prod,
                        status if status is not None else 200,
                        size,
                        elapsed_ms,
                        ua,
                        referer,
                        sig_agent,
                    )
                )
                counts["accepted"] += 1
                counts["referral_events"] += 1
                continue

            counts["ignored"] += 1

        if rows_to_insert:
            cap = self._max_events_per_site()
            with self._lock:
                conn = self._connect()
                try:
                    conn.executemany(
                        """
                        INSERT INTO events (
                            site_id, ts, day, kind, bot_id, operator, purpose, verdict,
                            referral_source, referral_label, ip, url, path, is_product,
                            status, bytes, elapsed_ms, ua, referer, signature_agent
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        rows_to_insert,
                    )
                    total = conn.execute(
                        "SELECT COUNT(*) FROM events WHERE site_id = ?",
                        (site_id,),
                    ).fetchone()[0]
                    if total > cap:
                        excess = total - cap
                        conn.execute(
                            """
                            DELETE FROM events WHERE id IN (
                                SELECT id FROM events WHERE site_id = ? ORDER BY ts ASC, id ASC LIMIT ?
                            )
                            """,
                            (site_id, excess),
                        )
                    conn.commit()
                finally:
                    conn.close()

        return counts

    def import_log(
        self,
        site_id: str,
        text: str,
        *,
        verify_ip: bool = True,
        fetch_text=None,
        max_events: int = 5000,
    ) -> dict:
        lines_read = 0
        lines_parsed = 0
        lines_skipped = 0
        parsed_events: list[dict] = []
        truncated = False
        for line in text.splitlines():
            lines_read += 1
            if not line.strip():
                continue
            row = parse_log_line(line)
            if row is None:
                lines_skipped += 1
                continue
            lines_parsed += 1
            if len(parsed_events) < max_events:
                parsed_events.append(row)
            else:
                truncated = True
        result = self.ingest_events(site_id, parsed_events, verify_ip=verify_ip, fetch_text=fetch_text)
        return {
            "lines_read": lines_read,
            "lines_parsed": lines_parsed,
            "lines_skipped": lines_skipped,
            "truncated": truncated,
            **result,
        }

    def clear_events(self, site_id: str) -> int:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM events WHERE site_id = ?", (site_id,))
                conn.commit()
                return cur.rowcount
            finally:
                conn.close()

    def seed_sample(self, site_id: str, domain: str) -> dict:
        """Populate a realistic 14-day demonstration dataset without outbound network calls."""
        now = _utc_now().replace(minute=15, second=0, microsecond=0)
        sample_prefixes = {
            "https://openai.com/searchbot.json": '{"prefixes":[{"ipv4Prefix":"192.0.2.0/24"}]}',
            "https://openai.com/chatgpt-user.json": '{"prefixes":[{"ipv4Prefix":"192.0.2.0/24"}]}',
            "https://openai.com/gptbot.json": '{"prefixes":[{"ipv4Prefix":"192.0.2.0/24"}]}',
            "https://developers.google.com/static/crawling/ipranges/common-crawlers.json": '{"prefixes":[{"ipv4Prefix":"198.51.100.0/24"}]}',
            "https://developers.google.com/static/search/apis/ipranges/googlebot.json": '{"prefixes":[{"ipv4Prefix":"198.51.100.0/24"}]}',
            "https://developers.google.com/static/search/apis/ipranges/special-crawlers.json": '{"prefixes":[{"ipv4Prefix":"198.51.100.0/24"}]}',
            "https://www.perplexity.ai/perplexitybot.json": '{"prefixes":[{"ipv4Prefix":"203.0.113.0/24"}]}',
            "https://www.perplexity.ai/perplexity-user.json": '{"prefixes":[{"ipv4Prefix":"203.0.113.0/24"}]}',
            "https://www.bing.com/toolbox/bingbot.json": '{"prefixes":[{"ipv4Prefix":"198.51.100.0/24"}]}',
        }

        def fake_fetch(url: str) -> str:
            if url in sample_prefixes:
                return sample_prefixes[url]
            raise RuntimeError(f"no sample list for {url}")

        products = [
            "/products/titanium-magsafe-case",
            "/products/usb-c-gan-charger-65w",
            "/products/magnetic-wallet-stand",
            "/products/braided-thunderbolt-cable",
            "/collections/accessories",
            "/",
        ]
        events: list[dict] = []
        for offset in range(13, -1, -1):
            base = now - timedelta(days=offset)
            # Verified OpenAI search indexing + user fetch
            events.append({
                "ts": _utc_iso(base - timedelta(hours=3)),
                "ip": "192.0.2.14",
                "url": f"https://{domain}{products[offset % 4]}",
                "status": 200,
                "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
            })
            if offset % 2 == 0:
                events.append({
                    "ts": _utc_iso(base - timedelta(hours=2)),
                    "ip": "192.0.2.28",
                    "url": f"https://{domain}{products[(offset + 1) % 4]}",
                    "status": 200,
                    "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
                })
            # Verified Google Storebot + Googlebot
            events.append({
                "ts": _utc_iso(base - timedelta(hours=5)),
                "ip": "198.51.100.42",
                "url": f"https://{domain}{products[offset % 5]}",
                "status": 200,
                "ua": "Mozilla/5.0 (compatible; Storebot-Google/1.0)",
            })
            if offset % 3 == 0:
                events.append({
                    "ts": _utc_iso(base - timedelta(hours=6)),
                    "ip": "198.51.100.19",
                    "url": f"https://{domain}/sitemap.xml",
                    "status": 200,
                    "ua": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
                })
            # Perplexity: mix of 200 and WAF 403 block on one flagship product
            events.append({
                "ts": _utc_iso(base - timedelta(hours=4)),
                "ip": "203.0.113.11",
                "url": f"https://{domain}{products[2] if offset % 3 == 0 else products[offset % 4]}",
                "status": 403 if offset % 3 == 0 else 200,
                "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
            })
            # Claude-SearchBot (no official IP list published -> ua_only)
            if offset % 2 == 1:
                events.append({
                    "ts": _utc_iso(base - timedelta(hours=1)),
                    "ip": "198.18.0.55",
                    "url": f"https://{domain}{products[offset % 4]}",
                    "status": 200,
                    "ua": "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://anthropic.com)",
                })
            # Spoofed ChatGPT-User scraper blocked with 429 on some days
            if offset in (1, 5, 10):
                events.append({
                    "ts": _utc_iso(base - timedelta(hours=7)),
                    "ip": "198.18.99.201",
                    "url": f"https://{domain}/products/titanium-magsafe-case",
                    "status": 429,
                    "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
                })
            # OpenAI RFC 9421 Signature-Agent Cloud Browser visit
            if offset in (0, 2, 6):
                events.append({
                    "ts": _utc_iso(base - timedelta(minutes=40)),
                    "ip": "192.0.2.88",
                    "url": f"https://{domain}{products[offset % 3]}",
                    "status": 200,
                    "ua": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
                    "signature_agent": '"https://chatgpt.com"',
                })
            # Human AI referrals landing on product pages
            events.append({
                "ts": _utc_iso(base - timedelta(minutes=25)),
                "ip": "",
                "url": f"https://{domain}{products[offset % 3]}?utm_source=chatgpt.com",
                "status": 200,
                "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/135.0.0.0 Safari/537.36",
                "referer": "https://chatgpt.com/",
            })
            if offset % 2 == 0:
                events.append({
                    "ts": _utc_iso(base - timedelta(minutes=10)),
                    "ip": "",
                    "url": f"https://{domain}{products[(offset + 1) % 3]}",
                    "status": 200,
                    "ua": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
                    "referer": "https://www.perplexity.ai/",
                })
            if offset in (0, 3, 7, 11):
                events.append({
                    "ts": _utc_iso(base - timedelta(minutes=5)),
                    "ip": "",
                    "url": f"https://{domain}/products/titanium-magsafe-case",
                    "status": 200,
                    "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/135.0.0.0 Safari/537.36",
                    "referer": "https://gemini.google.com/",
                })

        return self.ingest_events(site_id, events, verify_ip=True, fetch_text=fake_fetch)

    def summary(self, site: dict, *, days: int = 14) -> dict:
        window_days = max(1, min(90, int(days)))
        site_id = site["site_id"]
        today = _utc_now().date()
        start_date = today - timedelta(days=window_days - 1)
        start_day = start_date.isoformat()

        with self._lock:
            conn = self._connect()
            try:
                all_time_events = conn.execute(
                    "SELECT COUNT(*) FROM events WHERE site_id = ?",
                    (site_id,),
                ).fetchone()[0]
                rows = conn.execute(
                    """
                    SELECT ts, day, kind, bot_id, operator, purpose, verdict,
                           referral_source, referral_label, ip, url, path, is_product,
                           status, bytes, elapsed_ms, ua, referer, signature_agent
                    FROM events
                    WHERE site_id = ? AND day >= ?
                    ORDER BY ts DESC, id DESC
                    """,
                    (site_id, start_day),
                ).fetchall()
            finally:
                conn.close()

        timeline_map: dict[str, dict] = {}
        for i in range(window_days):
            d = (start_date + timedelta(days=i)).isoformat()
            timeline_map[d] = {
                "day": d,
                "crawler_hits": 0,
                "verified_hits": 0,
                "blocked_hits": 0,
                "spoofed_hits": 0,
                "ai_referrals": 0,
            }

        totals = {
            "total_events": len(rows),
            "crawler_hits": 0,
            "verified_hits": 0,
            "spoofed_hits": 0,
            "ua_only_hits": 0,
            "range_match_unverified": 0,
            "signed_agent_hits": 0,
            "ok_hits": 0,
            "blocked_hits": 0,
            "unique_urls": 0,
            "product_urls": 0,
            "ai_referrals": 0,
            "active_bots": 0,
            "last_event_at": rows[0]["ts"] if rows else None,
        }

        by_bot: dict[str, dict] = {}
        bot_urls: dict[str, set[str]] = {}
        bot_prods: dict[str, set[str]] = {}
        by_op: dict[str, dict] = {}
        op_urls: dict[str, set[str]] = {}
        pages: dict[str, dict] = {}
        blocked_map: dict[tuple[str, str, int], dict] = {}
        by_ref: dict[str, dict] = {}
        ref_urls: dict[str, set[str]] = {}
        ref_prods: dict[str, set[str]] = {}
        crawled_urls: set[str] = set()
        crawled_prods: set[str] = set()

        def _page_bucket(path: str, is_prod: bool) -> dict:
            return pages.setdefault(
                path,
                {
                    "path": path,
                    "is_product": is_prod,
                    "crawler_hits": 0,
                    "verified_hits": 0,
                    "blocked_hits": 0,
                    "ai_referrals": 0,
                    "bots": Counter(),
                    "referral_sources": Counter(),
                    "statuses": Counter(),
                    "last_seen": None,
                },
            )

        for row in rows:
            kind = row["kind"]
            ts = row["ts"]
            day = row["day"]
            path = row["path"]
            is_prod = bool(row["is_product"])
            status = row["status"]
            tday = timeline_map.get(day)
            page = _page_bucket(path, is_prod)
            if page["last_seen"] is None or ts > page["last_seen"]:
                page["last_seen"] = ts

            if kind in ("crawler", "signed_agent"):
                totals["crawler_hits"] += 1
                verdict = row["verdict"]
                if verdict == "verified":
                    totals["verified_hits"] += 1
                elif verdict == "spoofed":
                    totals["spoofed_hits"] += 1
                elif verdict == "ua_only":
                    totals["ua_only_hits"] += 1
                elif verdict == "range_match_unverified":
                    totals["range_match_unverified"] += 1
                elif verdict == "signed_agent":
                    totals["signed_agent_hits"] += 1

                ok_flag = is_ok_status(status)
                blocked_flag = is_blocked_status(status)
                if ok_flag:
                    totals["ok_hits"] += 1
                if blocked_flag:
                    totals["blocked_hits"] += 1

                crawled_urls.add(path)
                if is_prod:
                    crawled_prods.add(path)

                bot_id = row["bot_id"] or "unknown"
                operator = row["operator"] or "Unknown"
                bucket = by_bot.setdefault(
                    bot_id,
                    {
                        "id": bot_id,
                        "operator": operator,
                        "purpose": row["purpose"] or "unknown",
                        "hits": 0,
                        "verified": 0,
                        "spoofed": 0,
                        "ua_only": 0,
                        "range_match_unverified": 0,
                        "signed_agent": 0,
                        "ok_hits": 0,
                        "blocked_hits": 0,
                        "unique_urls": 0,
                        "product_urls": 0,
                        "last_seen": ts,
                        "statuses": Counter(),
                    },
                )
                bucket["hits"] += 1
                if verdict in bucket:
                    bucket[verdict] += 1
                if ok_flag:
                    bucket["ok_hits"] += 1
                if blocked_flag:
                    bucket["blocked_hits"] += 1
                if status is not None:
                    bucket["statuses"][str(status)] += 1
                if ts > bucket["last_seen"]:
                    bucket["last_seen"] = ts
                bot_urls.setdefault(bot_id, set()).add(path)
                if is_prod:
                    bot_prods.setdefault(bot_id, set()).add(path)

                ob = by_op.setdefault(
                    operator,
                    {"operator": operator, "hits": 0, "verified": 0, "blocked": 0, "unique_urls": 0},
                )
                ob["hits"] += 1
                if verdict == "verified":
                    ob["verified"] += 1
                if blocked_flag:
                    ob["blocked"] += 1
                op_urls.setdefault(operator, set()).add(path)

                page["crawler_hits"] += 1
                if verdict == "verified":
                    page["verified_hits"] += 1
                if blocked_flag:
                    page["blocked_hits"] += 1
                page["bots"][bot_id] += 1
                if status is not None:
                    page["statuses"][str(status)] += 1

                if blocked_flag and status is not None:
                    bkey = (bot_id, path, status)
                    alert = blocked_map.setdefault(
                        bkey,
                        {
                            "bot_id": bot_id,
                            "operator": operator,
                            "path": path,
                            "is_product": is_prod,
                            "status": status,
                            "hits": 0,
                            "verified_hits": 0,
                            "last_seen": ts,
                        },
                    )
                    alert["hits"] += 1
                    if verdict == "verified":
                        alert["verified_hits"] += 1
                    if ts > alert["last_seen"]:
                        alert["last_seen"] = ts

                if tday is not None:
                    tday["crawler_hits"] += 1
                    if verdict == "verified":
                        tday["verified_hits"] += 1
                    if blocked_flag:
                        tday["blocked_hits"] += 1
                    if verdict == "spoofed":
                        tday["spoofed_hits"] += 1

            elif kind == "referral":
                totals["ai_referrals"] += 1
                src = row["referral_source"] or "other"
                label = row["referral_label"] or src
                rb = by_ref.setdefault(
                    src,
                    {
                        "source": src,
                        "label": label,
                        "clicks": 0,
                        "unique_urls": 0,
                        "product_urls": 0,
                        "last_seen": ts,
                    },
                )
                rb["clicks"] += 1
                if ts > rb["last_seen"]:
                    rb["last_seen"] = ts
                ref_urls.setdefault(src, set()).add(path)
                if is_prod:
                    ref_prods.setdefault(src, set()).add(path)

                page["ai_referrals"] += 1
                page["referral_sources"][src] += 1
                if tday is not None:
                    tday["ai_referrals"] += 1

        totals["unique_urls"] = len(crawled_urls)
        totals["product_urls"] = len(crawled_prods)
        totals["active_bots"] = len(by_bot)

        by_bot_list = []
        for bot_id, bucket in by_bot.items():
            bucket["statuses"] = dict(bucket["statuses"])
            bucket["unique_urls"] = len(bot_urls.get(bot_id) or ())
            bucket["product_urls"] = len(bot_prods.get(bot_id) or ())
            by_bot_list.append(bucket)
        by_bot_list.sort(key=lambda b: (-b["hits"], b["id"]))

        by_op_list = []
        for op, ob in by_op.items():
            ob["unique_urls"] = len(op_urls.get(op) or ())
            by_op_list.append(ob)
        by_op_list.sort(key=lambda o: (-o["hits"], o["operator"]))

        top_pages = []
        for page in pages.values():
            top_pages.append(
                {
                    "path": page["path"],
                    "is_product": page["is_product"],
                    "crawler_hits": page["crawler_hits"],
                    "verified_hits": page["verified_hits"],
                    "blocked_hits": page["blocked_hits"],
                    "ai_referrals": page["ai_referrals"],
                    "bots": [b for b, _ in page["bots"].most_common(8)],
                    "referral_sources": [s for s, _ in page["referral_sources"].most_common(6)],
                    "statuses": dict(page["statuses"]),
                    "last_seen": page["last_seen"],
                }
            )
        top_pages.sort(key=lambda p: (-(p["crawler_hits"] + p["ai_referrals"]), -p["verified_hits"], p["path"]))

        by_ref_list = []
        for src, rb in by_ref.items():
            rb["unique_urls"] = len(ref_urls.get(src) or ())
            rb["product_urls"] = len(ref_prods.get(src) or ())
            by_ref_list.append(rb)
        by_ref_list.sort(key=lambda r: (-r["clicks"], r["source"]))

        blocked_alerts = sorted(
            blocked_map.values(),
            key=lambda a: (-a["hits"], -a["verified_hits"], a["bot_id"], a["path"]),
        )[:20]

        recent_events = [
            {
                "ts": r["ts"],
                "kind": r["kind"],
                "bot_id": r["bot_id"],
                "operator": r["operator"],
                "purpose": r["purpose"],
                "verdict": r["verdict"],
                "referral_source": r["referral_source"],
                "referral_label": r["referral_label"],
                "ip": r["ip"],
                "path": r["path"],
                "is_product": bool(r["is_product"]),
                "status": r["status"],
                "referer": r["referer"],
                "signature_agent": r["signature_agent"],
                "ua": r["ua"],
            }
            for r in rows[:50]
        ]

        return {
            "product": "EyeLevel",
            "kind": "monitor_summary",
            "site": site,
            "window_days": window_days,
            "all_time_events": all_time_events,
            "totals": totals,
            "by_bot": by_bot_list,
            "by_operator": by_op_list,
            "top_pages": top_pages[:30],
            "by_referral": by_ref_list,
            "blocked_alerts": blocked_alerts,
            "timeline": [timeline_map[day] for day in sorted(timeline_map)],
            "recent_events": recent_events,
        }


def _opt_int(value) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
