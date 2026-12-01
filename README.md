# EyeLevel

EyeLevel 的第 1 层：检查一个商品页能不能被购物和问答代理抓取、阅读和理解。

它只报告这次实际抓到并解析出来的内容。分数用来排列该先改什么，**不代表**被 ChatGPT、Gemini、Perplexity、Copilot 或 Grok 推荐的概率。启发式检查会在报告里标明。

后续层还没做，只留了位置：Feed / 协议对照（OpenAI Product Feed、Google Merchant Center）、标识符与属性覆盖、受控 A/B 选择模拟、定期监测。当前包只有 `eyelevel.audit` 和 `eyelevel.logs`。

## 本地运行

需要 Python 3.11+ 和 Node 22+。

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

浏览器打开 <http://127.0.0.1:8742>。前端开发时也可以在 `web/` 里跑 `npm run dev`（同样是 8742，并把 `/api` 代理到 8741），同时另开一个端口跑 API：

```bash
uvicorn eyelevel.api:app --host 127.0.0.1 --port 8741
```

抓取发生在服务器上。请求之间默认间隔 0.35 秒，单次审计最多约 40 个请求，首页最多再看 10 个商品页。HTML 正文超过约 3.5 MB 会截断，并在报告里说明。遇到 HTTP 429 会按 `Retry-After` 再试一次，最多再等 8 秒。商店若对这个 IP 返回 429 或挑战页，报告记下这次的状态，不会把拦截页当成商品 HTML。

## 命令行

```bash
eyelevel audit https://example.com/products/case
eyelevel audit https://example.com/ --max-pages 3 --markdown report.md --json report.json
eyelevel audit https://example.com/products/case --probe-ua
eyelevel logs /var/log/nginx/access.log --markdown bots.md
eyelevel bots
```

`--probe-ua` 会用 `src/eyelevel/data/bots.json` 里每个可探测的 UA 再请求一次**入口 URL**。这些请求不是从运营商公布的 IP 发出的，CDN / WAF 可能对同一 UA 的官方地址和这次来源区别对待，所以探测只说明这一次拿到了什么。

`logs` 解析 Combined 访问日志，以及 Cloudflare / nginx 常见的 JSON 行。它按 UA 认出目录中的机器人，再对有公布地址段的条目做 CIDR 比对。没有做反向 DNS。目录里 `verified: false` 的机器人，即使 IP 落在所引清单里，也不会标成已核实。

## 机器人目录

文件：`src/eyelevel/data/bots.json`。

`verified: true` 只用于对照过运营商自己的文档的 token。2026-12-01 核对了 OpenAI、Perplexity、Google、Bing Webmaster、Amazonbot 文档和 Anthropic 帮助中心。Apple、Common Crawl、Meta 仍是第三方来源，`verified` 为 false。xAI 的 Web Search 文档没有公布爬虫 token，目录里不编造。`Google-Extended` 没有单独的 HTTP UA，不会被探测；按 Google 的说明，它也不控制 Search 里的 AI Overviews / AI Mode。

审计报告在共享分数之外有一节「厂商」。OpenAI 对照 [product feed](https://developers.openai.com/commerce/specs/file-upload/products)，ACP 结账 API 只标明未调用。Google 对照 [merchant listing](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing)，并记录 `/.well-known/ucp`；UCP 结账和 AP2 凭证不在这次调用里。没有官方字段表的厂商不会被写成不合格。

## GitHub Pages

`docs/` 是可放到 GitHub Pages 的静态页：项目说明，以及用浏览器打开已保存的 JSON 报告。实时审计要 CORS 和服务器抓取，所以 Pages 上不能代替 `eyelevel audit` 或本机 API。`.github/workflows/pages.yml` 在推到 `main` 时把 `docs/` 部署到 Pages。仓库的 Pages 设置需要选 GitHub Actions 作为来源。

## 测试

```bash
pytest
```

测试使用保存的 HTML、robots 和日志片段，不访问外网。

## 部署

服务本身无数据库。不要对不受信任的公网用户开放：它会按用户给出的 URL 去抓页面。已拒绝本机、内网和链路本地地址，但这不是完整的隔离。

Docker：

```bash
docker build -t eyelevel .
docker run --rm -p 8742:8742 eyelevel
```

不用 Docker 时，构建 `web/dist` 后用进程管理器跑：

```bash
uvicorn eyelevel.api:app --host 0.0.0.0 --port 8742
```

前面加一层反向代理，并限制谁可以调用 `/api/audit`。单次审计可能要几十秒，代理超时需要留够。

## 分数

六项加权：可访问性 0.20、原始 HTML 0.15、结构化数据 0.30、一致性 0.15、可发现性 0.10、内容质量 0.10。

结构化数据对照的是 [Google merchant listing 文档](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing) 里列出的 required / recommended 属性，不是 Google 的审核结论。训练类爬虫（如 GPTBot、Google-Extended）被拒绝时会记下来，但不因此扣分。`llms.txt` 和 `/.well-known/ucp` 只做信息。Shopify Catalog 是否开通，不能从店面看出来。
