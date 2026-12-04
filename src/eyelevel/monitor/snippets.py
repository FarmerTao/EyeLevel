"""Copy-ready integration snippets for EyeLevel Crawler & Exposure Monitor."""

from __future__ import annotations


def build_snippets(site_id: str, ingest_key: str, domain: str, api_base: str) -> dict:
    base = (api_base or "").rstrip("/")
    ingest_url = f"{base}/api/monitor/ingest"
    beacon_url = f"{base}/api/monitor/beacon"
    import_url = f"{base}/api/monitor/sites/{site_id}/import-log"

    cloudflare_worker = f"""// EyeLevel Cloudflare Worker — tracks AI crawlers, RFC 9421 Signature-Agent & AI referrals
// Works for Cloudflare-proxied storefronts AND Shopify stores via Cloudflare O2O.
// Zero latency added to shoppers: telemetry runs inside ctx.waitUntil().
const EYELEVEL_INGEST = "{ingest_url}";
const EYELEVEL_KEY = "{ingest_key}";
const BOT_RE = /OAI-SearchBot|ChatGPT-User|GPTBot|OAI-AdsBot|PerplexityBot|Perplexity-User|Storebot-Google|Googlebot|GoogleOther|Google-CloudVertexBot|ClaudeBot|Claude-SearchBot|Claude-User|Bingbot|Amazonbot|Amzn-SearchBot|Amzn-User|Meta-ExternalAgent|Meta-ExternalFetcher|Applebot/i;
const AI_REF_RE = /(chatgpt\\.com|openai\\.com|perplexity\\.ai|gemini\\.google\\.com|claude\\.ai|copilot\\.microsoft\\.com|grok\\.com|x\\.ai|meta\\.ai)/i;

export default {{
  async fetch(request, env, ctx) {{
    const started = Date.now();
    const response = await fetch(request);
    const ua = request.headers.get("user-agent") || "";
    const referer = request.headers.get("referer") || "";
    const sigAgent = request.headers.get("signature-agent") || "";
    const url = request.url;

    if (BOT_RE.test(ua) || sigAgent || AI_REF_RE.test(referer) || /[?&]utm_source=(chatgpt|perplexity|gemini|claude|copilot|grok)/i.test(url)) {{
      const payload = {{
        ts: new Date().toISOString(),
        ip: request.headers.get("cf-connecting-ip") || "",
        url,
        status: response.status,
        elapsed_ms: Date.now() - started,
        ua,
        referer,
        signature_agent: sigAgent,
      }};
      ctx.waitUntil(
        fetch(EYELEVEL_INGEST, {{
          method: "POST",
          headers: {{
            "Content-Type": "application/json",
            "X-EyeLevel-Key": EYELEVEL_KEY,
          }},
          body: JSON.stringify(payload),
        }}).catch(() => {{}})
      );
    }}
    return response;
  }},
}};"""

    shopify_pixel = f"""// EyeLevel Shopify Custom Web Pixel (Settings -> Customer events -> Add custom pixel)
// Captures real shopper exposure & clicks referred from ChatGPT, Perplexity, Gemini, Claude, Copilot & Grok.
// Note: Browser Web Pixels do NOT see headless server-side crawlers (OAI-SearchBot, Storebot-Google, etc.).
// For full server-side crawler tracking on Shopify, pair this with Cloudflare O2O Worker or Log Import.
const EYELEVEL_BEACON = "{beacon_url}";
const EYELEVEL_KEY = "{ingest_key}";
const AI_REF_RE = /(chatgpt\\.com|openai\\.com|perplexity\\.ai|gemini\\.google\\.com|claude\\.ai|copilot\\.microsoft\\.com|grok\\.com|x\\.ai|meta\\.ai)/i;

analytics.subscribe("page_viewed", (event) => {{
  const doc = event.context && event.context.document;
  if (!doc) return;
  const url = (doc.location && doc.location.href) || "";
  const referer = doc.referrer || "";
  if (!AI_REF_RE.test(referer) && !/[?&]utm_source=(chatgpt|perplexity|gemini|claude|copilot|grok)/i.test(url)) {{
    return;
  }}
  const payload = JSON.stringify({{
    key: EYELEVEL_KEY,
    ts: new Date().toISOString(),
    url,
    referer,
    ua: (event.context && event.context.navigator && event.context.navigator.userAgent) || "",
  }});
  if (typeof navigator !== "undefined" && navigator.sendBeacon) {{
    navigator.sendBeacon(EYELEVEL_BEACON, payload);
  }} else {{
    fetch(EYELEVEL_BEACON, {{ method: "POST", mode: "cors", keepalive: true, body: payload }}).catch(() => {{}});
  }}
}});"""

    log_import_curl = f"""# Push Nginx / Caddy / Cloudflare Logpush access logs into EyeLevel Monitor ({domain})
curl -X POST "{import_url}" \\
  -H "X-EyeLevel-Key: {ingest_key}" \\
  -F "file=@/var/log/nginx/access.log\""""

    test_event_curl = f"""# Send one test crawler visit event right now to verify connectivity
curl -X POST "{ingest_url}" \\
  -H "Content-Type: application/json" \\
  -H "X-EyeLevel-Key: {ingest_key}" \\
  -d '{{"url":"https://{domain}/products/sample-item","status":200,"ip":"104.210.140.130","ua":"Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot"}}'"""

    return {
        "cloudflare_worker": cloudflare_worker,
        "shopify_pixel": shopify_pixel,
        "log_import_curl": log_import_curl,
        "test_event_curl": test_event_curl,
    }
