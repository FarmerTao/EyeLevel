<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo.svg">
    <img src="docs/brand/logo-light.svg" alt="EyeLevel" width="320">
  </picture>
</h1>

<p align="center">
  <strong>Can AI shopping and answer agents fetch, read and recommend your product page?</strong><br>
  EyeLevel looks at a URL the way an agent does and tells you what to fix first.
</p>

<p align="center">
  <a href="https://farmertao.github.io/EyeLevel/">Web page</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#command-line">Command line</a> ·
  <a href="#http-api">HTTP API</a> ·
  <a href="#how-it-works">How it works</a>
</p>

## What it tells you

Every audit answers three questions, in the order an agent meets them:

| Question | What EyeLevel checks |
| --- | --- |
| **Can agents fetch it?** | HTTP status, bot-challenge pages, `noindex` and `nosnippet`, and robots.txt for 21 crawlers (OAI-SearchBot, ChatGPT-User, PerplexityBot, Googlebot, Storebot-Google, Claude-SearchBot, Bingbot, Amzn-SearchBot and more), read per RFC 9309 |
| **Can they read the product facts?** | The raw HTML only, with no JavaScript run: Product and Offer markup (JSON-LD, Microdata, RDFa), price, currency and availability, and whether the visible page agrees with its own markup |
| **Is it ready to be recommended?** | Brand, GTIN or MPN, shipping and return policies, description and specs, canonical URL, sitemap listing, and the page fields OpenAI, Google and Microsoft publish for shopping |

The answer is a verdict with a reason for each question and up to five fixes, most severe first:

| Verdict | Meaning |
| --- | --- |
| **Ready** | All three questions pass. |
| **Needs work** | Agents can get the page, but missing or conflicting facts make it harder to read or recommend. |
| **Blocked** | Agents most likely cannot get the page: a challenge page, a 403 or 404, `noindex`, or robots.txt shutting the shopping crawlers out. |
| **Inconclusive** | The store rate-limited the audit, returned a server error, or did not answer. That says nothing about the page, so run the audit again later. |

```text
EyeLevel · https://shop.example/products/case

NEEDS WORK  Agents can reach this page, but 5 issues make it harder to read or recommend.
            Start with: Structured price and page price do not match.

  Pass        Can agents fetch it?
              The page answered a normal request with readable HTML, and robots.txt lets the
              shopping and answer crawlers in.
  Needs work  Can they read the product facts?
              Structured price and page price do not match (+1 more)
  Needs work  Is it ready to be recommended?
              Missing gtin / mpn (+2 more)

Priority score 83/100  (ranks what to fix; not a chance of being recommended)
  Accessibility    ████████████████████ 100
  Raw HTML         ███████████████████░  93
  Structured data  ████████████████░░░░  78
  Consistency      ████████████░░░░░░░░  60
  Discovery        ████████████████████ 100
  Content quality  ██████████████░░░░░░  70  heuristic

Fix first
  1. [high] Structured price and page price do not match
     Make Offer.price, meta product:price:amount, the visible price, and the current price
     in /products/<handle>.json the same. Do not put a strikethrough price in price.
  2. [medium] Very little visible text
     …
```

The full report adds the evidence behind every check, per-vendor readiness, the robots.txt result for each crawler, a JSON-LD skeleton filled with what the page already has, and a log of every request. It is available as Markdown or JSON, in English or Chinese.

EyeLevel reports only what this run fetched and parsed. The score ranks what to fix; it is **not** the chance that ChatGPT, Gemini, Perplexity, Copilot or Grok will recommend the product. Heuristic checks are labeled in the report.

## Quick start

Python 3.11 or newer.

```bash
pip install "git+https://github.com/FarmerTao/EyeLevel.git"
eyelevel audit https://example.com/products/your-product
```

From a clone:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
eyelevel audit https://example.com/products/your-product
```

In a clone, `eyelevel serve` runs the API and the web page together at <http://127.0.0.1:8742>.

## Command line

| Command | What it does |
| --- | --- |
| `eyelevel audit URL [URL ...]` | Diagnose product pages and print the verdict and fixes |
| `eyelevel logs PATH` | Find AI crawlers in an access log and check their IP ranges |
| `eyelevel bots` | List the crawler catalog (`--json` for the raw file) |
| `eyelevel layers` | Show which EyeLevel layers exist and which are planned |
| `eyelevel serve` | Run the API and the `docs/` web page locally |

### `eyelevel audit`

```bash
eyelevel audit shop.example/products/case                    # https:// is added
eyelevel audit https://shop.example/products/case --lang zh   # report in Chinese
eyelevel audit https://shop.example/ --max-pages 5            # a home page: audit up to 5 product pages it links to
eyelevel audit URL --format markdown > report.md              # full report on stdout
eyelevel audit URL --json report.json --markdown report.md    # summary on stdout, full reports in files
eyelevel audit --urls-file urls.txt --out-dir reports/        # many URLs, one .json and .md each
eyelevel audit URL --probe-ua                                 # also request the page with each crawler user agent
```

| Option | Default | |
| --- | --- | --- |
| `--format summary\|markdown\|json` | `summary` | What to print on stdout. JSON is one report, or a list when there are several URLs |
| `--lang en\|zh` | `en` | Report language |
| `--json FILE`, `--markdown FILE` | | Also write the full report (one URL only) |
| `--out-dir DIR` | | Write `<host-path>.json` and `.md` for every URL |
| `--urls-file FILE` | | More URLs, one per line; `#` starts a comment |
| `--max-pages N` | 3 | Product pages to audit when the URL is a home or collection page (1–10) |
| `--probe-ua` | off | Re-request the page with each probeable crawler user agent. The requests do not come from the operators' IP ranges, so treat the result as a hint |
| `--timeout SECONDS` | 120 | Stop new requests for one URL after this long |
| `--fail-on blocked\|needs-work` | | Exit 1 on that verdict (`needs-work` also fails on `blocked`) |
| `--fail-under SCORE` | | Exit 1 when the priority score is below SCORE |
| `-q`, `--no-color` | | No progress line on stderr; no colour (`NO_COLOR` works too) |

Several URLs end with a one-line-per-URL table. Exit codes: `0` ok, `1` a `--fail-on` or `--fail-under` check failed, `2` bad input, `3` a check was asked for but the audit was inconclusive.

To keep product templates agent-readable, run it in CI:

```bash
eyelevel audit https://staging.example.com/products/sample --fail-on blocked --fail-under 70 -q
```

### `eyelevel logs`

```bash
eyelevel logs /var/log/nginx/access.log --markdown bots.md
```

Reads Combined log format and the JSON lines Cloudflare and nginx commonly write. It recognizes catalog crawlers by user agent, then checks whether the source IP is inside the ranges the operator publishes. It does not do reverse DNS. A crawler marked `verified: false` in the catalog is never labeled verified, even when its IP is inside a cited range. `--format json` prints JSON instead of Markdown.

## HTTP API

The API is a FastAPI app (`eyelevel.api:app`). Interactive reference: `/docs`.

| Endpoint | |
| --- | --- |
| `POST /api/audit` | Run an audit. Body: `url` (required), `lang` (`en`/`zh`), `max_pages` (1–10), `probe_ua`, `fresh` |
| `POST /api/logs` | Upload an access log (multipart `file`, up to 8 MB); `?lang=en\|zh` |
| `POST /api/logs/text` | Analyze pasted access-log text (`{"text": "...", "lang": "en"}`, up to 8 MB) |
| `POST /api/monitor/sites` | Create a monitored store (`domain`, optional `name`, `seed_sample`) and get `ingest_key`, `view_token` & integration snippets |
| `GET /api/monitor/sites/{site_id}/summary` | Dashboard metrics, timeline, crawler verification breakdown, top exposed pages & AI referral clicks |
| `POST /api/monitor/ingest` | Push server-side crawler / Signature-Agent / AI referral events (Cloudflare Worker, edge proxy) |
| `POST /api/monitor/beacon` | Storefront browser beacon for AI referral clicks (e.g. Shopify Custom Web Pixel) |
| `POST /api/monitor/sites/{site_id}/import-log` | Import Nginx / Caddy / Cloudflare Logpush logs into a monitored site |
| `POST /api/monitor/sites/{site_id}/sample` | Populate a 14-day demonstration dataset for a monitored site |
| `DELETE /api/monitor/sites/{site_id}/events` | Clear all recorded events for a monitored site |
| `GET /api/health` | Liveness and version |
| `GET /api/meta` | Version, roadmap layers and the crawler catalog |

```bash
curl -s http://127.0.0.1:8742/api/audit \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://shop.example/products/case", "lang": "en"}' | jq .diagnosis
```

The response is the full report. The parts most clients need:

| Field | |
| --- | --- |
| `diagnosis` | `verdict`, `label`, `headline`, `stages` (one per question: `status` is `pass`, `warn`, `fail` or `unknown`, plus a `summary`), `top_fixes`, `blocked_crawlers` |
| `scores` | `overall` and six `categories`, each with its checks, points and evidence |
| `issues` | Every finding with `severity`, `evidence`, `why` and `fix` |
| `vendors` | Readiness per vendor (OpenAI, Google, xAI, Perplexity, Microsoft, Anthropic, Amazon) from their published docs |
| `robots`, `discovery`, `pages`, `fetches` | What robots.txt says per crawler, sitemaps, each page fetched, and the request log |
| `markdown` | The same report as Markdown |
| `cache` | `hit` and `age_seconds` |

Identical requests within `EYELEVEL_CACHE_TTL` are answered from a cache; `"fresh": true` skips it. Inconclusive results are never cached. Errors: `400` for a URL that is not public http(s) (loopback, private, link-local and metadata addresses are refused, including names that resolve to them), `422` for a malformed body, `429` when one address runs too many audits, `503` with `Retry-After` when the server is already running its maximum number of audits.

| Environment variable | Default | |
| --- | --- | --- |
| `EYELEVEL_CORS_ORIGINS` | | Extra allowed origins, comma separated. `https://farmertao.github.io` and any `localhost` / `127.0.0.1` port are always allowed |
| `EYELEVEL_MAX_PAGES` | 3 | Cap on `max_pages` (hard maximum 10) |
| `EYELEVEL_AUDIT_TIMEOUT` | 90 | Seconds after which an audit starts no new requests |
| `EYELEVEL_RATE_LIMIT` / `EYELEVEL_RATE_WINDOW` | 6 / 600 | Audits per client address per window (seconds) |
| `EYELEVEL_LOG_RATE_LIMIT` / `EYELEVEL_INGEST_RATE_LIMIT` | 20 / 300 | Log analysis and telemetry ingest requests per client address per window |
| `EYELEVEL_DB_PATH` | `/tmp/eyelevel-monitor.db` | SQLite file for Crawler Monitor sites & events (point to a persistent disk in production) |
| `EYELEVEL_MAX_CONCURRENT` | 3 | Audits running at once |
| `EYELEVEL_CACHE_TTL` | 300 | Seconds a report is reused; `0` turns the cache off |
| `EYELEVEL_CLIENT_IP_HEADER` | `cf-connecting-ip,x-forwarded-for` | Headers tried, in order, for the address the rate limit counts. Render runs behind Cloudflare, which sets `CF-Connecting-IP` and does not let clients forge it. Leave it empty to use the socket address |
| `EYELEVEL_DOCS` | | Directory of the static page to serve at `/` (`eyelevel serve` sets it to `./docs`) |
| `EYELEVEL_WEB_DIST` | | Built `web/` app to serve when `EYELEVEL_DOCS` is not set |

## Web page

`docs/` is the page published on GitHub Pages at <https://farmertao.github.io/EyeLevel/>. It is English by default, Chinese with `?lang=zh`, and requests no third-party host: Geist and Geist Mono are self-hosted in `docs/fonts/` (SIL Open Font License), and Chinese text falls back to PingFang SC, Microsoft YaHei and Noto Sans SC.

A browser on Pages cannot fetch other stores, so the page calls the API set in `docs/config.js` (`window.EYELEVEL_API_BASE`, no trailing slash). Until that is set, a submitted URL plays the progress steps and then shows a saved example report, under a banner naming the example and the URL you typed, so the sample is never presented as a live audit. On localhost an empty value calls the API on the same origin, which is what `eyelevel serve` provides.

`.github/workflows/pages.yml` deploys `docs/` whenever `main` changes; the repository's Pages source must be GitHub Actions. `docs/index.html` loads `styles.css` and `app.js` with a `?v=` date. Change it whenever either file changes, or for a few minutes after a deploy a browser can pair the new page with an older cached file.

The logo is in `docs/brand/`: `logo.svg` for dark backgrounds, `logo-light.svg` for light ones, `mark.svg` for the eye alone. `docs/favicon.svg` is the eye on a dark tile. The wordmark is Geist SemiBold turned into outlines, so the files render without the font.

## Deploy the API on Render

The public API is this FastAPI app in `Dockerfile.api`, set up for a free [Render](https://render.com) web service by `render.yaml`. Render allows 100 minutes per HTTP request, enough for an audit (many polite fetches inside a 90-second budget); Vercel's Python functions on the hobby plan stop at about 10 seconds, and a Cloudflare Worker would mean rewriting the fetch and parse code. Fly.io, Railway, Cloud Run and Hugging Face Spaces can run the same container. The free Render instance sleeps after 15 idle minutes and takes about a minute to wake; the web page says so while it waits.

1. Sign up at <https://dashboard.render.com/> with GitHub. The free web service needs no credit card.
2. Choose **New +** → **Blueprint**, connect `FarmerTao/EyeLevel` (authorize Render if GitHub asks) and keep the branch `main`. Render reads `render.yaml`.
3. Click **Apply** and wait until the `eyelevel` service is **Live**.
4. Copy the service URL from the top of the service page, such as `https://eyelevel.onrender.com` (Render may add a suffix).
5. Put it in `docs/config.js`, with no trailing slash:

   ```js
   window.EYELEVEL_API_BASE = "https://eyelevel.onrender.com";
   ```

6. Commit, push to `main`, and open <https://farmertao.github.io/EyeLevel/>. The first audit after an idle spell waits for Render to wake.

Locally with Docker:

```bash
docker build -f Dockerfile.api -t eyelevel-api .
docker run --rm -p 8742:8742 -e PORT=8742 eyelevel-api
```

`Dockerfile` builds a larger image that also bundles the React app in `web/`.

## How it works

**Fetching.** All fetching happens on the machine running EyeLevel, with a desktop browser user agent and no JavaScript. Requests are spaced 0.35 seconds apart, and one audit makes at most about 40. For a home or collection page it also audits up to 10 linked product pages (3 by default). HTML over about 3.5 MB is cut off, and the report says so. On HTTP 429 it retries once, waiting as long as `Retry-After` asks (up to 8 seconds) if that still fits the time budget. A challenge or interstitial page is recorded as such and never parsed as product HTML. When the server does not name a charset, the `<meta charset>` in the page is used.

**robots.txt, per RFC 9309.** A 2xx file is parsed, and for each crawler the most specific user-agent group and the longest matching rule decide. A 4xx (other than 429) means there are no rules. A 429 or 5xx means crawlers must treat the whole site as disallowed, and EyeLevel reports it that way. No response at all could be this machine's network, so the rules are reported as unknown instead of as a block.

**Scores.** Six weighted categories: access 0.20, raw HTML 0.15, structured data 0.30, consistency 0.15, discovery 0.10 and content quality 0.10 (heuristic). Checks that do not apply stay out of their category, and categories with no score stay out of the total. Structured data is compared with the required and recommended properties in the [Google merchant listing documentation](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing); that comparison is not a Google review decision. Blocking training crawlers such as GPTBot or Google-Extended is noted but costs no points. `llms.txt` and `/.well-known/ucp` are recorded for information only. Whether Shopify Catalog is enabled cannot be told from the storefront.

**Vendors.** Each vendor section lists only the crawlers and fields from documentation that was checked. OpenAI is compared with the [product feed](https://developers.openai.com/commerce/specs/file-upload/products) spec, and its ACP checkout API is marked as not called. Google is compared with merchant listing, and `/.well-known/ucp` is recorded; UCP checkout and AP2 credentials are outside a page audit. Vendors that publish no field list are not written up as failing. When the product page could not be read, its fields are marked not checked instead of missing. Readiness is then unknown after a rate limit, server error or network failure, and a gap when the page refused or hid itself.

**Limits.** One run, from one network. Real crawlers come from their operators' IP ranges, and a CDN or WAF may treat them differently from this machine. No headless browser is run, so content that only JavaScript adds is invisible here, as it is to agents that do not run scripts.

## Crawler catalog

`src/eyelevel/data/bots.json` lists each crawler's robots.txt token, purpose (`search_index`, `user_triggered_fetch` or `training`), whether it counts toward the score, and its source. `verified: true` is used only for tokens checked against the operator's own documentation. On 2026-12-01 the OpenAI, Perplexity, Google, Bing Webmaster and Amazonbot docs and the Anthropic Help Center were checked. Apple, Common Crawl and Meta still come from third-party sources, so they are `verified: false`. xAI's Web Search documentation publishes no crawler token, and the catalog does not invent one. `Google-Extended` has no separate HTTP user agent and is not probed; as Google describes it, it also does not control AI Overviews or AI Mode in Search.

## Development

```bash
pip install -e ".[dev]"
pytest
```

The tests use saved HTML, robots files and log snippets, and never touch the network.

| Path | |
| --- | --- |
| `src/eyelevel/audit/engine.py` | Fetches the page, robots.txt, sitemaps and platform endpoints; builds the report |
| `src/eyelevel/audit/checks.py` | Scored checks and issues |
| `src/eyelevel/audit/diagnosis.py` | The verdict, the three questions and the first fixes |
| `src/eyelevel/audit/vendors.py` | Per-vendor readiness from cited docs |
| `src/eyelevel/audit/extract.py`, `structured.py`, `robots.py` | HTML facts, JSON-LD / Microdata / RDFa, robots.txt rules |
| `src/eyelevel/cli.py`, `terminal.py` | The command line and its summary |
| `src/eyelevel/api.py` | The HTTP API, rate limit, cache and static files |
| `src/eyelevel/logs/` | Access-log analysis, IP range verification, AI referral & Signature-Agent matching |
| `src/eyelevel/monitor/` | SQLite telemetry store and copy-ready Cloudflare Worker / Shopify Pixel snippets |
| `docs/` | The GitHub Pages site (Page Audit + Crawler Monitor) |
| `web/` | Legacy React app bundled by `Dockerfile` |

Report text is written in Chinese in the source and translated through `src/eyelevel/data/en_phrases.json`. A test fails if an English report still contains Chinese, so add a phrase whenever you add or change a sentence.

## Roadmap

**Page audit** (`eyelevel.audit`) is live today. **Crawler & exposure monitor** (`eyelevel.monitor`, tracking real AI crawler visits, official IP verification, WAF blocks and AI referral clicks) is currently **in active development** (early preview). The remaining layers have reserved places in `eyelevel layers`: feed and protocol comparison (OpenAI Product Feed, Google Merchant Center), identifier and attribute coverage, and controlled A/B choice simulation.

## Third-party notices

- **Geist Fonts** (`docs/fonts/Geist-Variable.woff2`, `docs/fonts/GeistMono-Variable.woff2`): licensed under the SIL Open Font License 1.1. See [`docs/fonts/OFL.txt`](docs/fonts/OFL.txt).
