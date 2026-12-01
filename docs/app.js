const KEY = "eyelevel.lang";
const SAMPLES = [
  { id: "logitech", file: "logitech.json" },
  { id: "native-union", file: "native-union.json" },
];

const COPY = {
  en: {
    title: "EyeLevel · Product-page audit for shopping agents",
    skip: "Read a saved report",
    navReport: "Saved reports",
    kicker: "Layer 1 · page audit",
    h1: "Product-page audit for shopping agents",
    lede: "EyeLevel checks whether a product page can be fetched and read by shopping and Q&A agents.",
    fact: "The score ranks what to fix first. It is not a recommendation probability.",
    note: "This page is static. It opens saved JSON reports. A live fetch stays on your machine, with eyelevel audit or the local API, because a browser cannot call other sites.",
    cta: "Read a saved report",
    checksHeading: "What one audit records",
    cardSharedTitle: "Shared checks",
    cardShared: "Access, raw HTML, structured data, price consistency, the sitemap, and content heuristics. A blocked training crawler is only a note.",
    cardVendorTitle: "Vendors",
    cardVendor: "OpenAI, Google, xAI, Perplexity, Microsoft, Anthropic, and Amazon. Only checked official docs are cited. No field list means unknown, not a failure.",
    cardLocalTitle: "Local audit",
    cardLocal: "After pip install -e ., run eyelevel audit URL. Check logs with eyelevel logs. Add --lang zh for Chinese.",
    reportsTitle: "Saved reports",
    statusLoading: "Reading the report…",
    statusReading: "Reading",
    statusSaved: "This is a saved report, not a fresh fetch of that site.",
    statusError: "Could not read the report file. Open this directory over HTTP, not file://.",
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
    token: "token",
    role: "Role",
    result: "Result",
    logitech: "Logitech MX Master 3S",
    "native-union": "Native Union case",
    footer: "EyeLevel layer 1. The Pages site shows saved audits only.",
    switchLabel: "Saved reports",
  },
  zh: {
    title: "EyeLevel · 给购物代理看的商品页审计",
    skip: "阅读已保存的报告",
    navReport: "已保存的报告",
    kicker: "第 1 层 · 页面审计",
    h1: "给购物代理看的商品页审计",
    lede: "EyeLevel 检查一个商品页能不能被购物和问答代理抓取、读懂。",
    fact: "分数只排列该先改什么，不代表被推荐的概率。",
    note: "这个页面是静态的，只打开已经保存的 JSON 报告。实时抓取要在你自己的机器上跑 eyelevel audit 或本机 API，因为浏览器不能直接请求别人的网站。",
    cta: "阅读已保存的报告",
    checksHeading: "一次审计会记下什么",
    cardSharedTitle: "共享检查",
    cardShared: "可访问性、原始 HTML、结构化数据、价格一致性、sitemap 和内容启发式。训练类爬虫被拒绝只记备注。",
    cardVendorTitle: "按厂商",
    cardVendor: "OpenAI、Google、xAI、Perplexity、Microsoft、Anthropic、Amazon。只引用已核对的官方文档。没有字段表就标未知，不当成失败。",
    cardLocalTitle: "本地审计",
    cardLocal: "pip install -e . 之后运行 eyelevel audit URL。日志核对用 eyelevel logs。中文报告加 --lang zh。",
    reportsTitle: "已保存的报告",
    statusLoading: "正在读取报告…",
    statusReading: "正在读取",
    statusSaved: "这是保存的报告，不是刚刚从该网站重新抓取的。",
    statusError: "读不到报告文件。请通过 HTTP 打开这个目录，不要用 file://。",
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
    token: "token",
    role: "角色",
    result: "结果",
    logitech: "罗技 MX Master 3S",
    "native-union": "Native Union 手机壳",
    footer: "EyeLevel 第 1 层。Pages 上只展示已经保存的审计。",
    switchLabel: "已保存的报告",
  },
};

const statusEl = document.querySelector("#status");
const reportEl = document.querySelector("#report-body");
const switcher = document.querySelector("#switch");
let lang = "en";
let current = SAMPLES[0];
let requestId = 0;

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

function applyCopy() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = t("title");
  document.querySelector(".skip").textContent = t("skip");
  switcher.setAttribute("aria-label", t("switchLabel"));
  for (const node of document.querySelectorAll("[data-i18n]")) {
    node.textContent = t(node.dataset.i18n);
  }
  for (const button of document.querySelectorAll("[data-set-lang]")) {
    button.setAttribute("aria-pressed", button.dataset.setLang === lang ? "true" : "false");
  }
  for (const button of switcher.querySelectorAll("button")) {
    const sample = SAMPLES.find((item) => item.id === button.dataset.sample);
    if (sample) button.textContent = t(sample.id);
  }
}

function setLang(next) {
  lang = next === "zh" ? "zh" : "en";
  localStorage.setItem(KEY, lang);
  const url = new URL(location.href);
  url.searchParams.set("lang", lang);
  history.replaceState(null, "", url.pathname + url.search + url.hash);
  applyCopy();
  load(current);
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
  const ticket = ++requestId;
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
    if (ticket !== requestId) return;
    render(data);
    statusEl.textContent = t("statusSaved");
  } catch (error) {
    if (ticket !== requestId) return;
    statusEl.textContent = t("statusError") + " " + error.message;
  }
}

function render(data) {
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
  for (const issue of list.slice(0, 8)) {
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
  const parts = [banner, score, cats];
  if (notes.childNodes.length) parts.push(notes);
  parts.push(issues, vendors);
  reportEl.append(...parts);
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
lang = initialLang();
buildSwitch();
applyCopy();
load(current);
