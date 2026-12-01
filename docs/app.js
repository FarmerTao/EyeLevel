const KEY = "eyelevel.lang";
const SAMPLES = [
  { id: "logitech", file: "logitech.json" },
  { id: "native-union", file: "native-union.json" },
];

const COPY = {
  en: {
    title: "EyeLevel · Product-page audit for shopping agents",
    skip: "Analyze a product URL",
    navReport: "Example reports",
    kicker: "Layer 1 · page audit",
    h1: "Product-page audit for shopping agents",
    lede: "EyeLevel checks whether a product page can be fetched and read by shopping and Q&A agents.",
    fact: "The score ranks what to fix first. It is not a recommendation probability.",
    urlLabel: "Product URL",
    urlPlaceholder: "https://shop.example/products/item",
    analyze: "Analyze",
    analyzing: "Analyzing…",
    checksHeading: "What one audit records",
    cardSharedTitle: "Shared checks",
    cardShared: "Access, raw HTML, structured data, price consistency, the sitemap, and content heuristics. A blocked training crawler is only a note.",
    cardVendorTitle: "Vendors",
    cardVendor: "OpenAI, Google, xAI, Perplexity, Microsoft, Anthropic, and Amazon. Only checked official docs are cited. No field list means unknown, not a failure.",
    cardLocalTitle: "Local audit",
    cardLocal: "Run eyelevel serve and open http://127.0.0.1:8742. The same page calls the API on that origin.",
    reportsTitle: "Example reports",
    statusLoading: "Reading the example…",
    statusReading: "Reading",
    statusSaved: "Saved example, not a fresh fetch.",
    statusError: "Could not read the example file.",
    offline: "Live audit is not connected yet. This page cannot fetch other sites from the browser. After you deploy the API, set window.EYELEVEL_API_BASE in docs/config.js to that origin. On your machine, run eyelevel serve and open http://127.0.0.1:8742.",
    progress: [
      "Contacting the audit service…",
      "Fetching the product page…",
      "Reading robots.txt, the sitemap, and structured data…",
      "Scoring this run…",
    ],
    waking: "If the service was idle, waking it can take about a minute. The audit runs after that.",
    errInvalid: "Enter an http or https product URL.",
    errTimeout: "The audit timed out. The store may be slow, or the service is still waking up. Try again.",
    errBlocked: "The store blocked this fetch. The report below records that result.",
    errRate: "Too many audits from this network. Wait a few minutes and try again.",
    errNetwork: "Could not reach the audit service. Check the API address, then try again.",
    liveTitle: "This run",
    liveDone: "Audit finished. The report is below.",
    score: "Priority score",
    platform: "Platform",
    unknown: "unknown",
    categories: "Categories",
    issues: "Issues to fix",
    noIssues: "This run recorded no issues.",
    notes: "Notes",
    weight: "Weight",
    vendors: "By vendor",
    noVendors: "This JSON has no vendor section.",
    limits: "Limitations",
    checks: "Checks",
    token: "token",
    role: "Role",
    result: "Result",
    logitech: "Logitech MX Master 3S",
    "native-union": "Native Union case",
    footer: "EyeLevel layer 1. The search box runs a live audit when the API is set.",
    switchLabel: "Example reports",
  },
  zh: {
    title: "EyeLevel · 给购物代理看的商品页审计",
    skip: "审计一个商品 URL",
    navReport: "示例报告",
    kicker: "第 1 层 · 页面审计",
    h1: "给购物代理看的商品页审计",
    lede: "EyeLevel 检查一个商品页能不能被购物和问答代理抓取、读懂。",
    fact: "分数只排列该先改什么，不代表被推荐的概率。",
    urlLabel: "商品 URL",
    urlPlaceholder: "https://shop.example/products/item",
    analyze: "分析",
    analyzing: "正在分析…",
    checksHeading: "一次审计会记下什么",
    cardSharedTitle: "共享检查",
    cardShared: "可访问性、原始 HTML、结构化数据、价格一致性、sitemap 和内容启发式。训练类爬虫被拒绝只记备注。",
    cardVendorTitle: "按厂商",
    cardVendor: "OpenAI、Google、xAI、Perplexity、Microsoft、Anthropic、Amazon。只引用已核对的官方文档。没有字段表就标未知，不当成失败。",
    cardLocalTitle: "本机审计",
    cardLocal: "运行 eyelevel serve，打开 http://127.0.0.1:8742。同一页面会请求这个地址上的 API。",
    reportsTitle: "示例报告",
    statusLoading: "正在读取示例…",
    statusReading: "正在读取",
    statusSaved: "这是保存的示例，不是刚刚重新抓取的。",
    statusError: "读不到示例文件。",
    offline: "实时审计还没接上。这个静态页面不能从浏览器去抓其他网站。API 部署好之后，把 docs/config.js 里的 window.EYELEVEL_API_BASE 设成那个地址。在你自己的机器上，运行 eyelevel serve，然后打开 http://127.0.0.1:8742。",
    progress: [
      "正在联系审计服务…",
      "正在抓取商品页…",
      "正在读 robots.txt、sitemap 和结构化数据…",
      "正在给这次抓取打分…",
    ],
    waking: "如果服务刚从空闲里醒来，大约要一分钟。醒来之后才会开始审计。",
    errInvalid: "请输入 http 或 https 的商品 URL。",
    errTimeout: "这次审计超时了。商店可能很慢，或者服务还在醒来。再试一次。",
    errBlocked: "商店拦住了这次抓取。下面的报告记下了这个结果。",
    errRate: "这个网络的审计次数太多了。等几分钟再试。",
    errNetwork: "连不上审计服务。检查 API 地址后再试。",
    liveTitle: "这一次",
    liveDone: "审计完成。报告在下面。",
    score: "优先级分数",
    platform: "平台",
    unknown: "未知",
    categories: "分项",
    issues: "先改这些",
    noIssues: "这次没有记下问题。",
    notes: "备注",
    weight: "权重",
    vendors: "按厂商",
    noVendors: "这份 JSON 还没有厂商小节。",
    limits: "局限",
    checks: "检查项",
    token: "token",
    role: "角色",
    result: "结果",
    logitech: "罗技 MX Master 3S",
    "native-union": "Native Union 手机壳",
    footer: "EyeLevel 第 1 层。接上 API 之后，搜索框会跑实时审计。",
    switchLabel: "示例报告",
  },
};

const statusEl = document.querySelector("#status");
const reportEl = document.querySelector("#report-body");
const liveEl = document.querySelector("#live");
const liveBody = document.querySelector("#live-body");
const switcher = document.querySelector("#switch");
const form = document.querySelector("#search");
const urlInput = document.querySelector("#url");
const analyzeButton = document.querySelector("#analyze");
const noteEl = document.querySelector("#search-note");
const progressEl = document.querySelector("#progress");
const progressText = document.querySelector("#progress-text");
const liveError = document.querySelector("#live-error");
let lang = "en";
let current = SAMPLES[0];
let requestId = 0;
let sampleRequest = 0;
let lastQuery = "";
let busy = false;
let progressTimer = 0;

function initialLang() {
  const query = new URLSearchParams(location.search).get("lang");
  if (query === "en" || query === "zh") {
    localStorage.setItem(KEY, query);
    return query;
  }
  const saved = localStorage.getItem(KEY);
  return saved === "zh" ? "zh" : "en";
}

function t(key) {
  return COPY[lang][key] || COPY.en[key] || "";
}

function apiBase() {
  const configured = String(window.EYELEVEL_API_BASE || "").trim().replace(/\/$/, "");
  if (configured) return configured;
  const host = location.hostname;
  if (host === "localhost" || host === "127.0.0.1") return "";
  return null;
}

function applyCopy() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = t("title");
  document.querySelector(".skip").textContent = t("skip");
  switcher.setAttribute("aria-label", t("switchLabel"));
  for (const node of document.querySelectorAll("[data-i18n]")) {
    node.textContent = t(node.dataset.i18n);
  }
  for (const node of document.querySelectorAll("[data-i18n-placeholder]")) {
    node.placeholder = t(node.dataset.i18nPlaceholder);
  }
  for (const button of document.querySelectorAll("[data-set-lang]")) {
    button.setAttribute("aria-pressed", button.dataset.setLang === lang ? "true" : "false");
  }
  for (const button of switcher.querySelectorAll("button")) {
    const sample = SAMPLES.find((item) => item.id === button.dataset.sample);
    if (sample) button.textContent = t(sample.id);
  }
  if (!busy) analyzeButton.textContent = t("analyze");
  noteEl.textContent = apiBase() === null ? t("offline") : "";
}

function setLang(next) {
  lang = next === "zh" ? "zh" : "en";
  localStorage.setItem(KEY, lang);
  const url = new URL(location.href);
  url.searchParams.set("lang", lang);
  history.replaceState(null, "", url.pathname + url.search + url.hash);
  applyCopy();
  load(current);
  if (lastQuery && apiBase() !== null) analyze(lastQuery);
}

function samplePath(sample) {
  return lang === "en" ? "reports/en/" + sample.file : "reports/" + sample.file;
}

function buildSwitch() {
  switcher.replaceChildren();
  for (const sample of SAMPLES) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.sample = sample.id;
    button.textContent = t(sample.id);
    button.addEventListener("click", () => load(sample));
    switcher.append(button);
  }
}

async function load(sample) {
  const ticket = ++sampleRequest;
  current = sample;
  for (const button of switcher.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", button.dataset.sample === sample.id ? "true" : "false");
  }
  statusEl.textContent = t("statusReading") + " " + t(sample.id) + " …";
  reportEl.replaceChildren();
  try {
    const response = await fetch(samplePath(sample));
    if (!response.ok) throw new Error("HTTP " + response.status);
    const data = await response.json();
    if (ticket !== sampleRequest) return;
    render(data, reportEl);
    statusEl.textContent = t("statusSaved");
  } catch (error) {
    if (ticket !== sampleRequest) return;
    statusEl.textContent = t("statusError") + " " + error.message;
  }
}

function publicUrl(raw) {
  const text = String(raw || "").trim();
  if (!text) return "";
  const withScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(text) ? text : "https://" + text;
  try {
    const url = new URL(withScheme);
    if (url.protocol !== "http:" && url.protocol !== "https:") return "";
    if (!url.hostname) return "";
    return url.toString();
  } catch (error) {
    return "";
  }
}

function detailMessage(payload) {
  if (!payload) return "";
  if (typeof payload.detail === "string") return payload.detail;
  if (payload.detail && typeof payload.detail.message === "string") return payload.detail.message;
  return "";
}

function showLiveError(message) {
  if (!message) {
    liveError.hidden = true;
    liveError.textContent = "";
    return;
  }
  liveError.hidden = false;
  liveError.textContent = message;
}

function startProgress() {
  const lines = t("progress");
  let step = 0;
  progressEl.hidden = false;
  progressText.textContent = lines[0];
  const started = Date.now();
  progressTimer = window.setInterval(() => {
    step = Math.min(lines.length - 1, step + 1);
    progressText.textContent = lines[step] + (Date.now() - started > 8000 ? " " + t("waking") : "");
  }, 4000);
}

function stopProgress() {
  window.clearInterval(progressTimer);
  progressEl.hidden = true;
}

function seedProblem(data) {
  const page = (data.pages && data.pages[0]) || {};
  const error = String(page.error || "");
  const lower = error.toLowerCase();
  if (page.challenge || page.status === 401 || page.status === 403 || page.status === 429) {
    return t("errBlocked") + (page.status ? " (HTTP " + page.status + ")" : "");
  }
  if (lower.includes("timed out") || error.includes("超时")) return t("errTimeout");
  if (error) return error;
  return "";
}

async function analyze(raw) {
  const base = apiBase();
  const target = publicUrl(raw);
  if (base === null) {
    noteEl.textContent = t("offline");
    showLiveError("");
    return;
  }
  if (!target) {
    showLiveError(t("errInvalid"));
    return;
  }
  const ticket = ++requestId;
  lastQuery = target;
  urlInput.value = target;
  busy = true;
  analyzeButton.disabled = true;
  analyzeButton.textContent = t("analyzing");
  showLiveError("");
  liveEl.hidden = false;
  liveBody.replaceChildren();
  startProgress();
  try {
    const response = await fetch(base + "/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: target, lang: lang, max_pages: 1, probe_ua: false }),
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch (error) {
      payload = null;
    }
    if (ticket !== requestId) return;
    if (response.status === 429) {
      showLiveError(detailMessage(payload) || t("errRate"));
      liveEl.hidden = true;
      return;
    }
    if (response.status === 400 || response.status === 422) {
      showLiveError(detailMessage(payload) || t("errInvalid"));
      liveEl.hidden = true;
      return;
    }
    if (!response.ok || !payload) {
      showLiveError(t("errNetwork") + " HTTP " + response.status);
      liveEl.hidden = true;
      return;
    }
    render(payload, liveBody);
    const problem = seedProblem(payload);
    showLiveError(problem);
    progressText.textContent = t("liveDone");
  } catch (error) {
    if (ticket !== requestId) return;
    const name = String(error && error.name || "");
    showLiveError(name === "TimeoutError" || name === "AbortError" ? t("errTimeout") : t("errNetwork"));
    liveEl.hidden = true;
  } finally {
    if (ticket === requestId) {
      stopProgress();
      busy = false;
      analyzeButton.disabled = false;
      analyzeButton.textContent = t("analyze");
    }
  }
}

function render(data, root) {
  const banner = el("section", "banner", data.disclaimer || "");
  const score = el("section", "score");
  const num = el("div", "score-num");
  num.append(el("span", "", t("score")), el("strong", "", String(data.scores?.overall ?? "—")));
  const meta = el("div", "card");
  const platformName = data.platform?.name;
  const platformLabel = !platformName || platformName === "unknown" ? t("unknown") : platformName;
  meta.append(
    el("p", "", data.input_url || ""),
    el("p", "muted", t("platform") + " " + platformLabel + " · " + (data.audited_at || "")),
  );
  score.append(num, meta);

  const cats = el("section", "cats");
  for (const category of data.scores?.categories || []) {
    const card = el("article", "card");
    card.append(el("h3", "", category.label || category.id), el("strong", "", category.score == null ? "—" : String(category.score)));
    card.append(el("p", "muted", t("weight") + " " + category.weight));
    const checks = category.checks || [];
    if (checks.length) {
      const list = el("ul", "checks");
      for (const check of checks) {
        const item = el("li", "");
        const earned = check.earned == null ? "—" : String(check.earned);
        const max = check.max_points == null ? "—" : String(check.max_points);
        item.append(el("strong", "", (check.label || check.id) + " · " + earned + "/" + max));
        if (check.evidence) item.append(el("p", "muted", check.evidence));
        list.append(item);
      }
      card.append(list);
    }
    cats.append(card);
  }

  const notes = document.createElement("details");
  notes.className = "card";
  if ((data.notes || []).length) {
    notes.append(el("summary", "", t("notes")));
    for (const note of data.notes) notes.append(el("p", "", note.text || ""));
  }

  const issues = el("section", "issues");
  issues.append(el("h2", "", t("issues")));
  const list = data.issues || [];
  if (!list.length) issues.append(el("p", "", t("noIssues")));
  for (const issue of list) {
    const card = el("article", "card");
    const head = el("div", "head");
    head.append(el("h3", "", issue.title || issue.id), el("span", "sev", issue.severity || ""));
    card.append(head, el("p", "", issue.why || ""), el("p", "muted", issue.fix || ""));
    issues.append(card);
  }

  const vendors = el("section", "vendor-list");
  vendors.append(el("h2", "", t("vendors")));
  if (!(data.vendors || []).length) vendors.append(el("p", "", t("noVendors")));
  for (const vendor of data.vendors || []) vendors.append(vendorCard(vendor));

  const limits = el("section", "card");
  const lines = data.limitations || [];
  if (lines.length) {
    limits.append(el("h2", "", t("limits")));
    for (const line of lines) limits.append(el("p", "", typeof line === "string" ? line : line.text || ""));
  }

  const parts = [banner, score, cats];
  if (notes.childNodes.length) parts.push(notes);
  parts.push(issues, vendors);
  if (limits.childNodes.length) parts.push(limits);
  root.replaceChildren();
  root.append(...parts);
}

function vendorCard(vendor) {
  const card = el("article", "card");
  const head = el("div", "head");
  head.append(el("h3", "", vendor.name || ""), tag(vendor.readiness, vendor.readiness_label));
  card.append(head, el("p", "", vendor.summary || ""));
  if ((vendor.crawlers || []).length) {
    const wrap = el("div", "table-wrap");
    const table = document.createElement("table");
    const headRow = document.createElement("tr");
    for (const label of [t("token"), t("role"), t("result")]) headRow.append(el("th", "", label));
    const thead = document.createElement("thead");
    thead.append(headRow);
    const body = document.createElement("tbody");
    for (const row of vendor.crawlers) {
      const tr = document.createElement("tr");
      tr.append(cell(row.token), cell(row.role), cell((row.status || "") + (row.evidence ? " · " + row.evidence : "")));
      body.append(tr);
    }
    table.append(thead, body);
    wrap.append(table);
    card.append(wrap);
  }
  for (const protocol of vendor.protocols || []) {
    const block = el("div", "");
    block.append(el("h3", "", (protocol.name || "") + " · " + (protocol.result_label || "")), el("p", "", protocol.note || ""));
    card.append(block);
  }
  return card;
}

function tag(kind, label) {
  return el("span", "tag " + (kind || "unknown"), label || kind || "");
}
function cell(text) {
  return el("td", "mono", text || "");
}
function el(tagName, className, text) {
  const node = document.createElement(tagName);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

for (const button of document.querySelectorAll("[data-set-lang]")) {
  button.addEventListener("click", () => setLang(button.dataset.setLang));
}
form.addEventListener("submit", (event) => {
  event.preventDefault();
  analyze(urlInput.value);
});
lang = initialLang();
buildSwitch();
applyCopy();
load(current);
urlInput.focus();
