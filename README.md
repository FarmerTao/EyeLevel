# EyeLevel

Layer 1 of EyeLevel: check whether a product page can be fetched, read, and understood by shopping and Q&A agents.

It reports only what this run actually fetched and parsed. Scores rank what to fix first. They do **not** estimate the chance of being recommended by ChatGPT, Gemini, Perplexity, Copilot, or Grok. Heuristic checks are labeled as such in the report.

Later layers are not built yet; only their places are reserved: feed / protocol comparison (OpenAI Product Feed, Google Merchant Center), identifier and attribute coverage, controlled A/B choice simulation, and ongoing monitoring. The current package contains only `eyelevel.audit` and `eyelevel.logs`.

## Run locally

Requires Python 3.11+ and Node 22+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest

cd web
npm install
npm run build
cd ..

uvicorn eyelevel.api:app --host 127.0.0.1 --port 8742
```

Open <http://127.0.0.1:8742> in a browser. For frontend development you can also run `npm run dev` inside `web/` (it uses the same port, 8742, and proxies `/api` to 8741) while the API listens on another port:

```bash
uvicorn eyelevel.api:app --host 127.0.0.1 --port 8741
```

Fetching happens on the server. Requests are spaced 0.35 seconds apart by default. A single audit makes at most about 40 requests, and the homepage looks at up to 10 additional product pages. HTML bodies larger than about 3.5 MB are truncated, and the report says so. On HTTP 429 it retries once according to `Retry-After`, waiting at most another 8 seconds. If the store returns 429 or a challenge page for this IP, the report records that status for this run and does not treat the interstitial as product HTML.

## Command line

```bash
eyelevel audit https://example.com/products/case
eyelevel audit https://example.com/ --max-pages 3 --markdown report.md --json report.json
eyelevel audit https://example.com/products/case --probe-ua
eyelevel audit https://example.com/products/case --lang zh
eyelevel logs /var/log/nginx/access.log --markdown bots.md
eyelevel bots
```

`--lang en` is the default for `audit` and `logs`. `--lang zh` writes the same report in Chinese.

`--probe-ua` requests the **entry URL** once more for each probeable user agent in `src/eyelevel/data/bots.json`. Those requests are not sent from the operator's published IP ranges. A CDN or WAF may treat the official addresses and this source differently even for the same user agent, so a probe only describes what this particular run received.

`logs` parses Combined access logs and the JSON lines commonly emitted by Cloudflare and nginx. It recognizes catalog bots by user agent, then checks CIDR membership for entries whose operators publish address ranges. It does not perform reverse DNS. A bot marked `verified: false` in the catalog is not labeled verified, even when its IP falls inside a cited range.

## Bot catalog

File: `src/eyelevel/data/bots.json`.

`verified: true` is used only for tokens checked against the operator's own documentation. On 2026-12-01 the OpenAI, Perplexity, Google, Bing Webmaster, and Amazonbot docs, plus the Anthropic Help Center, were checked. Apple, Common Crawl, and Meta are still third-party sources, so `verified` is false. xAI's Web Search documentation does not publish a crawler token, and the catalog does not invent one. `Google-Extended` has no separate HTTP user agent and is not probed. As Google describes it, it also does not control AI Overviews or AI Mode in Search.

Besides the shared score, an audit report has a Vendors section. OpenAI is compared with the [product feed](https://developers.openai.com/commerce/specs/file-upload/products) spec; the ACP checkout API is only marked as not called. Google is compared with [merchant listing](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing), and `/.well-known/ucp` is recorded. UCP checkout and AP2 credentials are outside this call. Vendors that have no official field list are not written up as failing.

## GitHub Pages

`docs/` is a static site you can publish with GitHub Pages: a short project description, plus saved JSON reports opened in the browser. The page defaults to English and can switch to Chinese (`?lang=en` or `?lang=zh`). The sample reports follow that choice. A live audit needs CORS and a server-side fetch, so the Pages site cannot stand in for `eyelevel audit` or the local API. `.github/workflows/pages.yml` deploys `docs/` to Pages when changes are pushed to `main`. The repository Pages setting has to use GitHub Actions as the source.

## Tests

```bash
pytest
```

Tests use saved HTML, robots files, and log snippets. They do not access the public network.

## Deployment

The service itself has no database. Do not expose it to untrusted users on the public internet: it fetches whatever URL the caller supplies. Loopback, private-network, and link-local addresses are refused, but that is not complete isolation.

Docker:

```bash
docker build -t eyelevel .
docker run --rm -p 8742:8742 eyelevel
```

Without Docker, build `web/dist` and run the app under a process manager:

```bash
uvicorn eyelevel.api:app --host 0.0.0.0 --port 8742
```

Put a reverse proxy in front of it and limit who can call `/api/audit`. A single audit can take tens of seconds, so the proxy timeout needs enough headroom.

## Scores

Six weighted parts: accessibility 0.20, raw HTML 0.15, structured data 0.30, consistency 0.15, discoverability 0.10, and content quality 0.10.

Structured data is checked against the required and recommended properties listed in the [Google merchant listing documentation](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing). That comparison is not a Google review decision. When training crawlers (such as GPTBot and Google-Extended) are disallowed, the report notes it, but the score is not reduced for that reason. `llms.txt` and `/.well-known/ucp` are informational only. Whether Shopify Catalog is enabled cannot be told from the storefront.
