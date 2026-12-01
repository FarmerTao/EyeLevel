"""Polite, size-capped HTTP fetches with a basic SSRF guard."""

from __future__ import annotations

import codecs
import ipaddress
import re
import socket
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit

import httpx

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
MAX_BYTES = 3_500_000
MAX_REDIRECTS = 5


@dataclass
class FetchResult:
    requested_url: str
    final_url: str
    status: int | None
    headers: dict[str, str]
    text: str
    elapsed_ms: int
    redirects: list[str] = field(default_factory=list)
    error: str | None = None
    truncated: bool = False
    user_agent: str = ""
    content_type: str = ""

    @property
    def ok(self) -> bool:
        return self.error is None and self.status is not None and 200 <= self.status < 300


_METADATA_HOSTS = {
    "metadata.google.internal",
    "metadata.goog",
    "instance-data",
}


def ip_is_blocked(value: str) -> bool:
    try:
        addr = ipaddress.ip_address(value)
    except ValueError:
        return True
    mapped = getattr(addr, "ipv4_mapped", None)
    if mapped is not None:
        addr = mapped
    if (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    ):
        return True
    return not addr.is_global


def guard_url(url: str) -> str | None:
    """Return a refusal when the URL must not be fetched. Unknown DNS is allowed through."""
    parts = urlsplit((url or "").strip())
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
        return "只接受 http 或 https 的公开页面 URL"
    return _guard_host(parts.hostname, unresolved_ok=True)


def _guard_host(hostname: str, unresolved_ok: bool = False) -> str | None:
    host = (hostname or "").strip().rstrip(".").lower()
    if not host:
        return "URL 没有主机名"
    if (
        host in {"localhost", "localhost.localdomain"}
        or host in _METADATA_HOSTS
        or host.endswith(".local")
        or host.endswith(".internal")
        or host.endswith(".localhost")
    ):
        return f"拒绝访问内部主机 {host}"
    if re.fullmatch(r"\d{1,10}", host) or re.fullmatch(r"0x[0-9a-f]+", host):
        return f"拒绝访问非公网地址 {host}"
    if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", host):
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return f"拒绝访问非公网地址 {host}"
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None:
        if ip_is_blocked(str(literal)):
            return f"拒绝访问非公网地址 {host}"
        return None
    try:
        previous = socket.getdefaulttimeout()
        socket.setdefaulttimeout(5.0)
        try:
            infos = socket.getaddrinfo(host, None)
        finally:
            socket.setdefaulttimeout(previous)
    except socket.gaierror as exc:
        if unresolved_ok:
            return None
        return f"无法解析主机 {host}: {exc}"
    if not infos:
        return None if unresolved_ok else f"无法解析主机 {host}"
    for info in infos:
        ip = info[4][0]
        if ip_is_blocked(ip):
            return f"主机 {host} 解析到非公网地址 {ip}"
    return None


def _retry_delay(headers: dict[str, str]) -> float:
    """Seconds to wait after a 429: Retry-After (seconds or HTTP date), 1 to 8 s."""
    raw = (headers.get("retry-after") or "").strip()
    if raw.isdigit():
        return min(8.0, max(1.0, float(raw)))
    if raw:
        try:
            when = parsedate_to_datetime(raw)
        except (TypeError, ValueError, IndexError):
            when = None
        if when is not None:
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            seconds = (when - datetime.now(timezone.utc)).total_seconds()
            return min(8.0, max(1.0, seconds))
    return 2.5


_META_CHARSET = re.compile(
    rb"""<meta[^>]+charset\s*=\s*["']?\s*([a-z0-9_.:-]+)""",
    re.I,
)


def sniff_charset(raw: bytes) -> str | None:
    """Charset from a <meta> tag in the first 4 KB, when the header names none."""
    match = _META_CHARSET.search(raw[:4096])
    if not match:
        return None
    name = match.group(1).decode("ascii", "ignore").strip().lower()
    try:
        return codecs.lookup(name).name
    except LookupError:
        return None


def _flatten_headers(headers: httpx.Headers) -> dict[str, str]:
    out: dict[str, str] = {}
    for key in headers.keys():
        values = headers.get_list(key)
        out[key.lower()] = ", ".join(values)
    return out


class HttpClient:
    def __init__(
        self,
        min_interval: float = 0.35,
        timeout: float = 12.0,
        max_bytes: int = MAX_BYTES,
        deadline: float | None = None,
    ):
        self.min_interval = min_interval
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.deadline = deadline
        self._last = 0.0
        self._client = httpx.Client(
            timeout=httpx.Timeout(timeout, connect=5.0),
            follow_redirects=False,
            http2=True,
            headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
                "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
            },
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "HttpClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def _pace(self) -> None:
        wait = self.min_interval - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()

    def get(self, url: str, *, user_agent: str, timeout: float | None = None) -> FetchResult:
        started = time.perf_counter()
        current = url
        redirects: list[str] = []
        seen: set[str] = set()
        req_timeout = timeout or self.timeout
        rate_retries = 1
        hops = 0
        while hops <= MAX_REDIRECTS:
            if self.deadline is not None and time.monotonic() >= self.deadline:
                return self._error(url, current, redirects, user_agent, started, "请求超时")
            if current in seen:
                return self._error(url, current, redirects, user_agent, started, "重定向循环")
            seen.add(current)
            parts = urlsplit(current)
            if parts.scheme not in {"http", "https"} or not parts.hostname:
                return self._error(url, current, redirects, user_agent, started, "只允许 http 和 https URL")
            blocked = _guard_host(parts.hostname)
            if blocked:
                return self._error(url, current, redirects, user_agent, started, blocked)
            self._pace()
            try:
                with self._client.stream(
                    "GET",
                    current,
                    headers={"User-Agent": user_agent},
                    timeout=req_timeout,
                ) as response:
                    status = response.status_code
                    headers = _flatten_headers(response.headers)
                    content_type = headers.get("content-type", "")
                    if status in {301, 302, 303, 307, 308} and headers.get("location"):
                        nxt = urljoin(str(response.url), headers["location"])
                        redirects.append(nxt)
                        current = nxt
                        hops += 1
                        continue
                    chunks: list[bytes] = []
                    size = 0
                    truncated = False
                    for chunk in response.iter_bytes():
                        if not chunk:
                            continue
                        room = self.max_bytes - size
                        if room <= 0:
                            truncated = True
                            break
                        if len(chunk) > room:
                            chunks.append(chunk[:room])
                            truncated = True
                            break
                        chunks.append(chunk)
                        size += len(chunk)
                        # A server that drips bytes must not outlast the audit budget.
                        if self.deadline is not None and time.monotonic() >= self.deadline:
                            truncated = True
                            break
                    raw = b"".join(chunks)
                    header_charset = response.charset_encoding
            except httpx.TimeoutException:
                return self._error(url, current, redirects, user_agent, started, "请求超时")
            except httpx.HTTPError as exc:
                return self._error(url, current, redirects, user_agent, started, f"请求失败: {exc.__class__.__name__}")
            if status == 429 and rate_retries > 0:
                rate_retries -= 1
                delay = _retry_delay(headers)
                if self.deadline is None or time.monotonic() + delay < self.deadline:
                    seen.discard(current)
                    time.sleep(delay)
                    continue
            encoding = header_charset or sniff_charset(raw) or "utf-8"
            try:
                text = raw.decode(encoding, errors="replace")
            except LookupError:
                text = raw.decode("utf-8", errors="replace")
            elapsed = int((time.perf_counter() - started) * 1000)
            return FetchResult(
                requested_url=url,
                final_url=current,
                status=status,
                headers=headers,
                text=text,
                elapsed_ms=elapsed,
                redirects=redirects,
                truncated=truncated,
                user_agent=user_agent,
                content_type=content_type,
            )
        return self._error(url, current, redirects, user_agent, started, "重定向次数过多")

    def _error(self, requested, final, redirects, user_agent, started, message) -> FetchResult:
        return FetchResult(
            requested_url=requested,
            final_url=final,
            status=None,
            headers={},
            text="",
            elapsed_ms=int((time.perf_counter() - started) * 1000),
            redirects=redirects,
            error=message,
            user_agent=user_agent,
        )
