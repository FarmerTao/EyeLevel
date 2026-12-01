const KEY = "eyelevel.lang";
const SAMPLES = [
  { id: "logitech", file: "logitech.json" },
  { id: "native-union", file: "native-union.json" },
];
const VENDOR_ORDER = [
  ["openai", "OpenAI"],
  ["google", "Google"],
  ["xai", "xAI / Grok"],
  ["perplexity", "Perplexity"],
  ["microsoft", "Microsoft / Bing"],
  ["anthropic", "Anthropic"],
  ["amazon", "Amazon"],
];
const CATEGORY_ORDER = ["access", "rendering", "structured_data", "consistency", "discovery", "content"];
const FIELD_MAP = [
  ["structured.name", "fieldName"],
  ["structured.price", "fieldPrice"],
  ["structured.currency", "fieldCurrency"],
  ["structured.availability", "fieldAvailability"],
  ["structured.identifier", "fieldGtin"],
  ["structured.brand", "fieldBrand"],
  ["structured.image", "fieldImage"],
  ["structured.rating", "fieldRating"],
];

const COPY = {
  en: {
    title: "EyeLevel",
    skip: "Analyze a product URL",
    tagline: "Paste a product URL. The score ranks what to fix first.",
    urlLabel: "Product URL",
    urlPlaceholder: "https://shop.example/products/item",
    analyze: "Analyze",
    analyzing: "Analyzing…",
    logitech: "Logitech MX Master 3S",
    "native-union": "Native Union case",
    examples: "Examples",
    offline: "Live audit is not connected. Analyze opens a labeled example, not a result for the URL you typed.",
    demoBanner: "Demo mode: showing example report for {sample}; live analysis of {url} needs the audit service.",
    errScript: "The page script hit an error. The search box is still usable.",
    progress: ["Contacting the audit service…", "Fetching the product page…", "Reading robots and structured data…", "Scoring this run…"],
    waking: "If the service was idle, waking it can take about a minute.",
    errInvalid: "Enter an http or https product URL.",
    errTimeout: "The audit timed out. Try again.",
    errBlocked: "The store blocked this fetch.",
    errRate: "Too many audits from this network. Wait a few minutes.",
    errNetwork: "Could not reach the audit service.",
    errExample: "Could not read that example.",
    scoreCaption: "Optimization priority, not a recommendation probability.",
    vendors: "Vendors",
    categories: "Checks",
    coverage: "Structured data",
    issues: "Top issues",
    noIssues: "No issues recorded.",
    matrix: "Crawler access",
    allowed: "Allowed",
    blocked: "Blocked",
    unknown: "Unknown",
    unchecked: "Unchecked",
    ready: "Ready",
    partial: "Partial",
    pass: "Pass",
    warn: "Warn",
    fail: "Fail",
    platform: "Platform",
    high: "High",
    medium: "Medium",
    low: "Low",
    fieldName: "name",
    fieldPrice: "price",
    fieldCurrency: "currency",
    fieldAvailability: "availability",
    fieldGtin: "gtin",
    fieldBrand: "brand",
    fieldImage: "image",
    fieldRating: "rating",
    cat: { access: "Accessibility", rendering: "Raw HTML", structured_data: "Structured data", consistency: "Consistency", discovery: "Discovery", content: "Content" },
  },
  zh: {
    title: "EyeLevel",
    skip: "审计一个商品 URL",
    tagline: "粘贴商品 URL。分数只排列该先改什么。",
    urlLabel: "商品 URL",
    urlPlaceholder: "https://shop.example/products/item",
    analyze: "分析",
    analyzing: "正在分析…",
    logitech: "罗技 MX Master 3S",
    "native-union": "Native Union 手机壳",
    examples: "示例",
    offline: "实时审计还没接上。点分析会打开一份标明来源的示例，不是你输入的网址的结果。",
    demoBanner: "演示模式：正在展示「{sample}」的示例报告；对 {url} 的实时分析需要审计服务。",
    errScript: "页面脚本出错了。搜索框仍然可以用。",
    progress: ["正在联系审计服务…", "正在抓取商品页…", "正在读 robots 和结构化数据…", "正在打分…"],
    waking: "如果服务刚从空闲里醒来，大约要一分钟。",
    errInvalid: "请输入 http 或 https 的商品 URL。",
    errTimeout: "这次审计超时了。再试一次。",
    errBlocked: "商店拦住了这次抓取。",
    errRate: "这个网络的审计次数太多了。等几分钟再试。",
    errNetwork: "连不上审计服务。",
    errExample: "读不到这个示例。",
    scoreCaption: "优化优先级，不是被推荐的概率。",
    vendors: "厂商",
    categories: "检查",
    coverage: "结构化数据",
    issues: "优先问题",
    noIssues: "没有记下问题。",
    matrix: "爬虫访问",
    allowed: "允许",
    blocked: "拒绝",
    unknown: "未知",
    unchecked: "未检查",
    ready: "就绪",
    partial: "部分",
    pass: "通过",
    warn: "警告",
    fail: "失败",
    platform: "平台",
    high: "高",
    medium: "中",
    low: "低",
    fieldName: "名称",
    fieldPrice: "价格",
    fieldCurrency: "币种",
    fieldAvailability: "库存",
    fieldGtin: "gtin",
    fieldBrand: "品牌",
    fieldImage: "图片",
    fieldRating: "评分",
    cat: { access: "可访问性", rendering: "原始 HTML", structured_data: "结构化数据", consistency: "一致性", discovery: "可发现性", content: "内容" },
  },
};

const form = document.querySelector("#search");
const urlInput = document.querySelector("#url");
const analyzeButton = document.querySelector("#analyze");
const noteEl = document.querySelector("#search-note");
const progressEl = document.querySelector("#progress");
const progressText = document.querySelector("#progress-text");
const liveError = document.querySelector("#live-error");
const liveEl = document.querySelector("#live");
const liveBody = document.querySelector("#live-body");
const demoBanner = document.querySelector("#demo-banner");
const chips = document.querySelector("#chips");
let lang = "en";
let requestId = 0;
let busy = false;
let progressTimer = 0;
let view = null;
let openTile = "";

function initialLang() {
  try {
    const query = new URLSearchParams(location.search).get("lang");
    if (query === "en" || query === "zh") {
      localStorage.setItem(KEY, query);
      return query;
    }
    return localStorage.getItem(KEY) === "zh" ? "zh" : "en";
  } catch (error) {
    return "en";
  }
}

function t(key) {
  return COPY[lang][key] || COPY.en[key] || "";
}

function configuredBase() {
  return String(window.EYELEVEL_API_BASE || "").trim().replace(/\/$/, "");
}

function apiBase() {
  const configured = configuredBase();
  if (configured) return configured;
  const host = location.hostname;
  if (host === "localhost" || host === "127.0.0.1") return "";
  return null;
}

function demoMode() {
  return !configuredBase() && apiBase() === null;
}

function applyCopy() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = t("title");
  document.querySelector(".skip").textContent = t("skip");
  for (const node of document.querySelectorAll("[data-i18n]")) node.textContent = t(node.dataset.i18n);
  for (const node of document.querySelectorAll("[data-i18n-placeholder]")) node.placeholder = t(node.dataset.i18nPlaceholder);
  for (const button of document.querySelectorAll("[data-set-lang]")) {
    button.setAttribute("aria-pressed", button.dataset.setLang === lang ? "true" : "false");
  }
  chips.setAttribute("aria-label", t("examples"));
  for (const button of chips.querySelectorAll("button")) button.textContent = t(button.dataset.sample);
  if (!busy && analyzeButton) analyzeButton.textContent = t("analyze");
  if (noteEl) noteEl.textContent = demoMode() ? t("offline") : "";
  if (view && view.kind === "demo") showDemoBanner(view.url, view.id);
}

function setLang(next) {
  lang = next === "zh" ? "zh" : "en";
  localStorage.setItem(KEY, lang);
  const url = new URL(location.href);
  url.searchParams.set("lang", lang);
  history.replaceState(null, "", url.pathname + url.search + url.hash);
  applyCopy();
  if (view && view.kind === "sample") loadSample(view.id);
  else if (view && view.kind === "demo") runDemo(view.url, { animate: false });
  else if (view && view.kind === "live") analyze(view.url);
}

function samplePath(id) {
  const sample = SAMPLES.find((item) => item.id === id);
  return (lang === "en" ? "reports/en/" : "reports/") + sample.file;
}

function buildChips() {
  chips.replaceChildren();
  chips.setAttribute("aria-label", t("examples"));
  for (const sample of SAMPLES) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.sample = sample.id;
    button.textContent = t(sample.id);
    button.addEventListener("click", () => loadSample(sample.id));
    chips.append(button);
  }
}

function hideDemoBanner() {
  if (!demoBanner) return;
  demoBanner.hidden = true;
  demoBanner.textContent = "";
}

function showDemoBanner(url, id) {
  if (!demoBanner) return;
  demoBanner.hidden = false;
  demoBanner.textContent = t("demoBanner").replace("{sample}", t(id)).replace("{url}", url);
}

function demoSample(url) {
  let n = 0;
  for (let i = 0; i < url.length; i += 1) n = (n + url.charCodeAt(i)) % SAMPLES.length;
  return SAMPLES[n];
}

async function loadSample(id) {
  const ticket = ++requestId;
  view = { kind: "sample", id };
  hideDemoBanner();
  showLiveError("");
  progressEl.hidden = false;
  progressText.textContent = t("analyzing");
  try {
    const response = await fetch(samplePath(id));
    if (!response.ok) throw new Error("HTTP " + response.status);
    const data = await response.json();
    if (ticket !== requestId) return;
    render(data);
  } catch (error) {
    if (ticket !== requestId) return;
    showLiveError(t("errExample"));
    liveEl.hidden = true;
  } finally {
    if (ticket === requestId) progressEl.hidden = true;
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
  liveError.hidden = !message;
  liveError.textContent = message || "";
}

let progressToken = 0;

function startProgress() {
  const lines = t("progress");
  let step = 0;
  progressEl.hidden = false;
  progressText.textContent = lines[0];
  const started = Date.now();
  const token = progressToken;
  progressTimer = window.setInterval(() => {
    if (token !== progressToken) return;
    step = Math.min(lines.length - 1, step + 1);
    progressText.textContent = lines[step] + (Date.now() - started > 8000 ? " " + t("waking") : "");
  }, 4000);
}

function stopProgress() {
  progressToken += 1;
  window.clearInterval(progressTimer);
  window.clearTimeout(progressTimer);
  progressEl.hidden = true;
}

function delay(ms) {
  const token = progressToken;
  return new Promise((resolve) => {
    progressTimer = window.setTimeout(() => resolve(token === progressToken), ms);
  });
}

async function playProgress(ticket) {
  const lines = t("progress");
  progressEl.hidden = false;
  for (let i = 0; i < lines.length; i += 1) {
    if (ticket !== requestId) return false;
    progressText.textContent = lines[i];
    const alive = await delay(700);
    if (!alive || ticket !== requestId) return false;
  }
  return ticket === requestId;
}

function seedProblem(data) {
  const page = (data.pages && data.pages[0]) || {};
  const error = String(page.error || "");
  const lower = error.toLowerCase();
  if (page.challenge || page.status === 401 || page.status === 403 || page.status === 429) return t("errBlocked");
  if (lower.includes("timed out") || error.includes("超时")) return t("errTimeout");
  return "";
}

async function runDemo(raw, options) {
  const animate = !options || options.animate !== false;
  const target = publicUrl(raw);
  if (!target) {
    showLiveError(t("errInvalid"));
    return;
  }
  const sample = (view && view.kind === "demo" && view.url === target && view.id) ? SAMPLES.find((item) => item.id === view.id) || demoSample(target) : demoSample(target);
  const ticket = ++requestId;
  view = { kind: "demo", url: target, id: sample.id };
  urlInput.value = target;
  busy = true;
  analyzeButton.disabled = true;
  analyzeButton.textContent = t("analyzing");
  showLiveError("");
  hideDemoBanner();
  try {
    const responsePromise = fetch(samplePath(sample.id));
    if (animate) {
      const played = await playProgress(ticket);
      if (!played || ticket !== requestId) return;
    }
    const response = await responsePromise;
    if (!response.ok) throw new Error("HTTP " + response.status);
    const data = await response.json();
    if (ticket !== requestId) return;
    showDemoBanner(target, sample.id);
    render(data);
  } catch (error) {
    if (ticket !== requestId) return;
    hideDemoBanner();
    showLiveError(t("errExample"));
  } finally {
    if (ticket === requestId) {
      stopProgress();
      busy = false;
      analyzeButton.disabled = false;
      analyzeButton.textContent = t("analyze");
    }
  }
}

async function analyze(raw) {
  if (demoMode()) return runDemo(raw);
  const base = apiBase();
  const target = publicUrl(raw);
  if (!target) {
    showLiveError(t("errInvalid"));
    return;
  }
  const ticket = ++requestId;
  view = { kind: "live", url: target };
  urlInput.value = target;
  busy = true;
  analyzeButton.disabled = true;
  analyzeButton.textContent = t("analyzing");
  showLiveError("");
  hideDemoBanner();
  startProgress();
  try {
    const response = await fetch(base + "/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: target, lang: lang, max_pages: 1, probe_ua: false }),
    });
    let payload = null;
    try { payload = await response.json(); } catch (error) { payload = null; }
    if (ticket !== requestId) return;
    if (response.status === 429) {
      showLiveError(detailMessage(payload) || t("errRate"));
      return;
    }
    if (response.status === 400 || response.status === 422) {
      showLiveError(detailMessage(payload) || t("errInvalid"));
      return;
    }
    if (!response.ok || !payload) {
      showLiveError(t("errNetwork"));
      return;
    }
    render(payload);
    const problem = seedProblem(payload);
    if (problem) showLiveError(problem);
  } catch (error) {
    if (ticket !== requestId) return;
    const name = String((error && error.name) || "");
    showLiveError(name === "TimeoutError" || name === "AbortError" ? t("errTimeout") : t("errNetwork"));
  } finally {
    if (ticket === requestId) {
      stopProgress();
      busy = false;
      analyzeButton.disabled = false;
      analyzeButton.textContent = t("analyze");
    }
  }
}

function render(data) {
  openTile = "";
  const gauge = panel(t("scoreCaption"), false);
  gauge.classList.add("gauge-panel");
  gauge.append(ring(data.scores && data.scores.overall), captionBlock(data));
  const nodes = [gauge, vendorChart(data), categoryGrid(data), coverageChart(data), issueList(data), matrixChart(data)];
  liveBody.replaceChildren(...nodes);
  liveEl.hidden = false;
  liveEl.scrollIntoView({ block: "start" });
}

function captionBlock(data) {
  const block = el("div", "");
  const caption = el("p", "gauge-caption", t("scoreCaption"));
  block.append(caption);
  if (data.input_url) block.append(el("p", "url-line", data.input_url));
  return block;
}

function ring(score) {
  const value = Number.isFinite(Number(score)) ? Math.max(0, Math.min(100, Number(score))) : 0;
  const radius = 52;
  const circ = 2 * Math.PI * radius;
  const svg = svgEl("svg", { class: "gauge", viewBox: "0 0 140 140", role: "img", "aria-label": String(Math.round(value)) });
  svg.append(svgEl("circle", { cx: "70", cy: "70", r: String(radius), fill: "none", stroke: "#2c4630", "stroke-width": "12" }));
  svg.append(svgEl("circle", {
    cx: "70", cy: "70", r: String(radius), fill: "none", stroke: "#c6f19d", "stroke-width": "12",
    "stroke-dasharray": String(circ), "stroke-dashoffset": String(circ * (1 - value / 100)),
    transform: "rotate(-90 70 70)",
  }));
  const text = svgEl("text", { x: "70", y: "78", "text-anchor": "middle", fill: "#ffffff", "font-size": "36", "font-family": "Geist, Noto Sans SC, sans-serif" });
  text.textContent = String(Math.round(value));
  svg.append(text);
  return svg;
}

function vendorChart(data) {
  const card = panel(t("vendors"));
  const rows = el("div", "bars");
  const byId = new Map((data.vendors || []).map((vendor) => [vendor.id, vendor]));
  for (const [id, name] of VENDOR_ORDER) {
    const vendor = byId.get(id);
    const readiness = vendor ? vendor.readiness : "unknown";
    const hatched = readiness === "unknown" || readiness === "not_checked" || !vendor;
    const width = readiness === "ready" ? 100 : readiness === "partial" ? 62 : readiness === "gaps" ? 38 : 100;
    const row = el("div", "bar-row");
    row.append(el("span", "bar-name", name));
    row.append(barTrack(id, width, hatched));
    row.append(el("span", "bar-label", readinessWord(readiness)));
    rows.append(row);
  }
  card.append(rows);
  return card;
}

function barTrack(id, width, hatched) {
  const track = el("div", "track");
  const fill = el("span", hatched ? "fill hatch" : "fill");
  fill.style.width = width + "%";
  fill.dataset.vendor = id;
  track.append(fill);
  return track;
}

function categoryGrid(data) {
  const card = panel(t("categories"));
  const grid = el("div", "tiles");
  const categories = data.scores && data.scores.categories || [];
  const byId = new Map(categories.map((category) => [category.id, category]));
  const tiles = [];
  for (const id of CATEGORY_ORDER) tiles.push(categoryTile(byId.get(id), id));
  tiles.push(platformTile(data.platform));
  for (const tile of tiles) grid.append(tile.button);
  const detail = el("div", "detail");
  detail.hidden = true;
  for (const tile of tiles) {
    tile.button.addEventListener("click", () => {
      const same = openTile === tile.id;
      openTile = same ? "" : tile.id;
      for (const other of tiles) other.button.setAttribute("aria-expanded", other.id === openTile ? "true" : "false");
      detail.replaceChildren();
      if (!openTile) {
        detail.hidden = true;
        return;
      }
      detail.hidden = false;
      for (const row of tile.rows) detail.append(row);
      if (!tile.rows.length) detail.append(el("p", "fix", t("unknown")));
    });
  }
  card.append(grid, detail);
  return card;
}

function categoryTile(category, id) {
  const score = category && category.score != null ? Number(category.score) : null;
  const state = score == null ? "unknown" : score >= 90 ? "pass" : score >= 60 ? "warn" : "fail";
  const label = (COPY[lang].cat && COPY[lang].cat[id]) || (category && category.label) || id;
  const button = tileButton(state, label, score == null ? t("unknown") : String(Math.round(score)));
  button.setAttribute("aria-expanded", "false");
  const rows = (category && category.checks || []).map((check) => {
    const line = el("div", "check-row");
    const earned = check.earned == null ? "—" : String(check.earned);
    const max = check.max_points == null ? "—" : String(check.max_points);
    line.append(el("span", "", check.label || check.id), el("span", "", earned + "/" + max));
    if (check.evidence) line.title = check.evidence;
    return line;
  });
  return { id, button, rows };
}

function platformTile(platform) {
  const name = platform && platform.name;
  const known = name && name !== "unknown";
  const button = tileButton(known ? "pass" : "unknown", t("platform"), known ? name : t("unknown"));
  button.setAttribute("aria-expanded", "false");
  const rows = [];
  if (known) rows.push(el("div", "check-row", name));
  for (const signal of (platform && platform.signals) || []) rows.push(el("div", "check-row", signal));
  return { id: "platform", button, rows };
}

function tileButton(state, label, score) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "tile " + state;
  const head = el("strong", "", label);
  const mark = icon(state);
  const foot = el("em", "", score);
  button.append(mark, head, foot);
  return button;
}

function coverageChart(data) {
  const card = panel(t("coverage"));
  const checks = ((data.scores && data.scores.categories) || []).flatMap((category) => category.checks || []);
  const byId = new Map(checks.map((check) => [check.id, check]));
  let present = 0;
  const row = el("div", "chips-row");
  for (const [id, key] of FIELD_MAP) {
    const check = byId.get(id);
    const ratio = check && check.max_points ? Number(check.earned) / Number(check.max_points) : null;
    const state = ratio == null ? "unknown" : ratio >= 1 ? "pass" : ratio > 0 ? "warn" : "fail";
    if (state === "pass") present += 1;
    row.append(el("span", "field " + state, t(key)));
  }
  const bar = el("div", "cover");
  const fill = el("span", "");
  fill.style.width = Math.round((present / FIELD_MAP.length) * 100) + "%";
  bar.append(fill);
  card.append(bar, row);
  return card;
}

function issueList(data) {
  const card = panel(t("issues"));
  const issues = (data.issues || []).slice().sort((a, b) => rank(a.severity) - rank(b.severity)).slice(0, 6);
  if (!issues.length) {
    card.append(el("p", "fix", t("noIssues")));
    return card;
  }
  const list = el("ol", "issue-list");
  for (const issue of issues) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    const badge = el("span", "badge " + (issue.severity || "low"), t(issue.severity || "low"));
    button.append(badge, el("span", "", issue.title || issue.id || ""));
    const fix = el("p", "fix", issue.fix || "");
    fix.hidden = true;
    button.addEventListener("click", () => { fix.hidden = !fix.hidden; });
    item.append(button);
    if (issue.fix) item.append(fix);
    list.append(item);
  }
  card.append(list);
  return card;
}

function matrixChart(data) {
  const card = panel(t("matrix"));
  const wrap = el("div", "matrix-wrap");
  const table = document.createElement("table");
  table.className = "matrix";
  const head = document.createElement("tr");
  head.append(el("th", "", ""), el("th", "", t("allowed")), el("th", "", t("blocked")), el("th", "", t("unknown")));
  const thead = document.createElement("thead");
  thead.append(head);
  const body = document.createElement("tbody");
  for (const row of matrixRows(data)) {
    const tr = document.createElement("tr");
    tr.append(el("td", "", row.token));
    for (const state of ["allowed", "blocked", "unknown"]) tr.append(dotCell(state, row.state === state));
    body.append(tr);
  }
  table.append(thead, body);
  wrap.append(table);
  card.append(wrap);
  return card;
}

function matrixRows(data) {
  const entries = (data.robots && data.robots.entries) || [];
  if (entries.length) {
    return entries.map((entry) => {
      const path = (entry.paths || [])[0];
      let state = "unknown";
      if (path && path.allowed === true) state = "allowed";
      else if (path && path.allowed === false) state = "blocked";
      return { token: entry.token, state };
    });
  }
  const rows = [];
  for (const vendor of data.vendors || []) {
    for (const crawler of vendor.crawlers || []) {
      const status = crawler.status;
      const state = status === "allowed" ? "allowed" : status === "blocked" || status === "disallowed" ? "blocked" : "unknown";
      rows.push({ token: crawler.token, state });
    }
  }
  return rows;
}

function dotCell(state, on) {
  const cell = document.createElement("td");
  const dot = el("span", "dot" + (on ? " on " + state : ""));
  cell.append(dot);
  return cell;
}

function readinessWord(value) {
  if (value === "ready") return t("ready");
  if (value === "partial" || value === "gaps") return t("partial");
  if (value === "not_checked") return t("unchecked");
  return t("unknown");
}

function rank(severity) {
  if (severity === "high") return 0;
  if (severity === "medium") return 1;
  return 2;
}

function panel(title, heading) {
  const card = el("section", "panel");
  if (heading !== false) card.append(el("h2", "", title));
  return card;
}

function icon(state) {
  const svg = svgEl("svg", { width: "16", height: "16", viewBox: "0 0 16 16", "aria-hidden": "true" });
  const color = state === "pass" ? "#c6f19d" : state === "warn" ? "#f3e2a2" : state === "fail" ? "#f3c3a8" : "#9aa39a";
  if (state === "pass") svg.append(svgEl("path", { d: "M3 8.5 6.2 12 13 4", fill: "none", stroke: color, "stroke-width": "1.8" }));
  else if (state === "warn") svg.append(svgEl("path", { d: "M8 2.5 14.5 14H1.5Z", fill: "none", stroke: color, "stroke-width": "1.4" }));
  else if (state === "fail") svg.append(svgEl("path", { d: "M4 4 12 12 M12 4 4 12", fill: "none", stroke: color, "stroke-width": "1.6" }));
  else svg.append(svgEl("circle", { cx: "8", cy: "8", r: "5.5", fill: "none", stroke: color, "stroke-width": "1.4", "stroke-dasharray": "2 2" }));
  return svg;
}

function svgEl(name, attrs) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

function el(tagName, className, text) {
  const node = document.createElement(tagName);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function boot() {
  try {
    for (const button of document.querySelectorAll("[data-set-lang]")) {
      button.addEventListener("click", () => setLang(button.dataset.setLang));
    }
    if (form) {
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        analyze(urlInput.value);
      });
    }
    lang = initialLang();
    buildChips();
    applyCopy();
    if (urlInput) urlInput.focus();
  } catch (error) {
    showLiveError(t("errScript"));
  }
}

boot();
