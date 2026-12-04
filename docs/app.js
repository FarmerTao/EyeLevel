const KEY = "eyelevel.lang";
const SAMPLES = [
  { id: "logitech", file: "logitech.json" },
  { id: "native-union", file: "native-union.json" },
];
const VENDOR_NAMES = {
  openai: "OpenAI",
  google: "Google",
  xai: "xAI / Grok",
  perplexity: "Perplexity",
  microsoft: "Microsoft / Bing",
  anthropic: "Anthropic",
  amazon: "Amazon",
};
const CATEGORY_ORDER = ["access", "rendering", "structured_data", "consistency", "discovery", "content"];
// Same order as SEVERITY_RANK in src/eyelevel/audit/checks.py.
const SEVERITY_ORDER = ["critical", "high", "medium", "low", "info"];
const FIELD_ORDER = { fail: 0, warn: 1, pass: 2, na: 3 };
const ISSUE_PREVIEW = 5;
// The API stops fetching after its audit budget (90 s by default) and a sleeping
// Render instance takes about a minute to wake. Past this the page stops waiting.
const LIVE_TIMEOUT_MS = 180000;

const COPY = {
  en: {
    title: "EyeLevel",
    skip: "Analyze a product URL",
    tagline: "Paste a product URL. The score ranks what to fix first.",
    urlLabel: "Product URL",
    urlPlaceholder: "https://shop.example/products/item",
    analyze: "Analyze",
    analyzing: "Analyzing…",
    probeOpt: "Probe AI crawler UAs",
    probeHint: "Also tests crawler UA strings from this server (indicative only)",
    probeTitle: "Crawler UA probe (indicative)",
    probeChallenge: "Challenge",
    probeOk: "OK",
    probeBlocked: "Blocked",
    logitech: "Logitech MX Master 3S",
    "native-union": "Native Union case",
    examples: "Examples",
    offline: "Live audit is not connected. Analyze opens a labeled example, not a result for the URL you typed.",
    demoBanner: "Demo mode: showing example report for {sample}; live analysis of {url} needs the audit service.",
    errScript: "The page script hit an error. The search box is still usable.",
    progress: ["Contacting the audit service…", "Fetching the product page…", "Reading robots and structured data…", "Scoring this run…"],
    waking: "If the service was idle, waking it can take about a minute.",
    elapsed: "{s} s",
    errInvalid: "Enter an http or https product URL.",
    errTimeout: "The audit timed out. Try again.",
    errBlocked: "The store blocked this fetch.",
    errRate: "Too many audits from this network. Wait a few minutes.",
    errNetwork: "Could not reach the audit service.",
    errExample: "Could not read that example.",
    scoreCaption: "Optimization priority, not a recommendation probability.",
    scoreInconclusive: "Score withheld: the product page was not read in this run.",
    scoreAria: "Overall score {score} out of 100",
    reportReady: "Report ready. Overall score {score} out of 100.",
    reportInconclusive: "Audit finished: inconclusive.",
    verdictReady: "Ready",
    verdictNeedsWork: "Needs work",
    verdictBlocked: "Blocked",
    verdictInconclusive: "Inconclusive",
    notProductNote: "This page does not look like a product detail page; missing Product markup may be expected.",
    cliRetryLabel: "Run locally from your own IP if this server was rate-limited or blocked:",
    copyCli: "Copy CLI",
    jsonldTitle: "Suggested Product JSON-LD",
    jsonldNote: "Filled with facts parsed from this run. Replace every REPLACE_WITH_* placeholder with real store data before publishing.",
    copyJsonld: "Copy JSON-LD",
    exampleTag: "Example report",
    untitled: "Product page",
    httpStatus: "HTTP {status}",
    took: "Audit took {s} s",
    copyMd: "Copy Markdown",
    copied: "Copied",
    copyFailed: "Copy failed",
    downloadJson: "Download JSON",
    issues: "Top issues",
    noIssues: "No issues recorded.",
    showAll: "Show all {n} issues",
    showFewer: "Show fewer",
    why: "Why it matters",
    evidence: "Evidence",
    fix: "Fix",
    breakdown: "Score breakdown",
    weight: "Weight {n}%",
    heuristic: "Heuristic",
    notApplicable: "N/A",
    coverage: "Structured data fields",
    fieldsComplete: "{n} of {total} fields complete",
    points: "{earned}/{max} points",
    complete: "Complete",
    partialField: "Partial",
    missing: "Missing",
    vendors: "Vendors",
    crawlers: "Crawlers",
    specs: "Specs",
    sources: "Sources",
    checkedOn: "Docs checked {date}",
    matrix: "Crawler access",
    robotsUnread: "robots.txt could not be read ({detail}), so the rules for these crawlers are unknown.",
    trainingNote: "Dashed cards are training crawlers. They are listed but do not change the score.",
    limits: "Notes and limits of this run",
    allowed: "Allowed",
    blocked: "Blocked",
    unknown: "Unknown",
    unchecked: "Unchecked",
    ready: "Ready",
    partial: "Partial",
    gaps: "Gaps",
    platform: "Platform",
    critical: "Critical",
    high: "High",
    medium: "Medium",
    low: "Low",
    info: "Info",
    cat: { access: "Accessibility", rendering: "Raw HTML", structured_data: "Structured data", consistency: "Consistency", discovery: "Discovery", content: "Content" },
    purpose: { search_index: "Search index", training: "Training", user_triggered_fetch: "User fetch" },
    navLabel: "Sections",
    navReport: "Report",
    navChecks: "Checks",
    navCrawlers: "Crawlers",
    navCli: "CLI",
    modeLabel: "Workspace",
    modeAudit: "Page Audit",
    modeMonitor: "Crawler Monitor",
    headline: "Can AI shopping agents read your product page?",
    factChecks: "weighted checks",
    factCrawlers: "crawlers matched",
    factVendors: "vendors compared with their docs",
    scrollCue: "See a sample report",
    previewEyebrow: "The report",
    previewTitle: "A report you can work from",
    previewLead: "Every run ends in one score, a fix list ranked by severity, and the evidence behind each line. This is a saved run, drawn by the same code as a live one.",
    previewTabs: "Example reports",
    previewOpen: "Open the full report",
    previewLoading: "Loading the saved run…",
    previewOverall: "Overall",
    checksEyebrow: "What it checks",
    checksTitle: "Six checks, weighted by what an agent needs",
    checksLead: "Structured data weighs the most, because that is where agents read price, stock and identifiers. The report lists every check behind each part.",
    accessText: "Can a crawler get the page at all: status, HTTPS, speed, challenge pages, noindex and robots.txt.",
    renderingText: "Is the product in the HTML before any script runs: title, h1, visible text, price and stock.",
    structuredText: "Product JSON-LD or microdata, compared field by field with Google's merchant listing docs.",
    consistencyText: "Do the markup, the visible page and Open Graph agree on name, price and stock?",
    discoveryText: "Can the URL be found again: canonical, hreflang, robots.txt and the sitemap.",
    contentText: "Is there enough to answer a shopper: a specific title, a description, specs, FAQ and policies.",
    tag: { status: "HTTP status", timing: "Response time", priceMachine: "Machine-readable price", stockSignal: "Availability signal", gtin: "gtin or mpn", priceMatch: "Prices match", stockMatch: "Availability matches", specs: "Spec table", policy: "Policy links" },
    crawlersEyebrow: "Who reads it",
    crawlersTitle: "21 crawlers, matched one by one",
    crawlersLead: "Each token is checked against your robots.txt. Search and shopping crawlers count toward the score. Training crawlers are listed but never lower it.",
    crawlersVendors: "Vendor readiness is compared with each vendor's own documentation, and the report cites it.",
    legendSearch: "Search and shopping, scored",
    legendTraining: "Training, listed only",
    trainingSr: " (training)",
    pageNode: "Your product page",
    howEyebrow: "How a run works",
    howTitle: "Three steps, all on the server",
    howLead: "The lines under each step come from the saved Logitech run above.",
    step1Title: "Fetch like a crawler",
    step1Text: "The page, robots.txt, sitemaps and llms.txt, 0.35 s apart and about 40 requests at most. A 429 is retried once.",
    step2Title: "Read the raw HTML",
    step2Text: "No headless browser and no page JavaScript: JSON-LD, microdata, the visible price and stock, canonical and Open Graph.",
    step3Title: "Score and rank",
    step3Text: "Six weighted parts make one score. Issues are sorted by severity, each with its evidence and a fix.",
    cliEyebrow: "Open source",
    cliTitle: "Run the audit on your own machine",
    cliLead: "The same audit runs from the command line and writes Markdown or JSON. It can also read your access logs to show which AI crawlers really came.",
    cliAudit: "One URL, the same report as this page.",
    cliLogs: "AI crawler visits in nginx or Cloudflare logs, checked against published IP ranges.",
    cliServe: "This page and its API on localhost.",
    cliSource: "View the source on GitHub",
    closeTitle: "The score ranks what to fix first. It is not the chance that an agent recommends you.",
    closeText: "No headless browser runs and page JavaScript is not executed. A report covers only what that run fetched.",
    closeCta: "Analyze a product URL",
    footLayer: "EyeLevel: page audit + live AI crawler & exposure monitor",
    footSource: "Source on GitHub",
    footFonts: "Geist and Geist Mono, SIL Open Font License",
  },
  zh: {
    title: "EyeLevel",
    skip: "审计一个商品 URL",
    tagline: "粘贴商品 URL。分数只排列该先改什么。",
    urlLabel: "商品 URL",
    urlPlaceholder: "https://shop.example/products/item",
    analyze: "分析",
    analyzing: "正在分析…",
    probeOpt: "同时用 AI 爬虫 UA 实测探测",
    probeHint: "从当前服务器模拟各家爬虫 UA 额外发请求（仅供参考，不同于官方 IP）",
    probeTitle: "AI 爬虫 UA 实测探测（仅供参考）",
    probeChallenge: "人机挑战页",
    probeOk: "正常返回",
    probeBlocked: "被拦截",
    logitech: "罗技 MX Master 3S",
    "native-union": "Native Union 手机壳",
    examples: "示例",
    offline: "实时审计还没接上。点分析会打开一份标明来源的示例，不是你输入的网址的结果。",
    demoBanner: "演示模式：正在展示「{sample}」的示例报告；对 {url} 的实时分析需要审计服务。",
    errScript: "页面脚本出错了。搜索框仍然可以用。",
    progress: ["正在联系审计服务…", "正在抓取商品页…", "正在读 robots 和结构化数据…", "正在打分…"],
    waking: "如果服务刚从空闲里醒来，大约要一分钟。",
    elapsed: "{s} 秒",
    errInvalid: "请输入 http 或 https 的商品 URL。",
    errTimeout: "这次审计超时了。再试一次。",
    errBlocked: "商店拦住了这次抓取。",
    errRate: "这个网络的审计次数太多了。等几分钟再试。",
    errNetwork: "连不上审计服务。",
    errExample: "读不到这个示例。",
    scoreCaption: "优化优先级，不是被推荐的概率。",
    scoreInconclusive: "本次未成功读取商品页，不以总分作为页面质量判断。",
    scoreAria: "总分 {score}，满分 100",
    reportReady: "报告已生成。总分 {score}，满分 100。",
    reportInconclusive: "审计完成：本次无法下结论。",
    verdictReady: "已就绪",
    verdictNeedsWork: "需要改进",
    verdictBlocked: "被挡住",
    verdictInconclusive: "无法下结论",
    notProductNote: "这个页面看起来不像商品详情页，缺少 Product 结构化标记不一定代表站点有问题。",
    cliRetryLabel: "如果店铺限制了当前审计服务器的机房 IP，可以在本地网络执行命令复测：",
    copyCli: "复制命令",
    jsonldTitle: "建议补充的 Product JSON-LD 骨架",
    jsonldNote: "已自动填入本次抓到的商品字段，上线前请把所有 REPLACE_WITH_* 占位符替换为真实数据。",
    copyJsonld: "复制 JSON-LD",
    exampleTag: "示例报告",
    untitled: "商品页",
    httpStatus: "HTTP {status}",
    took: "审计用时 {s} 秒",
    copyMd: "复制 Markdown",
    copied: "已复制",
    copyFailed: "复制失败",
    downloadJson: "下载 JSON",
    issues: "优先问题",
    noIssues: "没有记下问题。",
    showAll: "显示全部 {n} 个问题",
    showFewer: "收起",
    why: "为什么重要",
    evidence: "证据",
    fix: "怎么改",
    breakdown: "分项得分",
    weight: "权重 {n}%",
    heuristic: "启发式",
    notApplicable: "不适用",
    coverage: "结构化数据字段",
    fieldsComplete: "{total} 个字段里 {n} 个完整",
    points: "{earned}/{max} 分",
    complete: "完整",
    partialField: "部分",
    missing: "缺失",
    vendors: "厂商",
    crawlers: "爬虫",
    specs: "规范",
    sources: "来源",
    checkedOn: "文档核对于 {date}",
    matrix: "爬虫访问",
    robotsUnread: "这次读不到 robots.txt（{detail}），这些爬虫的规则未知。",
    trainingNote: "虚线卡片是训练爬虫：只列出来，不影响分数。",
    limits: "这次审计的说明与局限",
    allowed: "允许",
    blocked: "拒绝",
    unknown: "未知",
    unchecked: "未检查",
    ready: "就绪",
    partial: "部分",
    gaps: "有缺口",
    platform: "平台",
    critical: "严重",
    high: "高",
    medium: "中",
    low: "低",
    info: "提示",
    cat: { access: "可访问性", rendering: "原始 HTML", structured_data: "结构化数据", consistency: "一致性", discovery: "可发现性", content: "内容" },
    purpose: { search_index: "搜索索引", training: "训练", user_triggered_fetch: "用户触发抓取" },
    navLabel: "页面导航",
    navReport: "报告",
    navChecks: "检查项",
    navCrawlers: "爬虫",
    navCli: "命令行",
    modeLabel: "功能切换",
    modeAudit: "页面诊断",
    modeMonitor: "爬虫与曝光监控",
    headline: "AI 购物代理读得懂你的商品页吗？",
    factChecks: "项加权检查",
    factCrawlers: "个爬虫逐个核对",
    factVendors: "家厂商按官方文档对照",
    scrollCue: "看一份示例报告",
    previewEyebrow: "报告",
    previewTitle: "一份能照着改的报告",
    previewLead: "每次审计都会给出一个分数、一份按严重程度排好的修改清单，以及每一条背后的证据。下面是一次保存下来的审计，和实时结果用同一套代码绘制。",
    previewTabs: "示例报告",
    previewOpen: "打开完整报告",
    previewLoading: "正在读取保存的审计…",
    previewOverall: "总分",
    checksEyebrow: "检查什么",
    checksTitle: "六项检查，按代理的需要加权",
    checksLead: "结构化数据权重最高，因为代理从这里读价格、库存和商品标识。报告会列出每一项背后的全部检查。",
    accessText: "爬虫到底能不能拿到页面：状态码、HTTPS、速度、挑战页、noindex 和 robots.txt。",
    renderingText: "不跑任何脚本时，HTML 里有没有商品：标题、h1、可见文字、价格和库存。",
    structuredText: "Product 的 JSON-LD 或 microdata，逐个字段对照 Google merchant listing 文档。",
    consistencyText: "标记、页面可见内容和 Open Graph 在名称、价格、库存上是否一致？",
    discoveryText: "这个 URL 还能不能被找到：canonical、hreflang、robots.txt 和 sitemap。",
    contentText: "内容够不够回答购物者：具体的标题、描述、规格、FAQ 和政策。",
    tag: { status: "HTTP 状态", timing: "响应时间", priceMachine: "机器可读价格", stockSignal: "库存信号", gtin: "gtin 或 mpn", priceMatch: "价格一致", stockMatch: "库存一致", specs: "规格表", policy: "政策链接" },
    crawlersEyebrow: "谁在读",
    crawlersTitle: "21 个爬虫，逐个核对",
    crawlersLead: "每个爬虫标识都会和你的 robots.txt 逐条匹配。搜索和购物爬虫计入分数；训练爬虫只列出来，不会扣分。",
    crawlersVendors: "厂商就绪度按各家官方文档核对，报告里附上出处。",
    legendSearch: "搜索与购物，计分",
    legendTraining: "训练，只列出",
    trainingSr: "（训练）",
    pageNode: "你的商品页",
    howEyebrow: "一次审计怎么跑",
    howTitle: "三步，全部在服务器上完成",
    howLead: "每一步下面的几行，都来自上面那次保存的罗技审计。",
    step1Title: "像爬虫一样抓取",
    step1Text: "商品页、robots.txt、sitemap 和 llms.txt，请求间隔 0.35 秒，最多约 40 次。遇到 429 只重试一次。",
    step2Title: "读原始 HTML",
    step2Text: "不用无头浏览器，也不执行页面 JavaScript：读 JSON-LD、microdata、可见的价格和库存、canonical 和 Open Graph。",
    step3Title: "打分并排序",
    step3Text: "六个加权部分合成一个分数；问题按严重程度排序，每条都附证据和改法。",
    cliEyebrow: "开源",
    cliTitle: "在自己的机器上跑审计",
    cliLead: "同样的审计可以在命令行运行，输出 Markdown 或 JSON；还能读访问日志，看哪些 AI 爬虫真的来过。",
    cliAudit: "一个 URL，和本页一样的报告。",
    cliLogs: "从 nginx 或 Cloudflare 日志里找 AI 爬虫，并对照公开的 IP 段。",
    cliServe: "在 localhost 上运行本页和它的 API。",
    cliSource: "在 GitHub 查看源码",
    closeTitle: "分数只排列先改什么，不是被代理推荐的概率。",
    closeText: "不运行无头浏览器，也不执行页面 JavaScript。报告只覆盖那一次抓到的内容。",
    closeCta: "分析一个商品 URL",
    footLayer: "EyeLevel：页面诊断 + AI 爬虫与曝光监控",
    footSource: "GitHub 源码",
    footFonts: "Geist 与 Geist Mono，SIL Open Font License",
  },
};

const form = document.querySelector("#search");
const urlInput = document.querySelector("#url");
const probeInput = document.querySelector("#probe-ua");
const analyzeButton = document.querySelector("#analyze");
const noteEl = document.querySelector("#search-note");
const progressEl = document.querySelector("#progress");
const progressText = document.querySelector("#progress-text");
const progressTime = document.querySelector("#progress-time");
const liveError = document.querySelector("#live-error");
const liveEl = document.querySelector("#live");
const liveBody = document.querySelector("#live-body");
const demoBanner = document.querySelector("#demo-banner");
const chips = document.querySelector("#chips");
const announcer = document.querySelector("#announce");
let lang = "en";
let requestId = 0;
let busy = false;
let progressTimer = 0;
let progressToken = 0;
let inflight = null;
let view = null;
let report = null;
let ui = freshUi();
let uidCounter = 0;
const sampleCache = new Map();
const liveCache = new Map();
const urlsByReport = new WeakMap();

function freshUi() {
  return { open: new Set(), allIssues: false };
}

function readStoredLang() {
  try {
    return localStorage.getItem(KEY);
  } catch (error) {
    return null;
  }
}

function storeLang(value) {
  try {
    localStorage.setItem(KEY, value);
  } catch (error) {
    // Storage can be blocked (private windows, strict settings). The toggle still works.
  }
}

function initialLang() {
  let query = null;
  try {
    query = new URLSearchParams(location.search).get("lang");
  } catch (error) {
    query = null;
  }
  if (query === "en" || query === "zh") {
    storeLang(query);
    return query;
  }
  return readStoredLang() === "zh" ? "zh" : "en";
}

function lookup(table, key) {
  if (key in table) return table[key];
  return key.split(".").reduce((node, part) => (node == null ? undefined : node[part]), table);
}

function t(key, vars) {
  let text = lookup(COPY[lang], key);
  if (text == null) text = lookup(COPY.en, key);
  if (text == null) return "";
  if (vars && typeof text === "string") {
    text = text.replace(/\{(\w+)\}/g, (match, name) => (name in vars ? String(vars[name]) : match));
  }
  return text;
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

function reducedMotion() {
  return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
}

function finePointer() {
  return Boolean(window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches);
}

function applyCopy() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  setTitle();
  for (const node of document.querySelectorAll("[data-i18n]")) node.textContent = t(node.dataset.i18n);
  for (const node of document.querySelectorAll("[data-i18n-placeholder]")) node.placeholder = t(node.dataset.i18nPlaceholder);
  for (const node of document.querySelectorAll("[data-i18n-label]")) node.setAttribute("aria-label", t(node.dataset.i18nLabel));
  for (const button of document.querySelectorAll("[data-set-lang]")) {
    button.setAttribute("aria-pressed", button.dataset.setLang === lang ? "true" : "false");
  }
  chips.setAttribute("aria-label", t("examples"));
  const chipsLabel = chips.querySelector(".chips-label");
  if (chipsLabel) chipsLabel.textContent = t("examples");
  for (const button of chips.querySelectorAll("[data-sample]")) button.textContent = t(button.dataset.sample);
  analyzeButton.textContent = t(busy ? "analyzing" : "analyze");
  syncNote();
  if (report && view && view.kind === "demo") showDemoBanner(view.url, view.id);
}

function syncNote() {
  const text = demoMode() ? t("offline") : "";
  noteEl.textContent = text;
  noteEl.hidden = !text || Boolean(report && view && view.kind === "demo");
}

function setTitle() {
  if (!report) {
    document.title = t("title");
    return;
  }
  const parts = [];
  const diag = report.diagnosis || null;
  if (diag && diag.verdict === "inconclusive") {
    parts.push(diag.label || t("verdictInconclusive"));
  } else {
    const score = overallScore(report);
    if (score != null) parts.push(String(score));
  }
  const host = hostOf(reportUrl(report));
  if (host) parts.push(host);
  document.title = parts.length ? parts.join(" · ") + " — " + t("title") : t("title");
}

function setLang(next) {
  const value = next === "zh" ? "zh" : "en";
  if (value === lang) return;
  lang = value;
  storeLang(lang);
  try {
    const url = new URL(location.href);
    url.searchParams.set("lang", lang);
    history.replaceState(null, "", url.pathname + url.search + url.hash);
  } catch (error) {
    // Some embedded contexts refuse replaceState. The language still switches.
  }
  applyCopy();
  window.dispatchEvent(new CustomEvent("eyelevel:lang", { detail: { lang } }));
  // Relabel what is on screen at once; report text follows when the other language arrives.
  if (report) render(report, { fresh: false });
  if (previewReady) showPreview(false);
  scheduleLines();
  if (!view || busy) return;
  if (view.kind === "sample") loadSample(view.id, { fresh: false });
  else if (view.kind === "demo") runDemo(view.url, { animate: false, fresh: false });
  else if (view.kind === "live") analyze(view.url, { fresh: false });
}

function sampleById(id) {
  return SAMPLES.find((item) => item.id === id) || null;
}

function fetchSample(id, forLang) {
  const sample = sampleById(id) || SAMPLES[0];
  const path = (forLang === "en" ? "reports/en/" : "reports/") + sample.file;
  if (!sampleCache.has(path)) {
    const request = fetch(path).then((response) => {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    });
    sampleCache.set(path, request);
    request.catch(() => sampleCache.delete(path));
  }
  return sampleCache.get(path);
}

async function sampleInCurrentLang(id) {
  let asked = lang;
  let data = await fetchSample(id, asked);
  while (asked !== lang) {
    asked = lang;
    data = await fetchSample(id, asked);
  }
  return data;
}

function buildChips() {
  chips.replaceChildren();
  chips.setAttribute("aria-label", t("examples"));
  const label = el("span", "chips-label", t("examples"));
  label.setAttribute("aria-hidden", "true");
  chips.append(label);
  for (const sample of SAMPLES) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "pill chip";
    button.dataset.sample = sample.id;
    button.textContent = t(sample.id);
    button.addEventListener("click", () => loadSample(sample.id));
    const warm = () => fetchSample(sample.id, lang).catch(() => {});
    button.addEventListener("pointerenter", warm, { once: true });
    button.addEventListener("focus", warm, { once: true });
    chips.append(button);
  }
}

function hideDemoBanner() {
  demoBanner.hidden = true;
  demoBanner.textContent = "";
}

function showDemoBanner(url, id) {
  demoBanner.hidden = false;
  demoBanner.textContent = t("demoBanner", { sample: t(id), url });
}

function demoSample(url) {
  let n = 0;
  for (let i = 0; i < url.length; i += 1) n = (n + url.charCodeAt(i)) % SAMPLES.length;
  return SAMPLES[n];
}

function begin() {
  if (inflight) {
    inflight.abort();
    inflight = null;
  }
  stopProgress();
  return ++requestId;
}

function setBusy(on) {
  busy = on;
  analyzeButton.disabled = on;
  analyzeButton.textContent = t(on ? "analyzing" : "analyze");
  form.setAttribute("aria-busy", on ? "true" : "false");
}

function finish(ticket) {
  if (ticket !== requestId) return;
  stopProgress();
  setBusy(false);
}

async function loadSample(id, options) {
  const fresh = !options || options.fresh !== false;
  const ticket = begin();
  setBusy(false);
  showLiveError("");
  try {
    const data = await sampleInCurrentLang(id);
    if (ticket !== requestId) return;
    view = { kind: "sample", id };
    render(data, { fresh });
  } catch (error) {
    if (ticket !== requestId) return;
    clearReport();
    showLiveError(t("errExample"));
  } finally {
    finish(ticket);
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

function invalidUrl() {
  showLiveError(t("errInvalid"));
  urlInput.setAttribute("aria-invalid", "true");
  urlInput.focus();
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
  if (!message) urlInput.removeAttribute("aria-invalid");
}

function setProgressLine(text) {
  if (progressText.textContent !== text) progressText.textContent = text;
}

function startProgress() {
  const started = Date.now();
  const token = ++progressToken;
  progressEl.hidden = false;
  const tick = () => {
    if (token !== progressToken) return;
    const seconds = Math.floor((Date.now() - started) / 1000);
    const lines = t("progress");
    const step = Math.min(lines.length - 1, Math.floor(seconds / 4));
    // Only the step line is a live region; the seconds counter is aria-hidden.
    setProgressLine(lines[step] + (seconds >= 8 ? " " + t("waking") : ""));
    progressTime.textContent = t("elapsed", { s: seconds });
  };
  tick();
  progressTimer = window.setInterval(tick, 1000);
}

function stopProgress() {
  progressToken += 1;
  window.clearInterval(progressTimer);
  window.clearTimeout(progressTimer);
  progressEl.hidden = true;
  progressTime.textContent = "";
}

function delay(ms) {
  const token = progressToken;
  return new Promise((resolve) => {
    progressTimer = window.setTimeout(() => resolve(token === progressToken), ms);
  });
}

async function playProgress(ticket) {
  const count = t("progress").length;
  progressEl.hidden = false;
  progressTime.textContent = "";
  for (let i = 0; i < count; i += 1) {
    if (ticket !== requestId) return false;
    setProgressLine(t("progress")[i]);
    const alive = await delay(700);
    if (!alive || ticket !== requestId) return false;
  }
  return ticket === requestId;
}

function seedProblem(data) {
  const page = firstPage(data);
  const error = String(page.error || "");
  const lower = error.toLowerCase();
  if (page.challenge || page.status === 401 || page.status === 403 || page.status === 429) return t("errBlocked");
  if (lower.includes("timed out") || error.includes("超时")) return t("errTimeout");
  return "";
}

async function runDemo(raw, options) {
  const opts = options || {};
  const animate = opts.animate !== false;
  const fresh = opts.fresh !== false;
  const target = publicUrl(raw);
  if (!target) {
    invalidUrl();
    return;
  }
  const sticky = view && view.kind === "demo" && view.url === target ? sampleById(view.id) : null;
  const sample = sticky || demoSample(target);
  const ticket = begin();
  if (fresh) urlInput.value = target;
  setBusy(true);
  showLiveError("");
  try {
    const early = fetchSample(sample.id, lang);
    early.catch(() => {});
    if (animate) {
      const played = await playProgress(ticket);
      if (!played) return;
    }
    const data = await sampleInCurrentLang(sample.id);
    if (ticket !== requestId) return;
    view = { kind: "demo", url: target, id: sample.id };
    render(data, { fresh });
  } catch (error) {
    if (ticket !== requestId) return;
    clearReport();
    showLiveError(t("errExample"));
  } finally {
    finish(ticket);
  }
}

async function analyze(raw, options) {
  if (demoMode()) return runDemo(raw, options);
  const fresh = !options || options.fresh !== false;
  const target = publicUrl(raw);
  if (!target) {
    invalidUrl();
    return;
  }
  if (fresh) urlInput.value = target;
  const askedLang = lang;
  const probeUa = Boolean(probeInput && probeInput.checked);
  const cacheKey = askedLang + "|" + (probeUa ? "1" : "0") + "|" + target;
  // A language switch reuses an audit already made in that language; a new submit always re-runs.
  if (!fresh && liveCache.has(cacheKey)) {
    const cachedTicket = begin();
    view = { kind: "live", url: target };
    render(liveCache.get(cacheKey), { fresh: false });
    finish(cachedTicket);
    return;
  }
  const ticket = begin();
  const controller = new AbortController();
  inflight = controller;
  let timedOut = false;
  const timer = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, LIVE_TIMEOUT_MS);
  setBusy(true);
  showLiveError("");
  startProgress();
  try {
    const response = await fetch(apiBase() + "/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: target, lang: askedLang, max_pages: 1, probe_ua: probeUa }),
      signal: controller.signal,
    });
    let payload = null;
    try { payload = await response.json(); } catch (error) { payload = null; }
    if (ticket !== requestId) return;
    if (response.status === 429 || response.status === 503) {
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
    liveCache.set(cacheKey, payload);
    view = { kind: "live", url: target };
    render(payload, { fresh });
    if (!payload.diagnosis) {
      const problem = seedProblem(payload);
      if (problem) showLiveError(problem);
    }
  } catch (error) {
    if (ticket !== requestId) return;
    showLiveError(timedOut ? t("errTimeout") : t("errNetwork"));
  } finally {
    window.clearTimeout(timer);
    if (inflight === controller) inflight = null;
    finish(ticket);
  }
}

function render(data, options) {
  const fresh = !options || options.fresh !== false;
  if (fresh) ui = freshUi();
  report = data;
  const nodes = [summaryPanel(data), issuesPanel(data), breakdownPanel(data), fieldsPanel(data), vendorsPanel(data), crawlersPanel(data)];
  const probe = probePanel(data);
  if (probe) nodes.push(probe);
  const jsonld = jsonldPanel(data);
  if (jsonld) nodes.push(jsonld);
  const limits = limitsPanel(data);
  if (limits) nodes.push(limits);
  liveBody.replaceChildren(...nodes);
  liveBody.classList.toggle("enter", fresh);
  if (view && view.kind === "demo") showDemoBanner(view.url, view.id);
  else hideDemoBanner();
  liveEl.hidden = false;
  document.body.classList.add("has-report");
  syncNote();
  setTitle();
  if (fresh) {
    const diag = data.diagnosis || null;
    if (diag && diag.verdict === "inconclusive") {
      announce(t("reportInconclusive"));
    } else {
      const score = overallScore(data);
      announce(t("reportReady", { score: score == null ? "—" : score }));
    }
    window.scrollTo({ top: 0, behavior: reducedMotion() ? "auto" : "smooth" });
  }
}

function clearReport() {
  report = null;
  view = null;
  liveBody.replaceChildren();
  liveEl.hidden = true;
  hideDemoBanner();
  document.body.classList.remove("has-report");
  syncNote();
  setTitle();
}

// Clear first so a repeated message is read again. A timer, not requestAnimationFrame:
// long audits often finish while the tab is in the background, where frames are paused.
function announce(text) {
  announcer.textContent = "";
  window.clearTimeout(announce.timer);
  announce.timer = window.setTimeout(() => { announcer.textContent = text; }, 60);
}

function firstPage(data) {
  return (data && data.pages && data.pages[0]) || {};
}

function reportUrl(data) {
  const page = firstPage(data);
  return page.final_url || (data && (data.normalized_url || data.input_url)) || "";
}

function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch (error) {
    return "";
  }
}

function overallScore(data) {
  const value = Number(data && data.scores && data.scores.overall);
  if (data == null || data.scores == null || data.scores.overall == null || !Number.isFinite(value)) return null;
  return Math.round(Math.max(0, Math.min(100, value)));
}

function scoreState(score) {
  if (score == null) return "unknown";
  return score >= 90 ? "pass" : score >= 60 ? "warn" : "fail";
}

function ratioState(earned, max, applicable) {
  if (applicable === false || !Number(max)) return "na";
  const ratio = Number(earned) / Number(max);
  if (!Number.isFinite(ratio)) return "na";
  return ratio >= 0.999 ? "pass" : ratio > 0 ? "warn" : "fail";
}

function readinessState(value) {
  if (value === "ready") return "pass";
  if (value === "partial") return "warn";
  if (value === "gaps") return "fail";
  return "unknown";
}

function readinessWord(value) {
  if (value === "ready") return t("ready");
  if (value === "partial") return t("partial");
  if (value === "gaps") return t("gaps");
  if (value === "not_checked") return t("unchecked");
  return t("unknown");
}

function crawlerState(status) {
  if (status === "allowed") return "allowed";
  if (status === "blocked" || status === "disallowed") return "blocked";
  return "unknown";
}

function severityOf(issue) {
  return SEVERITY_ORDER.includes(issue && issue.severity) ? issue.severity : "low";
}

function catLabel(id, fallback) {
  return (COPY[lang].cat && COPY[lang].cat[id]) || fallback || id || "";
}

function purposeLabel(id) {
  return (COPY[lang].purpose && COPY[lang].purpose[id]) || "";
}

function formatNumber(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return Number.isInteger(n) ? String(n) : n.toFixed(1);
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  try {
    return new Intl.DateTimeFormat(lang === "zh" ? "zh-CN" : "en", { dateStyle: "medium", timeStyle: "short" }).format(date);
  } catch (error) {
    return date.toISOString().slice(0, 16).replace("T", " ");
  }
}

function pageUrls(data) {
  if (urlsByReport.has(data)) return urlsByReport.get(data);
  const urls = new Set();
  for (const page of (data && data.pages) || []) {
    if (page.final_url) urls.add(page.final_url);
    if (page.requested_url) urls.add(page.requested_url);
  }
  if (data && data.normalized_url) urls.add(data.normalized_url);
  if (data && data.input_url) urls.add(data.input_url);
  const list = [...urls].sort((a, b) => b.length - a.length);
  urlsByReport.set(data, list);
  return list;
}

// Evidence lines start with "<page url>: ". The URL is already in the summary.
function evidenceText(value, data) {
  let text = String(value == null ? "" : value).trim();
  for (const prefix of pageUrls(data)) {
    if (text.startsWith(prefix + ": ")) {
      text = text.slice(prefix.length + 2);
      break;
    }
  }
  return text;
}

function verdictState(verdict) {
  if (verdict === "ready") return "pass";
  if (verdict === "needs_work") return "warn";
  if (verdict === "blocked") return "fail";
  return "unknown";
}

function verdictLabel(verdict) {
  if (verdict === "ready") return t("verdictReady");
  if (verdict === "needs_work") return t("verdictNeedsWork");
  if (verdict === "blocked") return t("verdictBlocked");
  return t("verdictInconclusive");
}

function summaryPanel(data) {
  const card = el("section", "panel summary span-2");
  card.setAttribute("aria-labelledby", "summary-title");
  const diag = data.diagnosis || null;
  const inconclusive = Boolean(diag && diag.verdict === "inconclusive");
  const score = inconclusive ? null : overallScore(data);
  const gauge = el("div", "summary-gauge");
  gauge.append(ring(score));
  const head = el("div", "summary-head");
  const verdictRow = el("div", "verdict-row");
  if (diag) verdictRow.append(statusPill(verdictState(diag.verdict), diag.label || verdictLabel(diag.verdict)));
  if (view && view.kind !== "live") verdictRow.append(el("span", "tag", t("exampleTag")));
  if (verdictRow.children.length) head.append(verdictRow);
  const url = reportUrl(data);
  const page = firstPage(data);
  const title = String(page.title || "").trim();
  const heading = el("h2", "summary-title", title || hostOf(url) || t("untitled"));
  heading.id = "summary-title";
  head.append(heading);
  if (url) head.append(externalLink(url, "url-line"));
  if (diag && diag.headline) head.append(el("p", "verdict-headline", diag.headline));
  const rest = el("div", "summary-rest");
  if (page.readable && page.is_product === false && !(data.product_page_count > 0)) {
    rest.append(el("p", "info-note", t("notProductNote")));
  }
  if (diag && (diag.verdict === "inconclusive" || diag.verdict === "blocked") && url) {
    const cliCmd = "eyelevel audit " + JSON.stringify(url) + (lang === "zh" ? " --lang zh" : "");
    const retry = el("div", "cli-retry");
    const textBox = el("div", "cli-retry-text");
    textBox.append(el("span", "cli-retry-label", t("cliRetryLabel")), el("code", "", cliCmd));
    const copyCli = pillButton(t("copyCli"), "", "copy");
    copyCli.addEventListener("click", () => copyText(cliCmd, copyCli, "copyCli"));
    retry.append(textBox, copyCli);
    rest.append(retry);
  }
  if (!inconclusive) rest.append(severityCounts(data.issues || []));
  const meta = metaLine(data);
  if (meta) rest.append(meta);
  rest.append(el("p", "caption", t(inconclusive ? "scoreInconclusive" : "scoreCaption")), reportActions(data));
  card.append(gauge, head, rest);
  if (diag && Array.isArray(diag.stages) && diag.stages.length) {
    const wrap = el("div", "summary-stages");
    const stagesList = el("ol", "diag-stages");
    for (const stage of diag.stages) {
      const state = ["pass", "warn", "fail", "unknown"].includes(stage.status) ? stage.status : "unknown";
      const item = el("li", "diag-stage " + state);
      const top = el("div", "diag-stage-head");
      const q = el("span", "diag-stage-q");
      q.append(icon(state), el("span", "", stage.question || stage.id || ""));
      top.append(q, el("span", "diag-stage-s", stage.status_label || t(state)));
      item.append(top);
      if (stage.summary) item.append(el("p", "diag-stage-why", stage.summary));
      stagesList.append(item);
    }
    wrap.append(stagesList);
    card.append(wrap);
  }
  return card;
}

function severityCounts(issues) {
  const list = el("ul", "counts");
  list.setAttribute("aria-label", t("issues"));
  const tally = new Map();
  for (const issue of issues) tally.set(severityOf(issue), (tally.get(severityOf(issue)) || 0) + 1);
  for (const severity of SEVERITY_ORDER) {
    const n = tally.get(severity);
    if (!n) continue;
    const item = el("li", "count");
    item.append(el("span", "badge " + severity, t(severity)), el("span", "count-n", String(n)));
    list.append(item);
  }
  if (!list.children.length) list.append(el("li", "count none", t("noIssues")));
  return list;
}

function metaLine(data) {
  const parts = [];
  const page = firstPage(data);
  const platform = data.platform && data.platform.name;
  if (platform && platform !== "unknown") {
    parts.push(t("platform") + (lang === "zh" ? "：" : ": ") + platform.charAt(0).toUpperCase() + platform.slice(1));
  }
  if (page.status) parts.push(t("httpStatus", { status: page.status }));
  if (data.elapsed_ms != null && Number.isFinite(Number(data.elapsed_ms))) {
    parts.push(t("took", { s: (Number(data.elapsed_ms) / 1000).toFixed(1) }));
  }
  const when = formatDate(data.audited_at);
  if (when) parts.push(when);
  if (!parts.length) return null;
  const line = el("p", "meta");
  parts.forEach((part, index) => {
    if (index) {
      const sep = el("span", "sep", "·");
      sep.setAttribute("aria-hidden", "true");
      line.append(sep);
    }
    line.append(el("span", "", part));
  });
  return line;
}

function reportActions(data) {
  const row = el("div", "actions");
  if (data.markdown) {
    const copy = pillButton(t("copyMd"), "", "copy");
    copy.addEventListener("click", () => copyText(String(data.markdown), copy));
    row.append(copy);
  }
  const download = pillButton(t("downloadJson"), "", "download");
  download.addEventListener("click", () => downloadJson(data));
  row.append(download);
  return row;
}

async function copyText(text, button, restoreKey) {
  let ok = false;
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      ok = true;
    }
  } catch (error) {
    ok = false;
  }
  if (!ok) {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.append(area);
    area.select();
    try { ok = document.execCommand("copy"); } catch (error) { ok = false; }
    area.remove();
    button.focus();
  }
  flash(button, t(ok ? "copied" : "copyFailed"), restoreKey || "copyMd");
}

function flash(button, text, key) {
  setLabel(button, text);
  announce(text);
  window.clearTimeout(button.flashTimer);
  button.flashTimer = window.setTimeout(() => setLabel(button, t(key)), 1800);
}

function downloadJson(data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const href = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = href;
  link.download = reportFileName(data);
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(href), 4000);
}

function reportFileName(data) {
  const host = hostOf(reportUrl(data)).replace(/[^a-z0-9.-]+/gi, "-") || "report";
  const day = String(data.audited_at || "").slice(0, 10) || new Date().toISOString().slice(0, 10);
  return "eyelevel-" + host + "-" + day + ".json";
}

function ring(score) {
  const value = score == null ? 0 : score;
  const radius = 52;
  const circ = 2 * Math.PI * radius;
  const svg = svgEl("svg", {
    class: "gauge " + scoreState(score), viewBox: "0 0 140 140", role: "img",
    "aria-label": score == null ? t("unknown") : t("scoreAria", { score }),
  });
  svg.append(svgEl("circle", { class: "gauge-track", cx: "70", cy: "70", r: String(radius), fill: "none", "stroke-width": "12" }));
  const arc = svgEl("circle", {
    class: "gauge-value", cx: "70", cy: "70", r: String(radius), fill: "none", "stroke-width": "12",
    "stroke-dasharray": circ.toFixed(2), "stroke-dashoffset": (circ * (1 - value / 100)).toFixed(2),
    transform: "rotate(-90 70 70)",
  });
  arc.style.setProperty("--circ", circ.toFixed(2));
  svg.append(arc);
  const number = svgEl("text", { class: "gauge-num", x: "70", y: "74", "text-anchor": "middle" });
  number.textContent = score == null ? "—" : String(score);
  const max = svgEl("text", { class: "gauge-max", x: "70", y: "95", "text-anchor": "middle" });
  max.textContent = "/100";
  svg.append(number, max);
  return svg;
}

function sortIssues(data) {
  return (data.issues || []).slice().sort((a, b) => SEVERITY_ORDER.indexOf(severityOf(a)) - SEVERITY_ORDER.indexOf(severityOf(b)));
}

function structuredFields(data) {
  const category = orderedCategories(data).find((item) => item.id === "structured_data");
  const fields = ((category && category.checks) || []).map((check) => ({ check, state: ratioState(check.earned, check.max_points, check.applicable !== false) }));
  const counted = fields.filter((field) => field.state !== "na");
  fields.sort((a, b) => FIELD_ORDER[a.state] - FIELD_ORDER[b.state]);
  return { category, fields, counted: counted.length, complete: counted.filter((field) => field.state === "pass").length };
}

function tallyList(rows) {
  const tally = { allowed: 0, blocked: 0, unknown: 0 };
  for (const row of rows) tally[row.state] += 1;
  const list = el("ul", "tally");
  for (const state of ["allowed", "blocked", "unknown"]) {
    const item = el("li", "");
    item.append(icon(state), el("strong", "", String(tally[state])), el("span", "", t(state)));
    list.append(item);
  }
  return { list, tally };
}

function issuesPanel(data) {
  const issues = sortIssues(data);
  const card = panel("issues", t("issues"), { count: issues.length ? String(issues.length) : "" });
  if (!issues.length) {
    card.append(el("p", "empty", t("noIssues")));
    return card;
  }
  const list = el("ol", "issue-list");
  const extras = [];
  issues.forEach((issue, index) => {
    const severity = severityOf(issue);
    const item = el("li", "issue");
    const title = el("span", "issue-title", issue.title || issue.id || "");
    if (issue.heuristic) title.append(el("span", "flag", t("heuristic")));
    const details = el("dl", "");
    addDefinition(details, t("why"), issue.why, "");
    addDefinition(details, t("evidence"), evidenceText(issue.evidence, data), "mono");
    addDefinition(details, t("fix"), issue.fix, "fix");
    const parts = [el("span", "badge " + severity, t(severity)), title, el("span", "issue-cat", catLabel(issue.category, issue.category))];
    if (details.children.length) {
      const button = rowButton("issue-row");
      button.append(...parts, chevron());
      const detail = el("div", "row-detail issue-detail");
      detail.append(details);
      disclosure(button, detail, "issue:" + index + ":" + (issue.id || ""));
      item.append(button, detail);
    } else {
      const row = el("div", "row-static issue-row");
      row.append(...parts);
      item.append(row);
    }
    if (index >= ISSUE_PREVIEW) {
      item.hidden = !ui.allIssues;
      extras.push(item);
    }
    list.append(item);
  });
  card.append(list);
  if (extras.length) {
    const more = pillButton(ui.allIssues ? t("showFewer") : t("showAll", { n: issues.length }), "more");
    more.setAttribute("aria-expanded", ui.allIssues ? "true" : "false");
    more.addEventListener("click", () => {
      ui.allIssues = !ui.allIssues;
      for (const item of extras) item.hidden = !ui.allIssues;
      more.setAttribute("aria-expanded", ui.allIssues ? "true" : "false");
      setLabel(more, ui.allIssues ? t("showFewer") : t("showAll", { n: issues.length }));
    });
    card.append(more);
  }
  return card;
}

function addDefinition(list, term, value, className) {
  const text = String(value == null ? "" : value).trim();
  if (!text) return;
  const group = el("div", "");
  group.append(el("dt", "", term), el("dd", className, text));
  list.append(group);
}

function orderedCategories(data) {
  const categories = (data.scores && data.scores.categories) || [];
  const byId = new Map(categories.map((category) => [category.id, category]));
  const ordered = CATEGORY_ORDER.filter((id) => byId.has(id)).map((id) => byId.get(id));
  return ordered.concat(categories.filter((category) => !CATEGORY_ORDER.includes(category.id)));
}

function breakdownPanel(data) {
  const card = panel("breakdown", t("breakdown"));
  const categories = orderedCategories(data);
  if (!categories.length) {
    card.append(el("p", "empty", t("unknown")));
    return card;
  }
  const list = el("ul", "rows");
  for (const category of categories) {
    const raw = Number(category.score);
    const score = category.score == null || !Number.isFinite(raw) ? null : Math.round(raw);
    const state = scoreState(score);
    const item = el("li", "");
    const name = el("span", "row-name");
    name.append(el("span", "row-title", catLabel(category.id, category.label)));
    const sub = el("span", "row-sub");
    if (category.weight != null) sub.append(el("span", "", t("weight", { n: Math.round(Number(category.weight) * 100) })));
    if (category.heuristic) sub.append(el("span", "flag", t("heuristic")));
    if (sub.children.length) name.append(sub);
    const button = rowButton("cat-row");
    button.append(icon(state), name, meter(score == null ? 0 : score, state), el("span", "row-score", score == null ? "—" : String(score)), chevron());
    const detail = el("div", "row-detail cat-detail");
    const checks = el("ul", "checks");
    for (const check of category.checks || []) checks.append(checkRow(check, data));
    detail.append(checks);
    disclosure(button, detail, "cat:" + category.id);
    item.append(button, detail);
    list.append(item);
  }
  card.append(list);
  return card;
}

function checkRow(check, data) {
  const applicable = check.applicable !== false;
  const state = ratioState(check.earned, check.max_points, applicable);
  const row = el("li", "check " + state);
  const points = state === "na" ? t("notApplicable") : formatNumber(check.earned) + "/" + formatNumber(check.max_points);
  row.append(icon(state), el("span", "check-name", check.label || check.id || ""), el("span", "check-pts", points));
  const evidence = evidenceText(check.evidence, data);
  if (evidence) row.append(el("span", "check-ev", evidence));
  return row;
}

function fieldsPanel(data) {
  const card = panel("fields", t("coverage"));
  const { category, fields, counted, complete } = structuredFields(data);
  if (!fields.length) {
    card.append(el("p", "empty", t("unknown")));
    return card;
  }
  const raw = Number(category.score);
  const score = category.score == null || !Number.isFinite(raw) ? null : Math.round(raw);
  const head = el("div", "fields-head");
  const done = el("span", "");
  done.append(el("strong", "", t("fieldsComplete", { n: complete, total: counted })));
  head.append(done);
  if (score != null) head.append(el("span", "mono", t("points", { earned: score, max: 100 })));
  const list = el("ul", "fields");
  for (const field of fields) {
    const chip = el("li", "field " + field.state);
    chip.append(icon(field.state), el("span", "", field.check.label || field.check.id), el("span", "sr", " (" + fieldWord(field.state) + ")"));
    list.append(chip);
  }
  const legend = el("ul", "legend");
  legend.setAttribute("aria-hidden", "true");
  const states = ["pass", "warn", "fail"].concat(fields.some((field) => field.state === "na") ? ["na"] : []);
  for (const state of states) {
    const item = el("li", "");
    item.append(icon(state), el("span", "", fieldWord(state)));
    legend.append(item);
  }
  card.append(head, meter(score == null ? 0 : score, scoreState(score), "big"), list, legend);
  return card;
}

function fieldWord(state) {
  if (state === "pass") return t("complete");
  if (state === "warn") return t("partialField");
  if (state === "fail") return t("missing");
  return t("notApplicable");
}

function orderedVendors(vendors) {
  const known = Object.keys(VENDOR_NAMES);
  const byId = new Map(vendors.map((vendor) => [vendor.id, vendor]));
  return known.filter((id) => byId.has(id)).map((id) => byId.get(id)).concat(vendors.filter((vendor) => !known.includes(vendor.id)));
}

function vendorsPanel(data) {
  const card = panel("vendors", t("vendors"));
  const vendors = orderedVendors(data.vendors || []);
  if (!vendors.length) {
    card.append(el("p", "empty", t("unknown")));
    return card;
  }
  const list = el("ul", "rows");
  for (const vendor of vendors) {
    const crawlers = vendor.crawlers || [];
    const protocols = vendor.protocols || [];
    const item = el("li", "");
    const button = rowButton("vendor-row");
    button.append(el("span", "row-title", VENDOR_NAMES[vendor.id] || vendor.name || vendor.id), crawlerDots(crawlers), statusPill(readinessState(vendor.readiness), readinessWord(vendor.readiness)), chevron());
    const detail = el("div", "row-detail vendor-detail");
    if (vendor.readiness_label) detail.append(el("p", "lead", vendor.readiness_label));
    if (vendor.summary) detail.append(el("p", "", vendor.summary));
    if (crawlers.length) {
      detail.append(subList(t("crawlers"), crawlers.map((crawler) => {
        const state = crawlerState(crawler.status);
        return { state, key: crawler.token, value: [crawler.role, t(state)].filter(Boolean).join(" · ") };
      })));
    }
    if (protocols.length) {
      detail.append(subList(t("specs"), protocols.map((protocol) => ({
        state: readinessState(protocol.result),
        key: protocol.name,
        value: protocol.result_label,
        note: protocol.note,
        plain: true,
      }))));
    }
    const sources = (vendor.sources || []).filter((source) => /^https?:\/\//i.test(String(source)));
    if (sources.length) {
      const block = el("div", "");
      block.append(el("p", "sub-h", t("sources")));
      const links = el("ul", "links");
      for (const source of sources) {
        const entry = el("li", "");
        entry.append(externalLink(source, "", shortUrl(source)));
        links.append(entry);
      }
      block.append(links);
      detail.append(block);
    }
    if (vendor.checked_on) detail.append(el("p", "fine", t("checkedOn", { date: vendor.checked_on })));
    disclosure(button, detail, "vendor:" + vendor.id);
    item.append(button, detail);
    list.append(item);
  }
  card.append(list);
  return card;
}

function crawlerDots(crawlers) {
  const box = el("span", "dots");
  if (!crawlers.length) return box;
  const tally = { allowed: 0, blocked: 0, unknown: 0 };
  for (const crawler of crawlers) {
    const state = crawlerState(crawler.status);
    tally[state] += 1;
    const dot = el("span", "dot " + state + (crawler.affects_readiness === false ? " minor" : ""));
    dot.setAttribute("aria-hidden", "true");
    box.append(dot);
  }
  const words = ["allowed", "blocked", "unknown"].filter((state) => tally[state]).map((state) => tally[state] + " " + t(state));
  box.append(el("span", "sr", t("crawlers") + ": " + words.join(", ")));
  return box;
}

function statusPill(state, word) {
  const pill = el("span", "status " + state);
  pill.append(icon(state), el("span", "", word));
  return pill;
}

function subList(title, rows) {
  const block = el("div", "");
  block.append(el("p", "sub-h", title));
  const list = el("ul", "sub-list");
  for (const row of rows) {
    const item = el("li", "");
    item.append(icon(row.state), el("span", row.plain ? "k plain" : "k", row.key || ""));
    if (row.value) item.append(el("span", "v", row.value));
    if (row.note) item.append(el("span", "v note", row.note));
    list.append(item);
  }
  block.append(list);
  return block;
}

function shortUrl(url) {
  try {
    const parsed = new URL(url);
    const path = parsed.pathname.replace(/\/$/, "");
    return parsed.hostname.replace(/^www\./, "") + (path.length > 28 ? path.slice(0, 27) + "…" : path);
  } catch (error) {
    return url;
  }
}

function crawlersPanel(data) {
  const rows = matrixRows(data);
  const { list: summary, tally } = tallyList(rows);
  const card = panel("crawlers", t("matrix"), { wide: true, aside: rows.length ? summary : null });
  if (!rows.length) {
    card.append(el("p", "empty", t("unknown")));
    return card;
  }
  const robots = data.robots || {};
  if (robots.parseable === false && tally.unknown) {
    const detail = [robots.status ? "HTTP " + robots.status : "", robots.error || ""].filter(Boolean).join(" — ");
    card.append(el("p", "robots-note", t("robotsUnread", { detail: detail || t("unknown") })));
  }
  const grid = el("ul", "crawler-grid");
  for (const row of rows) {
    const item = el("li", "crawler " + row.state + (row.minor ? " minor" : ""));
    item.append(icon(row.state), el("span", "tok", row.token || ""));
    const sub = [row.operator, purposeLabel(row.purpose) || row.role].filter(Boolean).join(" · ");
    if (sub) item.append(el("span", "sub", sub));
    if (row.state === "blocked" && row.rule) item.append(el("code", "rule", row.rule));
    item.append(el("span", "sr", " (" + t(row.state) + ")"));
    grid.append(item);
  }
  card.append(grid);
  if (rows.some((row) => row.minor)) card.append(el("p", "footnote", t("trainingNote")));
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
      return { token: entry.token, operator: entry.operator, purpose: entry.purpose, minor: entry.affects_score === false, state, rule: path && path.rule };
    });
  }
  const rows = [];
  const seen = new Set();
  for (const vendor of data.vendors || []) {
    for (const crawler of vendor.crawlers || []) {
      if (seen.has(crawler.token)) continue;
      seen.add(crawler.token);
      rows.push({ token: crawler.token, operator: VENDOR_NAMES[vendor.id] || vendor.name, role: crawler.role, minor: crawler.affects_readiness === false, state: crawlerState(crawler.status), rule: "" });
    }
  }
  return rows;
}

function probePanel(data) {
  const probe = data.probe;
  const results = (probe && probe.results) || [];
  if (!results.length) return null;
  const card = panel("probe", t("probeTitle"), { wide: true, count: String(results.length) });
  const grid = el("ul", "crawler-grid");
  for (const row of results) {
    const ok = Boolean(row.status && row.status < 400 && !row.challenge && !row.error);
    const state = row.error ? "unknown" : ok ? "allowed" : "blocked";
    const item = el("li", "crawler " + state + (row.affects_score === false ? " minor" : ""));
    item.append(icon(state), el("span", "tok", row.id || ""));
    const sub = [row.operator, purposeLabel(row.purpose)].filter(Boolean).join(" · ");
    if (sub) item.append(el("span", "sub", sub));
    let stat = row.error ? String(row.error) : "HTTP " + row.status;
    if (row.challenge) stat += " · " + t("probeChallenge");
    if (row.elapsed_ms != null) stat += " · " + row.elapsed_ms + " ms";
    item.append(el("span", "probe-stat", stat));
    grid.append(item);
  }
  card.append(grid);
  if (probe.disclaimer) card.append(el("p", "footnote", probe.disclaimer));
  return card;
}

function jsonldPanel(data) {
  const snippet = String(data.suggested_jsonld || "").trim();
  if (!snippet) return null;
  const card = el("section", "panel limits span-2");
  const details = el("details", "");
  const missingProduct = (data.issues || []).some((issue) => issue.id === "structured.product");
  details.open = ui.open.has("jsonld") || (missingProduct && !ui.open.has("jsonld:closed"));
  details.addEventListener("toggle", () => {
    if (details.open) {
      ui.open.add("jsonld");
      ui.open.delete("jsonld:closed");
    } else {
      ui.open.delete("jsonld");
      ui.open.add("jsonld:closed");
    }
  });
  const summary = el("summary", "");
  summary.append(chevron(), el("span", "", t("jsonldTitle")));
  const body = el("div", "jsonld-body");
  const bar = el("div", "jsonld-bar");
  bar.append(el("p", "jsonld-note", t("jsonldNote")));
  const copy = pillButton(t("copyJsonld"), "", "copy");
  copy.addEventListener("click", () => copyText(snippet, copy, "copyJsonld"));
  bar.append(copy);
  const pre = el("pre", "jsonld-code");
  pre.append(el("code", "", snippet));
  body.append(bar, pre);
  details.append(summary, body);
  card.append(details);
  return card;
}

function limitsPanel(data) {
  const lines = (data.limitations || []).map((line) => String(line || "").trim()).filter(Boolean);
  for (const note of data.notes || []) {
    const text = String((note && note.text) || "").trim();
    if (text) lines.push(text);
  }
  if (!lines.length) return null;
  const card = el("section", "panel limits span-2");
  const details = el("details", "");
  details.open = ui.open.has("limits");
  details.addEventListener("toggle", () => {
    if (details.open) ui.open.add("limits");
    else ui.open.delete("limits");
  });
  const summary = el("summary", "");
  summary.append(chevron(), el("span", "", t("limits")));
  const list = el("ul", "");
  for (const line of lines) list.append(el("li", "", line));
  details.append(summary, list);
  card.append(details);
  return card;
}

function panel(key, title, options) {
  const opts = options || {};
  const card = el("section", "panel" + (opts.wide ? " span-2" : ""));
  const head = el("div", "panel-head");
  const heading = el("h2", "", title);
  heading.id = "panel-" + key;
  if (opts.count) heading.append(el("span", "count-pill", opts.count));
  head.append(heading);
  if (opts.aside) head.append(opts.aside);
  card.setAttribute("aria-labelledby", heading.id);
  card.append(head);
  return card;
}

function rowButton(className) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "row-btn " + className;
  return button;
}

function disclosure(button, region, key) {
  const open = ui.open.has(key);
  uidCounter += 1;
  region.id = "d" + uidCounter;
  button.setAttribute("aria-controls", region.id);
  button.setAttribute("aria-expanded", open ? "true" : "false");
  region.hidden = !open;
  button.addEventListener("click", () => {
    const next = button.getAttribute("aria-expanded") !== "true";
    button.setAttribute("aria-expanded", next ? "true" : "false");
    region.hidden = !next;
    if (next) ui.open.add(key);
    else ui.open.delete(key);
  });
}

function pillButton(label, className, glyphName) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "pill small" + (className ? " " + className : "");
  if (glyphName) button.append(glyph(glyphName));
  button.append(el("span", "label", label));
  return button;
}

function setLabel(button, text) {
  const label = button.querySelector(".label");
  if (label) label.textContent = text;
}

function externalLink(url, className, text) {
  if (!/^https?:\/\//i.test(String(url))) return el("span", className, text || url);
  const link = el("a", className, text || url);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function meter(value, state, extra) {
  const bar = el("span", "meter " + state + (extra ? " " + extra : ""));
  bar.setAttribute("aria-hidden", "true");
  const fill = el("span", "");
  fill.style.setProperty("--v", Math.max(0, Math.min(100, Number(value) || 0)) + "%");
  bar.append(fill);
  return bar;
}

function icon(state) {
  const svg = svgEl("svg", { class: "ico " + state, width: "16", height: "16", viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false" });
  const stroke = { fill: "none", stroke: "currentColor", "stroke-linecap": "round", "stroke-linejoin": "round" };
  if (state === "pass" || state === "allowed") svg.append(svgEl("path", { ...stroke, d: "M3 8.5 6.2 12 13 4", "stroke-width": "1.8" }));
  else if (state === "warn") svg.append(svgEl("path", { ...stroke, d: "M8 2.5 14.5 14H1.5Z", "stroke-width": "1.4" }));
  else if (state === "fail" || state === "blocked") svg.append(svgEl("path", { ...stroke, d: "M4 4 12 12 M12 4 4 12", "stroke-width": "1.6" }));
  else svg.append(svgEl("circle", { ...stroke, cx: "8", cy: "8", r: "5.5", "stroke-width": "1.4", "stroke-dasharray": "2 2" }));
  return svg;
}

function chevron() {
  const svg = svgEl("svg", { class: "chev", width: "16", height: "16", viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false" });
  svg.append(svgEl("path", { d: "M4 6l4 4 4-4", fill: "none", stroke: "currentColor", "stroke-width": "1.6", "stroke-linecap": "round", "stroke-linejoin": "round" }));
  return svg;
}

function glyph(name) {
  const svg = svgEl("svg", { width: "14", height: "14", viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false" });
  const stroke = { fill: "none", stroke: "currentColor", "stroke-width": "1.5", "stroke-linecap": "round", "stroke-linejoin": "round" };
  if (name === "copy") {
    svg.append(svgEl("rect", { ...stroke, x: "5.5", y: "5.5", width: "8", height: "8", rx: "1" }), svgEl("path", { ...stroke, d: "M10.5 3.5v-1h-8v8h1" }));
  } else {
    svg.append(svgEl("path", { ...stroke, d: "M8 2.5v8 M4.5 7 8 10.5 11.5 7 M3 13.5h10" }));
  }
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

// Landing page: a preview drawn from a saved run, the weight bar, and the crawler map.
const previewFrame = document.querySelector("#preview-frame");
const previewUrl = document.querySelector("#preview-url");
const previewOpen = document.querySelector("#preview-open");
const previewTabs = [...document.querySelectorAll("[data-preview]")];
const crawlMap = document.querySelector(".crawl-map");
let previewId = SAMPLES[0].id;
let previewReady = false;
let previewTicket = 0;
let linesFrame = 0;

function initLanding() {
  initPreview();
  initWeights();
  initCrawlMap();
  const cta = document.querySelector("#close-cta");
  if (cta) {
    cta.addEventListener("click", (event) => {
      event.preventDefault();
      window.scrollTo({ top: 0, behavior: reducedMotion() ? "auto" : "smooth" });
      urlInput.focus({ preventScroll: true });
    });
  }
}

function initPreview() {
  if (!previewFrame || !previewTabs.length) return;
  const steps = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
  previewTabs.forEach((tab, index) => {
    tab.addEventListener("click", () => selectPreview(tab.dataset.preview));
    tab.addEventListener("keydown", (event) => {
      let next = -1;
      if (event.key in steps) next = (index + steps[event.key] + previewTabs.length) % previewTabs.length;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = previewTabs.length - 1;
      if (next < 0) return;
      event.preventDefault();
      previewTabs[next].focus();
      selectPreview(previewTabs[next].dataset.preview);
    });
    tab.addEventListener("pointerenter", () => fetchSample(tab.dataset.preview, lang).catch(() => {}), { once: true });
  });
  if (previewOpen) previewOpen.addEventListener("click", () => loadSample(previewId));
  const start = () => {
    if (previewReady) return;
    previewReady = true;
    showPreview(false);
  };
  // Load the saved run only when the section is near; it draws still, without motion.
  if ("IntersectionObserver" in window) {
    const watcher = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      watcher.disconnect();
      start();
    }, { rootMargin: "800px 0px" });
    watcher.observe(previewFrame);
  } else {
    start();
  }
}

// Switching examples is the one place the preview animates: on a click, never on scroll.
function selectPreview(id) {
  if (!sampleById(id)) return;
  const changed = id !== previewId;
  previewId = id;
  for (const tab of previewTabs) {
    const on = tab.dataset.preview === id;
    tab.setAttribute("aria-selected", on ? "true" : "false");
    tab.tabIndex = on ? 0 : -1;
    if (on) previewFrame.setAttribute("aria-labelledby", tab.id);
  }
  previewReady = true;
  showPreview(changed);
}

async function showPreview(animate) {
  const ticket = ++previewTicket;
  try {
    const data = await sampleInCurrentLang(previewId);
    if (ticket !== previewTicket) return;
    if (previewUrl) previewUrl.textContent = reportUrl(data).replace(/^https?:\/\//, "");
    previewFrame.classList.toggle("enter", Boolean(animate) && !reducedMotion());
    previewFrame.replaceChildren(...previewNodes(data));
  } catch (error) {
    if (ticket !== previewTicket) return;
    previewFrame.replaceChildren(el("p", "frame-loading", t("errExample")));
  }
}

function previewNodes(data) {
  const main = el("div", "pv-col pv-main");
  const head = el("div", "pv-head");
  const label = el("div", "pv-label");
  const title = String(firstPage(data).title || "").trim() || hostOf(reportUrl(data));
  label.append(el("span", "pv-k", t("previewOverall")), el("strong", "pv-name", title), el("span", "pv-cap", t("scoreCaption")));
  head.append(ring(overallScore(data)), label);
  const bars = el("ul", "pv-bars");
  for (const category of orderedCategories(data)) {
    const raw = Number(category.score);
    const value = category.score == null || !Number.isFinite(raw) ? null : Math.round(raw);
    const state = scoreState(value);
    const row = el("li", "");
    row.append(icon(state), el("span", "pv-cat", catLabel(category.id, category.label)), meter(value || 0, state), el("span", "pv-num", value == null ? "—" : String(value)));
    bars.append(row);
  }
  main.append(head, bars);

  const side = el("div", "pv-col pv-side");
  const issues = sortIssues(data);
  const issuesHead = el("p", "pv-k");
  issuesHead.append(el("span", "", t("issues")), el("span", "count-pill", String(issues.length)));
  const list = el("ol", "pv-issues");
  for (const issue of issues.slice(0, 4)) {
    const severity = severityOf(issue);
    const item = el("li", "");
    const text = el("span", "pv-text");
    text.append(el("span", "pv-title", issue.title || issue.id || ""));
    if (issue.fix) text.append(el("span", "pv-fix", issue.fix));
    item.append(el("span", "badge " + severity, t(severity)), text);
    list.append(item);
  }
  side.append(issuesHead, list);

  const foot = el("div", "pv-foot");
  const chips = el("ul", "pv-fields");
  for (const field of structuredFields(data).fields.slice(0, 6)) {
    const chip = el("li", "field " + field.state);
    chip.append(icon(field.state), el("span", "", field.check.label || field.check.id), el("span", "sr", " (" + fieldWord(field.state) + ")"));
    chips.append(chip);
  }
  foot.append(chips, tallyList(matrixRows(data)).list);
  return [main, side, foot];
}

function initWeights() {
  const nodes = [...document.querySelectorAll(".weights .seg, .cards .card")];
  const light = (cat, on) => {
    for (const node of nodes) if (node.dataset.cat === cat) node.classList.toggle("is-hot", on);
  };
  for (const node of nodes) {
    node.addEventListener("pointerenter", () => light(node.dataset.cat, true));
    node.addEventListener("pointerleave", () => light(node.dataset.cat, false));
  }
}

function initCrawlMap() {
  if (!crawlMap) return;
  if ("ResizeObserver" in window) new ResizeObserver(() => scheduleLines()).observe(crawlMap);
  else window.addEventListener("resize", scheduleLines);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(scheduleLines, () => {});
  // Draw once right away: frames are paused in a background tab, layout is not.
  drawCrawlerLines();
}

function scheduleLines() {
  if (!crawlMap) return;
  window.cancelAnimationFrame(linesFrame);
  linesFrame = window.requestAnimationFrame(drawCrawlerLines);
}

// The wires are measured from the real rows, so they stay attached when tokens wrap
// or the language changes. Below the split breakpoint the SVG is hidden and stays empty.
function drawCrawlerLines() {
  const svg = crawlMap.querySelector(".crawl-lines");
  const gate = crawlMap.querySelector(".gate");
  const list = crawlMap.querySelector(".ops");
  if (!svg || !gate || !list) return;
  if (!crawlMap.offsetWidth || getComputedStyle(svg).display === "none") {
    svg.replaceChildren();
    return;
  }
  const box = crawlMap.getBoundingClientRect();
  const end = gate.getBoundingClientRect();
  const from = list.getBoundingClientRect().right - box.left;
  const tx = end.left - box.left;
  const ty = end.top - box.top + end.height / 2;
  const mid = from + (tx - from) * 0.55;
  svg.setAttribute("viewBox", "0 0 " + Math.round(box.width) + " " + Math.round(box.height));
  const paths = [];
  crawlMap.querySelectorAll(".op").forEach((row, index) => {
    const rect = row.getBoundingClientRect();
    const y = (rect.top - box.top + rect.height / 2).toFixed(1);
    const d = "M" + from.toFixed(1) + " " + y + " C" + mid.toFixed(1) + " " + y + " " + mid.toFixed(1) + " " + ty.toFixed(1) + " " + tx.toFixed(1) + " " + ty.toFixed(1);
    const training = row.dataset.kind === "training";
    paths.push(svgEl("path", { class: training ? "wire training" : "wire", d }));
    if (!training) {
      const pulse = svgEl("path", { class: "pulse", d, pathLength: "100" });
      pulse.style.setProperty("--delay", (index * 0.2).toFixed(2) + "s");
      paths.push(pulse);
    }
  });
  svg.replaceChildren(...paths);
}

function boot() {
  try {
    lang = initialLang();
    for (const button of document.querySelectorAll("[data-set-lang]")) {
      button.addEventListener("click", () => setLang(button.dataset.setLang));
    }
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (busy) return;
      // On touch screens, drop the keyboard so the progress and report are visible.
      if (!finePointer()) urlInput.blur();
      analyze(urlInput.value);
    });
    urlInput.addEventListener("input", () => {
      if (urlInput.getAttribute("aria-invalid") === "true") showLiveError("");
    });
    buildChips();
    applyCopy();
    initLanding();
    // Focusing on load would pop the keyboard open on phones.
    if (finePointer()) urlInput.focus({ preventScroll: true });
  } catch (error) {
    showLiveError(t("errScript"));
  }
}

window.EyeLevelHost = {
  getLang: () => lang,
  apiBase,
  demoMode,
  copyText,
  el,
  svgEl,
  icon,
  pillButton,
  panel,
  announce,
  downloadJson,
};

boot();
