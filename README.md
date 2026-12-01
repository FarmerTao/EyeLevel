<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo.svg">
    <img src="docs/brand/logo-light.svg" alt="EyeLevel" width="320">
  </picture>
</h1>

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

The Pages UI and the API can also run together:

```bash
eyelevel serve
```

Open <http://127.0.0.1:8742>. Paste a product URL and press Enter. `docs/config.js` leaves `window.EYELEVEL_API_BASE` empty, and on localhost the page calls the API on the same origin. For frontend development you can also run `npm run dev` inside `web/` (it uses the same port, 8742, and proxies `/api` to 8741) while the API listens on another port:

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

`docs/` is the static page published by GitHub Pages. The entry point is a product-URL box. English is the default, and Chinese is the other language (`?lang=en` or `?lang=zh`). Two example chips open saved reports. Geist and Geist Mono are self-hosted in `docs/fonts/` (SIL Open Font License); Chinese text falls back to PingFang SC, Microsoft YaHei, and Noto Sans SC. The page does not request any third-party host.

The logo lives in `docs/brand/`: `logo.svg` for dark backgrounds, `logo-light.svg` for light ones, and `mark.svg` for the eye alone. `docs/favicon.svg` is the same eye on a dark tile. The wordmark is Geist SemiBold turned into outlines, so the files render without the font. `docs/index.html` loads `styles.css` and `app.js` with a `?v=` date; change it whenever either file changes, or for a few minutes after a deploy a browser can pair the new page with a cached older file.

A browser on Pages cannot fetch arbitrary stores, so Analyze calls the API origin in `docs/config.js` (`window.EYELEVEL_API_BASE`, no trailing slash). Until that value is set, submitting a URL still plays the progress states and then draws the full chart dashboard from a saved example. A banner at the top of the results names that example and the URL you typed, so the sample is not presented as a live audit of that URL. The example chips still open those reports directly. On localhost, an empty value still calls the API on the same origin. `.github/workflows/pages.yml` deploys `docs/` when `main` changes. The repository Pages setting has to use GitHub Actions as the source.

## Tests

```bash
pytest
```

Tests use saved HTML, robots files, and log snippets. They do not access the public network.

## Deployment

The public API is the existing FastAPI app. It keeps the Python audit. It is not a Cloudflare Worker port.

Host choice: [Render](https://render.com) free web service, from `render.yaml` and `Dockerfile.api`.

- Render's HTTP limit is 100 minutes, so one audit (many polite fetches, default budget 90 seconds) can finish. Vercel Python functions on the hobby plan stop around 10 seconds. A Worker would mean rewriting the fetch and parse stack.
- Fly.io, Railway, Cloud Run, and Hugging Face Spaces also run this container, and each one asks for that vendor's account. Render's free web service does not ask for a credit card. The free instance sleeps after 15 idle minutes and wakes in about a minute. The search box says so while it waits.
- This environment cannot create the Render account. The service URL stays empty in `docs/config.js` until you do the steps below.

The API allows `https://farmertao.github.io` and `http://localhost` / `http://127.0.0.1` (any port). Each request must be `http` or `https`. Loopback, private, link-local, and metadata targets are refused, including `169.254.169.254`, `metadata.google.internal`, and names that resolve to those ranges. The Pages form sends `max_pages: 1`. The server caps `max_pages` at `EYELEVEL_MAX_PAGES` (default 3, hard max 10) and stops new fetches after `EYELEVEL_AUDIT_TIMEOUT` seconds (default 90). Each IP gets `EYELEVEL_RATE_LIMIT` audits per `EYELEVEL_RATE_WINDOW` seconds (default 6 per 10 minutes).

### What you do on Render

1. Open <https://dashboard.render.com/> and sign up with GitHub. The free web service does not require a credit card.
2. Choose **New +**, then **Blueprint**.
3. Connect the repository `FarmerTao/EyeLevel`. Authorize Render if GitHub asks. Leave the branch as `main`. Render reads `render.yaml`.
4. Click **Apply**. Wait until the `eyelevel` web service is **Live**. The first Docker build installs the Python package.
5. Copy the service URL at the top of the service page. It looks like `https://eyelevel.onrender.com` (Render may add a suffix). No trailing slash.
6. In this repo, edit `docs/config.js` so it contains exactly:

   ```js
   window.EYELEVEL_API_BASE = "https://eyelevel.onrender.com";
   ```

   Use the URL you copied.
7. Commit that file and push to `main`. The Pages workflow deploys `docs/`.
8. Open <https://farmertao.github.io/EyeLevel/>, paste a product URL, and press Enter. The first request after the service has been idle can take about a minute while Render wakes it. The report then renders under the box.

Local container, with the React build:

```bash
docker build -t eyelevel .
docker run --rm -p 8742:8742 eyelevel
```

API-only image, the one Render builds:

```bash
docker build -f Dockerfile.api -t eyelevel-api .
docker run --rm -p 8742:8742 -e PORT=8742 eyelevel-api
```

Without Docker:

```bash
uvicorn eyelevel.api:app --host 0.0.0.0 --port 8742
```

## Scores

Six weighted parts: accessibility 0.20, raw HTML 0.15, structured data 0.30, consistency 0.15, discoverability 0.10, and content quality 0.10.

Structured data is checked against the required and recommended properties listed in the [Google merchant listing documentation](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing). That comparison is not a Google review decision. When training crawlers (such as GPTBot and Google-Extended) are disallowed, the report notes it, but the score is not reduced for that reason. `llms.txt` and `/.well-known/ucp` are informational only. Whether Shopify Catalog is enabled cannot be told from the storefront.
