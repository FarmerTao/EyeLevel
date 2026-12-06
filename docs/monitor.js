/* EyeLevel AI Crawler & Exposure Monitor UI */
(function () {
  "use strict";

  const H = window.EyeLevelHost;
  if (!H) return;
  const { el, svgEl, icon, pillButton, panel, downloadJson, announce } = H;

  const SITES_STORAGE_KEY = "eyelevel.monitor.sites.v1";
  const ACTIVE_STORAGE_KEY = "eyelevel.monitor.active.v1";

  const MCOPY = {
    en: {
      pageTitle: "Crawler & Exposure Monitor",
      pageSub: "Real AI crawler visits, official IP verification, WAF blocks & AI clicks.",
      wipBadge: "In development",
      wipNotice: "In development: Crawler Monitor is an early preview and still being improved. Page Audit is ready to use.",
      tabLive: "Live Monitor",
      tabLogs: "Log Check",
      offlineNotice: "Live monitoring needs the EyeLevel API (`eyelevel serve` or configured API).",
      createTitle: "Monitor a store",
      createDesc: "Get a Site ID, ingest key, and read-only dashboard link.",
      domainLabel: "Store domain",
      domainPlaceholder: "shop.example.com",
      nameLabel: "Name (optional)",
      namePlaceholder: "My Shopify Store",
      createBtn: "Create monitor",
      createSampleBtn: "Try 14d sample",
      creating: "Creating…",
      connectTitle: "Open existing monitor",
      connectDesc: "Enter your Site ID and view token or ingest key.",
      siteIdLabel: "Site ID",
      siteIdPlaceholder: "site_xxxxxxxxxxxx",
      tokenLabel: "View token or ingest key",
      tokenPlaceholder: "elv_... or elk_...",
      connectBtn: "Open dashboard",
      savedTitle: "Saved monitors",
      openBtn: "Open",
      removeBtn: "Remove",
      switchSite: "Switch",
      refresh: "Refresh",
      refreshing: "Refreshing…",
      sendTest: "Test visit",
      seedSample: "14d sample",
      clearEvents: "Clear",
      clearConfirm: "Delete all recorded events for this site?",
      readOnlyTag: "Read-only",
      ownerTag: "Owner",
      daysLabel: "{d}d",
      kpiCrawls: "AI crawls",
      kpiCrawlsSub: "{verified} IP · {signed} signed · {ua} UA · {spoofed} spoof",
      kpiBlocked: "Blocked",
      kpiBlockedSub: "401 / 403 / 429 / 5xx",
      kpiExposed: "Exposed pages",
      kpiExposedSub: "{products} product pages",
      kpiReferrals: "AI clicks",
      kpiReferralsSub: "From AI answers",
      kpiSpoofed: "Spoofed UA",
      kpiSpoofedSub: "Outside official IP ranges",
      trendTitle: "Daily crawls & AI clicks",
      trendSub: "Last {d}d (UTC)",
      tipHint: "Hover a bar for daily breakdown",
      verifyMixTitle: "Verification mix",
      opShareTitle: "Crawls by operator",
      opEmpty: "No operator traffic yet.",
      legVerified: "Verified IP",
      legOther: "UA-only / signed",
      legBlocked: "Blocked",
      legReferral: "AI clicks",
      botsTitle: "AI crawlers",
      botsEmpty: "No AI visits yet. Deploy a snippet below, import a log, or click Test visit.",
      colBot: "Crawler",
      colOperator: "Operator",
      colPurpose: "Purpose",
      colHits: "Hits",
      colVerified: "Verified",
      colSpoofed: "Spoofed",
      colUaSigned: "UA / Signed",
      colBlocked: "Blocked",
      colPages: "URLs",
      colLastSeen: "Last seen",
      pagesTitle: "Top exposed pages",
      pagesEmpty: "No exposed pages yet.",
      colPath: "Path",
      colCrawls: "Crawls",
      colReferrals: "AI clicks",
      colBots: "Crawlers",
      productTag: "Product",
      referralsTitle: "AI referral clicks",
      referralsEmpty: "No AI clicks yet. Add Cloudflare Worker or Shopify Pixel below.",
      refMeta: "{urls} pages · {prods} products",
      alertsTitle: "Blocked crawler alerts",
      alertsEmpty: "No blocked AI crawlers (401/403/429/5xx) detected.",
      alertHits: "{hits} hits ({verified} verified)",
      recentTitle: "Recent activity",
      recentEmpty: "Waiting for incoming events…",
      colTime: "Time (UTC)",
      colEvent: "Identity",
      colStatus: "HTTP",
      colIp: "Source IP",
      setupTitle: "Connect your store",
      setupHint: "Secrets stay in localStorage; server stores hashes only.",
      credSiteId: "Site ID",
      credIngestKey: "Ingest key (write)",
      credShareLink: "Read-only share link",
      copy: "Copy",
      copied: "Copied",
      copyFailed: "Copy failed",
      snipWorker: "Cloudflare Worker",
      snipShopify: "Shopify Pixel",
      snipLogCurl: "Log Push",
      snipTestCurl: "Test cURL",
      capServer: "Server crawlers",
      capIp: "IP verified",
      capRef: "AI clicks",
      capZero: "0ms latency",
      capBrowserOnly: "Browser clicks only",
      capOffline: "Nginx / Cloudflare logs",
      capQuickTest: "1-line smoke test",
      importTitle: "Import access log",
      importPlaceholder: "Paste Nginx Combined or Cloudflare Logpush JSON lines…",
      importBtn: "Import log",
      importing: "Importing…",
      importDone: "Imported {accepted} AI events ({crawlers} crawlers, {signed} signed, {refs} clicks; {ignored} ignored).",
      testSent: "Sent 1 OAI-SearchBot test event ({accepted} accepted).",
      sampleLoaded: "Loaded 14-day sample ({accepted} events).",
      clearedMsg: "Cleared {deleted} events.",
      errDomain: "Enter a valid domain, e.g. shop.example.com.",
      errConnect: "Enter Site ID and token / ingest key.",
      errApi: "Request failed: {msg}",
      logsTitle: "Instant access-log analyzer",
      logsDesc: "Upload or paste Nginx / Cloudflare logs for IP verification & exposure stats.",
      logsPlaceholder: "Paste Nginx Combined or Cloudflare Logpush JSON lines…",
      logsAnalyze: "Analyze log",
      logsAnalyzing: "Analyzing…",
      logsSample: "Load sample log",
      logsLines: "Parsed {parsed}/{read} lines (skipped {skipped})",
      ipListsTitle: "Official IP lists checked",
      copyMd: "Copy Markdown",
      downloadJson: "Download JSON",
      verdict: {
        verified: "Verified IP",
        spoofed: "Spoofed",
        ua_only: "UA only",
        range_match_unverified: "Range match",
        signed_agent: "Signed-Agent",
        referral: "AI click",
      },
      purpose: {
        search_index: "Search",
        user_triggered_fetch: "User fetch",
        training: "Training",
        agent_browser: "Agent",
        ads: "Ads",
        referral: "Referral",
        unknown: "Other",
      },
    },
    zh: {
      pageTitle: "AI 爬虫与曝光监控",
      pageSub: "真实 AI 爬虫来访、官方 IP 核验、WAF 拦截告警与 AI 引流点击。",
      wipBadge: "开发中",
      wipNotice: "开发中：爬虫监控目前为早期预览版，功能仍在持续完善中；「页面诊断」功能已可正常使用。",
      tabLive: "实时看板",
      tabLogs: "日志分析",
      offlineNotice: "实时监控需要后端服务（运行 `eyelevel serve` 或配置 API）。",
      createTitle: "新建站点监控",
      createDesc: "生成站点 ID、采集密钥与只读分享链接。",
      domainLabel: "店铺域名",
      domainPlaceholder: "shop.example.com",
      nameLabel: "名称（选填）",
      namePlaceholder: "我的 Shopify 店铺",
      createBtn: "创建监控",
      createSampleBtn: "14 天示例体验",
      creating: "创建中…",
      connectTitle: "打开已有监控",
      connectDesc: "输入站点 ID 及只读令牌或采集密钥。",
      siteIdLabel: "站点 ID",
      siteIdPlaceholder: "site_xxxxxxxxxxxx",
      tokenLabel: "令牌或密钥",
      tokenPlaceholder: "elv_... 或 elk_...",
      connectBtn: "打开看板",
      savedTitle: "已保存的站点",
      openBtn: "打开",
      removeBtn: "移除",
      switchSite: "切换",
      refresh: "刷新",
      refreshing: "刷新中…",
      sendTest: "发测试访问",
      seedSample: "填充示例",
      clearEvents: "清空",
      clearConfirm: "确定要清空该站点的全部监控记录吗？",
      readOnlyTag: "只读",
      ownerTag: "可写",
      daysLabel: "近 {d} 天",
      kpiCrawls: "AI 爬虫抓取",
      kpiCrawlsSub: "官方IP {verified} · 签名 {signed} · 仅UA {ua} · 伪造 {spoofed}",
      kpiBlocked: "被拦截",
      kpiBlockedSub: "401 / 403 / 429 / 5xx",
      kpiExposed: "曝光页面",
      kpiExposedSub: "含 {products} 个商品页",
      kpiReferrals: "AI 引流点击",
      kpiReferralsSub: "来自 AI 回答跳转",
      kpiSpoofed: "疑似伪造 UA",
      kpiSpoofedSub: "IP 不在官方地址段",
      trendTitle: "每日抓取与 AI 点击趋势",
      trendSub: "近 {d} 天 (UTC)",
      tipHint: "悬停柱条查看当日明细",
      verifyMixTitle: "核验结构",
      opShareTitle: "运营商抓取占比",
      opEmpty: "暂无运营商访问记录。",
      legVerified: "官方 IP 核实",
      legOther: "仅 UA / 签名",
      legBlocked: "被拦截",
      legReferral: "AI 点击",
      botsTitle: "来访 AI 爬虫",
      botsEmpty: "暂无来访记录。部署下方代码、导入日志或点击「发测试访问」。",
      colBot: "爬虫",
      colOperator: "运营商",
      colPurpose: "用途",
      colHits: "命中",
      colVerified: "已核实",
      colSpoofed: "伪造",
      colUaSigned: "UA/签名",
      colBlocked: "拦截",
      colPages: "页面数",
      colLastSeen: "最近来访",
      pagesTitle: "高频曝光页面",
      pagesEmpty: "暂无页面曝光记录。",
      colPath: "页面路径",
      colCrawls: "抓取",
      colReferrals: "AI 点击",
      colBots: "来访爬虫",
      productTag: "商品页",
      referralsTitle: "AI 平台引流点击",
      referralsEmpty: "暂无 AI 引流记录。接入 Cloudflare Worker 或 Shopify Pixel 即可采集。",
      refMeta: "{urls} 个页面 · {prods} 个商品页",
      alertsTitle: "爬虫拦截告警",
      alertsEmpty: "未检测到 AI 爬虫被 401/403/429/5xx 拦截。",
      alertHits: "被拦 {hits} 次（官方 IP {verified}）",
      recentTitle: "最近活动",
      recentEmpty: "等待事件接入…",
      colTime: "时间 (UTC)",
      colEvent: "身份 / 来源",
      colStatus: "状态",
      colIp: "来源 IP",
      setupTitle: "接入站点",
      setupHint: "密钥明文仅存本地 localStorage，服务端只保存哈希。",
      credSiteId: "站点 ID",
      credIngestKey: "采集密钥（只写）",
      credShareLink: "只读分享链接",
      copy: "复制",
      copied: "已复制",
      copyFailed: "复制失败",
      snipWorker: "Cloudflare Worker",
      snipShopify: "Shopify 像素",
      snipLogCurl: "日志推送",
      snipTestCurl: "测试命令",
      capServer: "服务端爬虫",
      capIp: "官方 IP 核验",
      capRef: "AI 引流点击",
      capZero: "访客 0 延迟",
      capBrowserOnly: "仅浏览器端引流",
      capOffline: "Nginx / Cloudflare 日志",
      capQuickTest: "一键连通性测试",
      importTitle: "导入访问日志",
      importPlaceholder: "粘贴 Nginx Combined 或 Cloudflare Logpush JSON 日志…",
      importBtn: "导入日志",
      importing: "导入中…",
      importDone: "已导入 {accepted} 条 AI 事件（爬虫 {crawlers}、签名 {signed}、点击 {refs}；忽略 {ignored} 条）。",
      testSent: "已发送 1 条 OAI-SearchBot 测试记录（入库 {accepted}）。",
      sampleLoaded: "已加载 14 天示例数据（{accepted} 条）。",
      clearedMsg: "已清空 {deleted} 条事件。",
      errDomain: "请输入有效域名，如 shop.example.com。",
      errConnect: "请输入站点 ID 和令牌/密钥。",
      errApi: "请求失败：{msg}",
      logsTitle: "离线访问日志分析",
      logsDesc: "上传或粘贴 Nginx / Cloudflare 日志，自动核验官方 IP 与商品曝光。",
      logsPlaceholder: "粘贴 Nginx Combined 或 Cloudflare Logpush JSON 日志…",
      logsAnalyze: "分析日志",
      logsAnalyzing: "分析中…",
      logsSample: "加载示例日志",
      logsLines: "已解析 {parsed}/{read} 行（跳过 {skipped} 行）",
      ipListsTitle: "已核验的官方 IP 清单",
      copyMd: "复制 Markdown",
      downloadJson: "下载 JSON",
      verdict: {
        verified: "IP 核实",
        spoofed: "疑似伪造",
        ua_only: "仅 UA",
        range_match_unverified: "段匹配",
        signed_agent: "签名代理",
        referral: "AI 引流",
      },
      purpose: {
        search_index: "搜索",
        user_triggered_fetch: "用户抓取",
        training: "训练",
        agent_browser: "代理",
        ads: "广告",
        referral: "引流",
        unknown: "其他",
      },
    },
  };

  const SAMPLE_LOG_TEXT = [
    '104.210.140.130 - - [04/Dec/2026:08:12:10 +0000] "GET /products/titanium-magsafe-case HTTP/1.1" 200 45210 "-" "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot"',
    '104.210.140.130 - - [04/Dec/2026:08:12:14 +0000] "GET /products/usb-c-gan-charger-65w HTTP/1.1" 200 39820 "-" "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot"',
    '198.51.100.44 - - [04/Dec/2026:09:04:01 +0000] "GET /products/titanium-magsafe-case HTTP/1.1" 403 1842 "-" "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot"',
    '66.249.66.1 - - [04/Dec/2026:10:21:19 +0000] "GET /products/magnetic-wallet-stand HTTP/1.1" 200 41200 "-" "Mozilla/5.0 (compatible; Storebot-Google/1.0)"',
    '44.208.221.197 - - [04/Dec/2026:11:15:33 +0000] "GET /products/magnetic-wallet-stand HTTP/1.1" 403 2011 "-" "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)"',
    '203.0.113.77 - - [04/Dec/2026:12:30:00 +0000] "GET /products/titanium-magsafe-case HTTP/1.1" 200 44100 "-" "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://anthropic.com)"',
    '{"ClientIP":"198.51.100.88","ClientRequestURI":"/products/titanium-magsafe-case?utm_source=chatgpt.com","EdgeResponseStatus":200,"ClientRequestReferer":"https://chatgpt.com/","ClientRequestUserAgent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/135.0.0.0","EdgeStartTimestamp":"2026-12-04T13:10:05Z"}',
    '{"ClientIP":"198.51.100.91","ClientRequestURI":"/products/usb-c-gan-charger-65w","EdgeResponseStatus":200,"ClientRequestReferer":"https://www.perplexity.ai/","ClientRequestUserAgent":"Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)","EdgeStartTimestamp":"2026-12-04T14:22:41Z"}',
    '{"ClientIP":"192.0.2.55","ClientRequestURI":"/products/magnetic-wallet-stand","EdgeResponseStatus":200,"ClientRequestUserAgent":"Mozilla/5.0 (X11; Linux x86_64) Chrome/135.0.0.0","signature_agent":"\\"https://chatgpt.com\\"","EdgeStartTimestamp":"2026-12-04T15:02:11Z"}',
  ].join("\n");

  const monitorRoot = document.querySelector("#monitor-root");
  const monitorSection = document.querySelector("#monitor-view");
  const modeButtons = [...document.querySelectorAll("[data-mode]")];
  const brandHome = document.querySelector("#brand-home");

  const state = {
    mode: "audit", // "audit" | "monitor"
    tab: "live", // "live" | "logs"
    windowDays: 14,
    activeSite: null, // { site_id, name, domain, ingest_key?, view_token?, snippets? }
    prefillDomain: "",
    summary: null,
    loading: false,
    busyAction: "",
    notice: null, // { kind: "ok" | "err" | "info", text: string }
    snippetTab: "cloudflare_worker",
    logText: "",
    logBusy: false,
    logError: "",
    logReport: null,
  };

  function mt(key, vars) {
    const lang = H.getLang();
    const table = MCOPY[lang] || MCOPY.en;
    let val = key.split(".").reduce((acc, part) => (acc == null ? undefined : acc[part]), table);
    if (val == null) val = key.split(".").reduce((acc, part) => (acc == null ? undefined : acc[part]), MCOPY.en);
    if (val == null) return key;
    if (vars && typeof val === "string") {
      val = val.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
    }
    return val;
  }

  function loadSavedSites() {
    try {
      const raw = localStorage.getItem(SITES_STORAGE_KEY);
      const list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list : [];
    } catch (e) {
      return [];
    }
  }

  function saveSiteRecord(rec) {
    try {
      const list = loadSavedSites().filter((item) => item && item.site_id !== rec.site_id);
      list.unshift(rec);
      localStorage.setItem(SITES_STORAGE_KEY, JSON.stringify(list.slice(0, 12)));
      localStorage.setItem(ACTIVE_STORAGE_KEY, rec.site_id);
    } catch (e) {
      // ignore private storage restrictions
    }
  }

  function removeSiteRecord(siteId) {
    try {
      const list = loadSavedSites().filter((item) => item && item.site_id !== siteId);
      localStorage.setItem(SITES_STORAGE_KEY, JSON.stringify(list));
      if (localStorage.getItem(ACTIVE_STORAGE_KEY) === siteId) localStorage.removeItem(ACTIVE_STORAGE_KEY);
    } catch (e) {
      // ignore
    }
  }

  function apiEndpoint(path) {
    const base = H.apiBase();
    if (base === null) return null;
    return base + path;
  }

  async function apiJson(path, options) {
    const url = apiEndpoint(path);
    if (!url) throw new Error(mt("offlineNotice"));
    const response = await fetch(url, options || {});
    let payload = null;
    try {
      payload = await response.json();
    } catch (e) {
      payload = null;
    }
    if (!response.ok) {
      const msg = (payload && typeof payload.detail === "string" && payload.detail) || "HTTP " + response.status;
      throw new Error(msg);
    }
    return payload;
  }

  function copySimple(text, button) {
    const original = button.querySelector(".label") ? button.querySelector(".label").textContent : button.textContent;
    const setBtn = (lbl) => {
      const span = button.querySelector(".label");
      if (span) span.textContent = lbl;
      else button.textContent = lbl;
    };
    const done = (ok) => {
      setBtn(mt(ok ? "copied" : "copyFailed"));
      announce(mt(ok ? "copied" : "copyFailed"));
      window.clearTimeout(button._copyTimer);
      button._copyTimer = window.setTimeout(() => setBtn(original), 1600);
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(() => done(true), () => fallbackCopy(text, done));
    } else {
      fallbackCopy(text, done);
    }
  }

  function fallbackCopy(text, cb) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.append(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    ta.remove();
    cb(ok);
  }

  function setMode(next, opts) {
    const target = next === "monitor" ? "monitor" : "audit";
    state.mode = target;
    document.body.classList.toggle("mode-monitor", target === "monitor");
    if (monitorSection) monitorSection.hidden = target !== "monitor";
    for (const btn of modeButtons) {
      btn.setAttribute("aria-selected", btn.dataset.mode === target ? "true" : "false");
    }
    if (!opts || opts.updateHash !== false) {
      try {
        const url = new URL(location.href);
        if (target === "monitor") {
          if (!url.hash.startsWith("#monitor")) url.hash = "#monitor";
        } else if (url.hash.startsWith("#monitor")) {
          url.hash = "";
        }
        history.replaceState(null, "", url.pathname + url.search + url.hash);
      } catch (e) {
        // ignore
      }
    }
    if (target === "monitor") {
      renderMonitor();
      if (state.activeSite && !state.summary && !state.loading) {
        fetchSummary();
      }
    }
  }

  function parseHash() {
    const raw = String(location.hash || "");
    if (!raw.startsWith("#monitor")) return null;
    const qIndex = raw.indexOf("?");
    const params = qIndex >= 0 ? new URLSearchParams(raw.slice(qIndex + 1)) : new URLSearchParams();
    return {
      site: params.get("site") || "",
      token: params.get("token") || "",
      tab: params.get("tab") || "",
    };
  }

  async function fetchSummary() {
    if (!state.activeSite) return;
    const token = state.activeSite.ingest_key || state.activeSite.view_token || "";
    if (!token) return;
    state.loading = true;
    renderMonitor();
    try {
      const data = await apiJson(
        "/api/monitor/sites/" + encodeURIComponent(state.activeSite.site_id) + "/summary?days=" + state.windowDays + "&lang=" + H.getLang(),
        {
          headers: state.activeSite.ingest_key
            ? { "X-EyeLevel-Key": state.activeSite.ingest_key }
            : { "X-EyeLevel-View-Token": token },
        }
      );
      state.summary = data;
      if (data.site) {
        state.activeSite.name = data.site.name;
        state.activeSite.domain = data.site.domain;
      }
      if (data.snippets) state.activeSite.snippets = data.snippets;
      if (state.activeSite.ingest_key || state.activeSite.view_token) saveSiteRecord(state.activeSite);
      state.notice = null;
    } catch (err) {
      state.notice = { kind: "err", text: mt("errApi", { msg: err.message }) };
    } finally {
      state.loading = false;
      renderMonitor();
    }
  }

  async function createSite(domain, name, seedSample) {
    const clean = String(domain || "").trim();
    if (!clean) {
      state.notice = { kind: "err", text: mt("errDomain") };
      renderMonitor();
      return;
    }
    state.busyAction = "create";
    state.notice = null;
    renderMonitor();
    try {
      const created = await apiJson("/api/monitor/sites", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ domain: clean, name: String(name || "").trim(), seed_sample: Boolean(seedSample), lang: H.getLang() }),
      });
      state.activeSite = {
        site_id: created.site_id,
        name: created.name,
        domain: created.domain,
        ingest_key: created.ingest_key,
        view_token: created.view_token,
        snippets: created.snippets,
      };
      saveSiteRecord(state.activeSite);
      state.summary = null;
      await fetchSummary();
    } catch (err) {
      state.notice = { kind: "err", text: mt("errApi", { msg: err.message }) };
    } finally {
      state.busyAction = "";
      renderMonitor();
    }
  }

  async function connectExisting(siteId, token) {
    const sid = String(siteId || "").trim();
    const tok = String(token || "").trim();
    if (!sid || !tok) {
      state.notice = { kind: "err", text: mt("errConnect") };
      renderMonitor();
      return;
    }
    state.activeSite = {
      site_id: sid,
      name: sid,
      domain: "",
      ingest_key: tok.startsWith("elk_") ? tok : "",
      view_token: tok.startsWith("elk_") ? "" : tok,
    };
    state.summary = null;
    await fetchSummary();
  }

  async function sendTestEvent() {
    if (!state.activeSite || !state.activeSite.ingest_key) return;
    state.busyAction = "test";
    state.notice = null;
    renderMonitor();
    try {
      const domain = state.activeSite.domain || "shop.example.com";
      const res = await apiJson("/api/monitor/ingest", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-EyeLevel-Key": state.activeSite.ingest_key,
        },
        body: JSON.stringify({
          ts: new Date().toISOString(),
          ip: "104.210.140.130",
          url: "https://" + domain + "/products/eyelevel-test-item",
          status: 200,
          ua: "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
        }),
      });
      await fetchSummary();
      state.notice = { kind: "ok", text: mt("testSent", { accepted: res.accepted || 0 }) };
    } catch (err) {
      state.notice = { kind: "err", text: mt("errApi", { msg: err.message }) };
    } finally {
      state.busyAction = "";
      renderMonitor();
    }
  }

  async function seedSampleData() {
    if (!state.activeSite || !state.activeSite.ingest_key) return;
    state.busyAction = "sample";
    state.notice = null;
    renderMonitor();
    try {
      const res = await apiJson(
        "/api/monitor/sites/" + encodeURIComponent(state.activeSite.site_id) + "/sample?lang=" + H.getLang(),
        { method: "POST", headers: { "X-EyeLevel-Key": state.activeSite.ingest_key } }
      );
      await fetchSummary();
      state.notice = { kind: "ok", text: mt("sampleLoaded", { accepted: res.accepted || 0 }) };
    } catch (err) {
      state.notice = { kind: "err", text: mt("errApi", { msg: err.message }) };
    } finally {
      state.busyAction = "";
      renderMonitor();
    }
  }

  async function clearSiteEvents() {
    if (!state.activeSite || !state.activeSite.ingest_key) return;
    if (!window.confirm(mt("clearConfirm"))) return;
    state.busyAction = "clear";
    state.notice = null;
    renderMonitor();
    try {
      const res = await apiJson(
        "/api/monitor/sites/" + encodeURIComponent(state.activeSite.site_id) + "/events?lang=" + H.getLang(),
        { method: "DELETE", headers: { "X-EyeLevel-Key": state.activeSite.ingest_key } }
      );
      await fetchSummary();
      state.notice = { kind: "ok", text: mt("clearedMsg", { deleted: res.deleted || 0 }) };
    } catch (err) {
      state.notice = { kind: "err", text: mt("errApi", { msg: err.message }) };
    } finally {
      state.busyAction = "";
      renderMonitor();
    }
  }

  async function importLogToSite(text, file) {
    if (!state.activeSite || !state.activeSite.ingest_key) return;
    state.busyAction = "import";
    state.notice = null;
    renderMonitor();
    try {
      let opts;
      if (file) {
        const fd = new FormData();
        fd.append("file", file);
        opts = { method: "POST", headers: { "X-EyeLevel-Key": state.activeSite.ingest_key }, body: fd };
      } else {
        opts = {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-EyeLevel-Key": state.activeSite.ingest_key },
          body: JSON.stringify({ text: String(text || "") }),
        };
      }
      const res = await apiJson(
        "/api/monitor/sites/" + encodeURIComponent(state.activeSite.site_id) + "/import-log?lang=" + H.getLang(),
        opts
      );
      await fetchSummary();
      state.notice = {
        kind: "ok",
        text: mt("importDone", {
          accepted: res.accepted || 0,
          crawlers: res.crawler_events || 0,
          signed: res.signed_agent_events || 0,
          refs: res.referral_events || 0,
          ignored: res.ignored || 0,
        }),
      };
    } catch (err) {
      state.notice = { kind: "err", text: mt("errApi", { msg: err.message }) };
    } finally {
      state.busyAction = "";
      renderMonitor();
    }
  }

  async function analyzeQuickLog(text, file) {
    state.logBusy = true;
    state.logError = "";
    renderMonitor();
    try {
      let data;
      if (file) {
        const fd = new FormData();
        fd.append("file", file);
        data = await apiJson("/api/logs?lang=" + H.getLang(), { method: "POST", body: fd });
      } else {
        data = await apiJson("/api/logs/text", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: String(text || ""), lang: H.getLang() }),
        });
      }
      state.logReport = data;
    } catch (err) {
      state.logError = mt("errApi", { msg: err.message });
    } finally {
      state.logBusy = false;
      renderMonitor();
    }
  }

  function formatShortTime(iso) {
    if (!iso) return "—";
    const s = String(iso);
    return s.length >= 16 ? s.slice(5, 16).replace("T", " ") : s;
  }

  function kpiCard(label, val, sub, tone) {
    const card = el("div", "mon-kpi" + (tone ? " " + tone : ""));
    card.append(
      el("span", "mon-kpi-label", label),
      el("strong", "mon-kpi-val", String(val == null ? 0 : val)),
      el("span", "mon-kpi-sub", sub || "")
    );
    return card;
  }

  function renderTimelineChart(timeline) {
    const wrap = el("div", "mon-chart-wrap");
    const days = timeline || [];
    if (!days.length) {
      wrap.append(el("p", "empty", mt("botsEmpty")));
      return wrap;
    }
    const width = 920;
    const height = 186;
    const padL = 36;
    const padR = 12;
    const padT = 14;
    const padB = 28;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;

    let maxVal = 1;
    for (const d of days) {
      const m = Math.max(d.crawler_hits || 0, d.ai_referrals || 0);
      if (m > maxVal) maxVal = m;
    }

    const svg = svgEl("svg", {
      class: "mon-chart-svg",
      viewBox: "0 0 " + width + " " + height,
      role: "img",
      "aria-label": mt("trendTitle"),
    });

    // 3 horizontal gridlines
    for (let i = 0; i <= 2; i += 1) {
      const ratio = i / 2;
      const y = (padT + plotH * (1 - ratio)).toFixed(1);
      const tickVal = Math.round(maxVal * ratio);
      svg.append(svgEl("line", { class: "mon-chart-grid", x1: padL, x2: width - padR, y1: y, y2: y }));
      const txt = svgEl("text", { class: "mon-chart-axis", x: padL - 6, y: Number(y) + 4, "text-anchor": "end" });
      txt.textContent = String(tickVal);
      svg.append(txt);
    }

    const slotW = plotW / days.length;
    const pairW = Math.min(28, Math.max(6, slotW * 0.72));
    const crawlW = Math.max(3, pairW * 0.62);
    const refW = Math.max(2, pairW * 0.32);
    const labelEvery = days.length > 20 ? 5 : days.length > 10 ? 2 : 1;

    const tip = el("div", "mon-chart-tip", mt("tipHint"));
    const updateTip = (d) => {
      if (!d) {
        tip.textContent = mt("tipHint");
        return;
      }
      tip.replaceChildren(
        el("b", "", d.day),
        el("span", "t-good", mt("legVerified") + " " + (d.verified_hits || 0)),
        el("span", "", mt("colCrawls") + " " + (d.crawler_hits || 0)),
        el("span", "t-fail", mt("legBlocked") + " " + (d.blocked_hits || 0)),
        el("span", "t-ref", mt("legReferral") + " " + (d.ai_referrals || 0))
      );
    };

    days.forEach((d, idx) => {
      const cx = padL + idx * slotW + slotW / 2;
      const xCrawl = cx - pairW / 2;
      const xRef = xCrawl + crawlW + 1.5;

      const blocked = d.blocked_hits || 0;
      const totalC = d.crawler_hits || 0;
      const verified = Math.min(d.verified_hits || 0, Math.max(0, totalC - blocked));
      const other = Math.max(0, totalC - verified - blocked);
      const refs = d.ai_referrals || 0;

      const g = svgEl("g", { class: "mon-chart-col", tabindex: "0" });
      g.append(svgEl("rect", { class: "mon-chart-hover", x: (padL + idx * slotW).toFixed(1), y: String(padT), width: slotW.toFixed(1), height: String(plotH), rx: "2" }));
      g.addEventListener("pointerenter", () => updateTip(d));
      g.addEventListener("focus", () => updateTip(d));
      g.addEventListener("click", () => updateTip(d));
      const titleNode = svgEl("title", {});
      titleNode.textContent =
        d.day +
        " | Crawls: " +
        totalC +
        " (verified " +
        (d.verified_hits || 0) +
        ", blocked " +
        blocked +
        ") | AI clicks: " +
        refs;
      g.append(titleNode);

      let curY = padT + plotH;
      const addSeg = (count, cls) => {
        if (count <= 0) return;
        const h = Math.max(2, (count / maxVal) * plotH);
        curY -= h;
        g.append(svgEl("rect", { class: cls, x: xCrawl.toFixed(1), y: curY.toFixed(1), width: crawlW.toFixed(1), height: h.toFixed(1), rx: "1" }));
      };
      addSeg(verified, "mon-chart-bar-ok");
      addSeg(other, "mon-chart-bar-other");
      addSeg(blocked, "mon-chart-bar-fail");

      if (refs > 0) {
        const rh = Math.max(2, (refs / maxVal) * plotH);
        const ry = padT + plotH - rh;
        g.append(svgEl("rect", { class: "mon-chart-bar-ref", x: xRef.toFixed(1), y: ry.toFixed(1), width: refW.toFixed(1), height: rh.toFixed(1), rx: "1" }));
      }
      svg.append(g);

      if (idx % labelEvery === 0 || idx === days.length - 1) {
        const lbl = svgEl("text", { class: "mon-chart-axis", x: cx.toFixed(1), y: height - 8, "text-anchor": "middle" });
        lbl.textContent = String(d.day || "").slice(5);
        svg.append(lbl);
      }
    });
    svg.addEventListener("pointerleave", () => updateTip(null));

    const legend = el("ul", "mon-legend");
    [
      ["good", mt("legVerified")],
      ["other", mt("legOther")],
      ["fail", mt("legBlocked")],
      ["ref", mt("legReferral")],
    ].forEach(([cls, text]) => {
      const li = el("li", "");
      li.append(el("span", "mon-swatch " + cls), el("span", "", text));
      legend.append(li);
    });

    wrap.append(tip, svg, legend);
    return wrap;
  }

  function renderVisualSplit(totals, byOperator) {
    const grid = el("div", "mon-grid-2");

    // Left: Verification mix stacked bar
    const mixCard = panel("mon-mix", mt("verifyMixTitle"));
    const v = totals.verified_hits || 0;
    const sg = totals.signed_agent_hits || 0;
    const ua = (totals.ua_only_hits || 0) + (totals.range_match_unverified || 0);
    const sp = totals.spoofed_hits || 0;
    const total = v + sg + ua + sp;
    if (!total) {
      mixCard.append(el("p", "empty", mt("botsEmpty")));
    } else {
      const bar = el("div", "mon-dist-bar");
      [
        [v, "good"],
        [sg, "accent"],
        [ua, "other"],
        [sp, "warn"],
      ].forEach(([count, cls]) => {
        if (!count) return;
        const seg = el("span", "mon-dist-seg " + cls);
        seg.style.setProperty("--v", String(count));
        bar.append(seg);
      });
      const chips = el("div", "mon-chips");
      chips.style.marginTop = "12px";
      const addPct = (label, count, cls) => {
        if (!count) return;
        const pct = Math.round((count / total) * 100);
        chips.append(el("span", "mon-chip " + cls, label + " " + count + " (" + pct + "%)"));
      };
      addPct(mt("verdict.verified"), v, "good");
      addPct(mt("verdict.signed_agent"), sg, "accent");
      addPct(mt("verdict.ua_only"), ua, "");
      addPct(mt("verdict.spoofed"), sp, "warn");
      mixCard.append(bar, chips);
    }

    // Right: Operator share horizontal bars
    const opCard = panel("mon-ops", mt("opShareTitle"), {
      count: byOperator && byOperator.length ? String(byOperator.length) : "",
    });
    if (!byOperator || !byOperator.length) {
      opCard.append(el("p", "empty", mt("opEmpty")));
    } else {
      const maxHits = Math.max(1, ...byOperator.map((o) => o.hits || 0));
      const list = el("ul", "mon-op-list");
      for (const op of byOperator.slice(0, 6)) {
        const li = el("li", "mon-op-row");
        const hits = op.hits || 0;
        const blk = op.blocked || 0;
        const ver = Math.min(op.verified || 0, Math.max(0, hits - blk));
        const oth = Math.max(0, hits - ver - blk);
        const track = el("div", "mon-op-track");
        if (ver) {
          const s = el("span", "mon-op-fill-v");
          s.style.width = ((ver / maxHits) * 100).toFixed(1) + "%";
          track.append(s);
        }
        if (oth) {
          const s = el("span", "mon-op-fill-o");
          s.style.width = ((oth / maxHits) * 100).toFixed(1) + "%";
          track.append(s);
        }
        if (blk) {
          const s = el("span", "mon-op-fill-b");
          s.style.width = ((blk / maxHits) * 100).toFixed(1) + "%";
          track.append(s);
        }
        li.append(el("span", "mon-op-name", op.operator), track, el("span", "mon-op-num", String(hits)));
        list.append(li);
      }
      opCard.append(list);
    }

    grid.append(mixCard, opCard);
    return grid;
  }

  function renderBotsTable(byBot) {
    if (!byBot || !byBot.length) return el("p", "empty", mt("botsEmpty"));
    const wrap = el("div", "mon-table-wrap");
    const table = el("table", "mon-table");
    const thead = el("thead", "");
    const hr = el("tr", "");
    [
      [mt("colBot"), ""],
      [mt("colOperator"), ""],
      [mt("colPurpose"), ""],
      [mt("colHits"), "mon-num"],
      [mt("colVerified"), "mon-num"],
      [mt("colSpoofed"), "mon-num"],
      [mt("colUaSigned"), "mon-num"],
      [mt("colBlocked"), "mon-num"],
      [mt("colPages"), "mon-num"],
      [mt("colLastSeen"), "mon-num"],
    ].forEach(([label, cls]) => {
      hr.append(el("th", cls, label));
    });
    thead.append(hr);

    const tbody = el("tbody", "");
    for (const bot of byBot) {
      const tr = el("tr", "");
      const tdBot = el("td", "");
      tdBot.append(el("code", "mon-path", bot.id));
      const tdOp = el("td", "", bot.operator || "—");
      const tdPurp = el("td", "");
      tdPurp.append(el("span", "mon-chip", mt("purpose." + (bot.purpose || "unknown"))));
      const tdHits = el("td", "mon-num", String(bot.hits || 0));
      const tdVer = el("td", "mon-num");
      if (bot.verified) tdVer.append(el("span", "mon-chip good", String(bot.verified)));
      else tdVer.textContent = "0";
      const tdSpoof = el("td", "mon-num");
      if (bot.spoofed) tdSpoof.append(el("span", "mon-chip warn", String(bot.spoofed)));
      else tdSpoof.textContent = "0";
      const uaSigned = (bot.ua_only || 0) + (bot.signed_agent || 0) + (bot.range_match_unverified || 0);
      const tdUa = el("td", "mon-num", String(uaSigned));
      const tdBlk = el("td", "mon-num");
      if (bot.blocked_hits) tdBlk.append(el("span", "mon-chip fail", String(bot.blocked_hits)));
      else tdBlk.textContent = "0";
      const tdPages = el("td", "mon-num", String(bot.unique_urls || 0));
      const tdLast = el("td", "mon-num", formatShortTime(bot.last_seen));
      tr.append(tdBot, tdOp, tdPurp, tdHits, tdVer, tdSpoof, tdUa, tdBlk, tdPages, tdLast);
      tbody.append(tr);
    }
    table.append(thead, tbody);
    wrap.append(table);
    return wrap;
  }

  function renderTopPagesTable(topPages) {
    if (!topPages || !topPages.length) return el("p", "empty", mt("pagesEmpty"));
    const wrap = el("div", "mon-table-wrap");
    const table = el("table", "mon-table");
    const thead = el("thead", "");
    const hr = el("tr", "");
    [
      [mt("colPath"), ""],
      [mt("colCrawls"), "mon-num"],
      [mt("colVerified"), "mon-num"],
      [mt("colBlocked"), "mon-num"],
      [mt("colReferrals"), "mon-num"],
      [mt("colBots"), ""],
    ].forEach(([label, cls]) => hr.append(el("th", cls, label)));
    thead.append(hr);

    const tbody = el("tbody", "");
    const maxVol = Math.max(1, ...topPages.map((p) => (p.crawler_hits || 0) + (p.ai_referrals || 0)));
    for (const page of topPages) {
      const tr = el("tr", "");
      const tdPath = el("td", "mon-col-path");
      const pathBox = el("div", "mon-chips");
      pathBox.append(el("span", "mon-path", page.path));
      if (page.is_product) pathBox.append(el("span", "mon-chip accent", mt("productTag")));
      const bar = el("span", "mon-path-bar");
      const fill = el("span", "");
      fill.style.width = Math.max(6, Math.round((((page.crawler_hits || 0) + (page.ai_referrals || 0)) / maxVol) * 100)) + "%";
      bar.append(fill);
      tdPath.append(pathBox, bar);

      const tdC = el("td", "mon-num", String(page.crawler_hits || 0));
      const tdV = el("td", "mon-num", String(page.verified_hits || 0));
      const tdB = el("td", "mon-num");
      if (page.blocked_hits) tdB.append(el("span", "mon-chip fail", String(page.blocked_hits)));
      else tdB.textContent = "0";
      const tdR = el("td", "mon-num");
      if (page.ai_referrals) tdR.append(el("span", "mon-chip good", String(page.ai_referrals)));
      else tdR.textContent = "0";

      const tdBots = el("td", "");
      const chips = el("div", "mon-chips");
      for (const b of (page.bots || []).slice(0, 5)) chips.append(el("span", "mon-chip", b));
      for (const r of (page.referral_sources || []).slice(0, 3)) chips.append(el("span", "mon-chip good", "ref:" + r));
      tdBots.append(chips);

      tr.append(tdPath, tdC, tdV, tdB, tdR, tdBots);
      tbody.append(tr);
    }
    table.append(thead, tbody);
    wrap.append(table);
    return wrap;
  }

  function renderReferralsPanel(byReferral) {
    const card = panel("mon-referrals", mt("referralsTitle"), {
      count: byReferral && byReferral.length ? String(byReferral.reduce((s, r) => s + (r.clicks || 0), 0)) : "",
    });
    if (!byReferral || !byReferral.length) {
      card.append(el("p", "empty", mt("referralsEmpty")));
      return card;
    }
    const maxClicks = Math.max(1, ...byReferral.map((r) => r.clicks || 0));
    const list = el("ul", "mon-ref-list");
    for (const ref of byReferral) {
      const li = el("li", "mon-ref-row");
      const head = el("div", "mon-ref-head");
      head.append(el("strong", "", ref.label || ref.source), el("span", "mon-num", String(ref.clicks || 0)));
      const bar = el("span", "meter pass");
      const fill = el("span", "");
      fill.style.setProperty("--v", Math.max(6, Math.round(((ref.clicks || 0) / maxClicks) * 100)) + "%");
      bar.append(fill);
      li.append(head, bar, el("span", "mon-ref-meta", mt("refMeta", { urls: ref.unique_urls || 0, prods: ref.product_urls || 0 })));
      list.append(li);
    }
    card.append(list);
    return card;
  }

  function renderBlockedAlertsPanel(alerts) {
    const card = panel("mon-alerts", mt("alertsTitle"), {
      count: alerts && alerts.length ? String(alerts.length) : "",
    });
    if (!alerts || !alerts.length) {
      const ok = el("div", "mon-notice ok", mt("alertsEmpty"));
      ok.style.marginBottom = "0";
      card.append(ok);
      return card;
    }
    const list = el("ul", "mon-alert-list");
    for (const alert of alerts) {
      const li = el("li", "mon-alert");
      const left = el("div", "mon-alert-left");
      left.append(
        el("span", "mon-chip fail", "HTTP " + alert.status),
        el("code", "mon-path", alert.bot_id),
        el("span", "mon-path", alert.path)
      );
      if (alert.is_product) left.append(el("span", "mon-chip accent", mt("productTag")));
      li.append(left, el("span", "mon-alert-right", mt("alertHits", { hits: alert.hits || 0, verified: alert.verified_hits || 0 })));
      list.append(li);
    }
    card.append(list);
    return card;
  }

  function verdictTone(verdict) {
    if (verdict === "verified" || verdict === "referral") return "good";
    if (verdict === "spoofed") return "fail";
    if (verdict === "signed_agent") return "accent";
    return "";
  }

  function renderRecentEventsPanel(events) {
    const card = panel("mon-recent", mt("recentTitle"), {
      wide: true,
      count: events && events.length ? String(events.length) : "",
    });
    if (!events || !events.length) {
      card.append(el("p", "empty", mt("recentEmpty")));
      return card;
    }
    const wrap = el("div", "mon-table-wrap");
    const table = el("table", "mon-table");
    const thead = el("thead", "");
    const hr = el("tr", "");
    [mt("colTime"), mt("colEvent"), mt("colStatus"), mt("colPath"), mt("colIp")].forEach((lbl) => hr.append(el("th", "", lbl)));
    thead.append(hr);
    const tbody = el("tbody", "");
    for (const ev of events.slice(0, 25)) {
      const tr = el("tr", "");
      tr.append(el("td", "mon-num", formatShortTime(ev.ts)));
      const tdEv = el("td", "");
      const box = el("div", "mon-chips");
      box.append(el("span", "mon-chip " + verdictTone(ev.verdict), mt("verdict." + (ev.verdict || "ua_only"))));
      box.append(el("span", "mon-path", ev.kind === "referral" ? (ev.referral_label || ev.referral_source) : ev.bot_id));
      tdEv.append(box);
      const tdSt = el("td", "mon-num");
      if (ev.status != null) {
        const bad = ev.status === 401 || ev.status === 403 || ev.status === 429 || ev.status >= 500;
        tdSt.append(el("span", "mon-chip " + (bad ? "fail" : "good"), String(ev.status)));
      } else {
        tdSt.textContent = "—";
      }
      const tdPath = el("td", "");
      tdPath.append(el("span", "mon-path", ev.path || "/"));
      const tdIp = el("td", "mon-num", ev.ip || "—");
      tr.append(tdEv, tdSt, tdPath, tdIp);
      tbody.append(tr);
    }
    table.append(thead, tbody);
    wrap.append(table);
    card.append(wrap);
    return card;
  }

  function renderIntegrationPanel(site, summary) {
    const snippets = (summary && summary.snippets) || site.snippets || null;
    const card = panel("mon-setup", mt("setupTitle"), { wide: true });
    card.append(el("p", "mon-notice", mt("setupHint")));

    // Credentials row
    const creds = el("div", "mon-creds");
    const addCred = (label, value, display) => {
      const box = el("div", "mon-cred");
      box.append(el("span", "mon-cred-label", label));
      const row = el("div", "mon-cred-val");
      row.append(el("code", "", display || value));
      const btn = pillButton(mt("copy"), "", "copy");
      btn.addEventListener("click", () => copySimple(value, btn));
      row.append(btn);
      box.append(row);
      creds.append(box);
    };
    addCred(mt("credSiteId"), site.site_id, site.site_id);
    if (site.ingest_key) {
      addCred(mt("credIngestKey"), site.ingest_key, site.ingest_key.slice(0, 12) + "••••••••");
    }
    const viewTok = site.view_token || "";
    if (viewTok) {
      const shareUrl = location.origin + location.pathname + "?lang=" + H.getLang() + "#monitor?site=" + encodeURIComponent(site.site_id) + "&token=" + encodeURIComponent(viewTok);
      addCred(mt("credShareLink"), shareUrl, "#monitor?site=" + site.site_id + "&token=elv_...");
    }
    card.append(creds);

    if (snippets) {
      const tabSpecs = [
        { id: "cloudflare_worker", label: mt("snipWorker"), caps: [["good", mt("capServer")], ["good", mt("capIp")], ["good", mt("capRef")], ["accent", mt("capZero")]] },
        { id: "shopify_pixel", label: mt("snipShopify"), caps: [["good", mt("capRef")], ["warn", mt("capBrowserOnly")]] },
        { id: "log_import_curl", label: mt("snipLogCurl"), caps: [["good", mt("capOffline")], ["good", mt("capIp")]] },
        { id: "test_event_curl", label: mt("snipTestCurl"), caps: [["accent", mt("capQuickTest")]] },
      ];
      const bar = el("div", "mon-code-bar");
      const tabs = el("div", "tabs");
      tabs.setAttribute("role", "tablist");
      for (const spec of tabSpecs) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "tab";
        b.setAttribute("role", "tab");
        b.setAttribute("aria-selected", state.snippetTab === spec.id ? "true" : "false");
        b.textContent = spec.label;
        b.addEventListener("click", () => {
          state.snippetTab = spec.id;
          renderMonitor();
        });
        tabs.append(b);
      }
      const activeSpec = tabSpecs.find((s) => s.id === state.snippetTab) || tabSpecs[0];
      const codeText = snippets[activeSpec.id] || "";
      const copyBtn = pillButton(mt("copy"), "", "copy");
      copyBtn.addEventListener("click", () => copySimple(codeText, copyBtn));
      bar.append(tabs, copyBtn);
      const capRow = el("div", "mon-cap-chips");
      for (const [tone, txt] of activeSpec.caps) capRow.append(el("span", "mon-chip " + tone, txt));
      card.append(bar, capRow, el("pre", "mon-code", codeText));
    }

    // Inline log import into this site
    if (site.ingest_key) {
      card.append(el("div", "mon-divider"));
      card.append(el("p", "sub-h", mt("importTitle")));
      const ta = el("textarea", "mon-textarea");
      ta.placeholder = mt("importPlaceholder");
      const fileRow = el("div", "mon-file-row");
      const fileInput = document.createElement("input");
      fileInput.type = "file";
      fileInput.className = "mon-file-input";
      fileInput.accept = ".log,.txt,.json,.ndjson,.jsonl";
      const submitBtn = document.createElement("button");
      submitBtn.type = "button";
      submitBtn.className = "button";
      submitBtn.style.minHeight = "40px";
      submitBtn.style.padding = "8px 18px";
      submitBtn.style.fontSize = "14px";
      submitBtn.disabled = state.busyAction === "import";
      submitBtn.textContent = state.busyAction === "import" ? mt("importing") : mt("importBtn");
      submitBtn.addEventListener("click", () => {
        const file = fileInput.files && fileInput.files[0];
        if (file) importLogToSite("", file);
        else importLogToSite(ta.value, null);
      });
      const sampleFill = pillButton(mt("logsSample"));
      sampleFill.addEventListener("click", () => {
        ta.value = SAMPLE_LOG_TEXT;
      });
      fileRow.append(fileInput, submitBtn, sampleFill);
      const wrap = el("div", "mon-form");
      wrap.append(ta, fileRow);
      card.append(wrap);
    }

    return card;
  }

  function renderOnboarding() {
    const grid = el("div", "mon-grid-2");

    // Create card
    const createCard = panel("mon-create", mt("createTitle"));
    createCard.append(el("p", "mon-sub", mt("createDesc")));
    const cForm = el("form", "mon-form");
    cForm.style.marginTop = "14px";

    const fDom = el("div", "mon-field");
    const domInput = el("input", "mon-input");
    domInput.type = "text";
    domInput.placeholder = mt("domainPlaceholder");
    domInput.autocomplete = "off";
    if (state.prefillDomain) domInput.value = state.prefillDomain;
    fDom.append(el("label", "", mt("domainLabel")), domInput);

    const fName = el("div", "mon-field");
    const nameInput = el("input", "mon-input");
    nameInput.type = "text";
    nameInput.placeholder = mt("namePlaceholder");
    nameInput.autocomplete = "off";
    fName.append(el("label", "", mt("nameLabel")), nameInput);

    const row = el("div", "mon-btn-row");
    const btnCreate = document.createElement("button");
    btnCreate.type = "submit";
    btnCreate.className = "button";
    btnCreate.disabled = state.busyAction === "create";
    btnCreate.textContent = state.busyAction === "create" ? mt("creating") : mt("createBtn");

    const btnSample = pillButton(mt("createSampleBtn"));
    btnSample.disabled = state.busyAction === "create";
    btnSample.addEventListener("click", () => createSite(domInput.value || "demo-store.example", nameInput.value, true));

    row.append(btnCreate, btnSample);
    cForm.append(fDom, fName, row);
    cForm.addEventListener("submit", (e) => {
      e.preventDefault();
      createSite(domInput.value, nameInput.value, false);
    });
    createCard.append(cForm);

    // Connect card
    const connCard = panel("mon-connect", mt("connectTitle"));
    connCard.append(el("p", "mon-sub", mt("connectDesc")));
    const kForm = el("form", "mon-form");
    kForm.style.marginTop = "14px";

    const fSid = el("div", "mon-field");
    const sidInput = el("input", "mon-input");
    sidInput.type = "text";
    sidInput.placeholder = mt("siteIdPlaceholder");
    fSid.append(el("label", "", mt("siteIdLabel")), sidInput);

    const fTok = el("div", "mon-field");
    const tokInput = el("input", "mon-input");
    tokInput.type = "password";
    tokInput.placeholder = mt("tokenPlaceholder");
    fTok.append(el("label", "", mt("tokenLabel")), tokInput);

    const kRow = el("div", "mon-btn-row");
    const btnOpen = document.createElement("button");
    btnOpen.type = "submit";
    btnOpen.className = "button";
    btnOpen.textContent = mt("connectBtn");
    kRow.append(btnOpen);
    kForm.append(fSid, fTok, kRow);
    kForm.addEventListener("submit", (e) => {
      e.preventDefault();
      connectExisting(sidInput.value, tokInput.value);
    });
    connCard.append(kForm);

    const saved = loadSavedSites();
    if (saved.length) {
      connCard.append(el("div", "mon-divider"), el("p", "sub-h", mt("savedTitle")));
      const ul = el("ul", "mon-saved-list");
      for (const item of saved) {
        const li = el("li", "mon-saved-item");
        const info = el("div", "mon-saved-info");
        info.append(el("strong", "", item.name || item.domain || item.site_id), el("span", "", (item.domain ? item.domain + " · " : "") + item.site_id));
        const acts = el("div", "mon-btn-row");
        const open = pillButton(mt("openBtn"));
        open.addEventListener("click", () => {
          state.activeSite = { ...item };
          state.summary = null;
          fetchSummary();
        });
        const rem = pillButton(mt("removeBtn"));
        rem.addEventListener("click", () => {
          removeSiteRecord(item.site_id);
          renderMonitor();
        });
        acts.append(open, rem);
        li.append(info, acts);
        ul.append(li);
      }
      connCard.append(ul);
    }

    grid.append(createCard, connCard);
    return grid;
  }

  function renderLiveDashboard() {
    const stack = el("div", "mon-stack");
    const site = state.activeSite;
    const sum = state.summary;
    const canWrite = Boolean(site.ingest_key || (sum && sum.can_write));

    // Top bar
    const top = el("div", "mon-topbar");
    const meta = el("div", "mon-site-meta");
    const nameRow = el("div", "mon-site-name");
    nameRow.append(
      el("span", "", (sum && sum.site && sum.site.name) || site.name || site.domain || site.site_id),
      el("span", "mon-chip " + (canWrite ? "accent" : ""), mt(canWrite ? "ownerTag" : "readOnlyTag"))
    );
    const domStr = (sum && sum.site && sum.site.domain) || site.domain || "";
    meta.append(nameRow, el("span", "mon-site-id", (domStr ? domStr + " · " : "") + site.site_id));

    const controls = el("div", "mon-controls");
    const winTabs = el("div", "tabs");
    [7, 14, 30].forEach((d) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "tab";
      b.style.minHeight = "34px";
      b.style.padding = "5px 12px";
      b.style.fontSize = "13px";
      b.setAttribute("aria-selected", state.windowDays === d ? "true" : "false");
      b.textContent = mt("daysLabel", { d });
      b.addEventListener("click", () => {
        if (state.windowDays === d) return;
        state.windowDays = d;
        fetchSummary();
      });
      winTabs.append(b);
    });
    controls.append(winTabs);

    const refreshBtn = pillButton(state.loading ? mt("refreshing") : mt("refresh"));
    refreshBtn.disabled = state.loading;
    refreshBtn.addEventListener("click", () => fetchSummary());
    controls.append(refreshBtn);

    if (canWrite) {
      const testBtn = pillButton(mt("sendTest"), "accent");
      testBtn.disabled = Boolean(state.busyAction);
      testBtn.addEventListener("click", () => sendTestEvent());
      const seedBtn = pillButton(mt("seedSample"));
      seedBtn.disabled = Boolean(state.busyAction);
      seedBtn.addEventListener("click", () => seedSampleData());
      const clearBtn = pillButton(mt("clearEvents"), "danger");
      clearBtn.disabled = Boolean(state.busyAction);
      clearBtn.addEventListener("click", () => clearSiteEvents());
      controls.append(testBtn, seedBtn, clearBtn);
    }

    const switchBtn = pillButton(mt("switchSite"));
    switchBtn.addEventListener("click", () => {
      state.activeSite = null;
      state.summary = null;
      state.notice = null;
      renderMonitor();
    });
    controls.append(switchBtn);
    top.append(meta, controls);
    stack.append(top);

    if (state.notice) {
      stack.append(el("div", "mon-notice " + (state.notice.kind === "ok" ? "ok" : "err"), state.notice.text));
    }

    if (!sum) {
      stack.append(el("p", "empty", state.loading ? mt("refreshing") : ""));
      return stack;
    }

    const totals = sum.totals || {};
    const kpis = el("div", "mon-kpis");
    kpis.append(
      kpiCard(
        mt("kpiCrawls"),
        totals.crawler_hits || 0,
        mt("kpiCrawlsSub", {
          verified: totals.verified_hits || 0,
          signed: totals.signed_agent_hits || 0,
          ua: totals.ua_only_hits || 0,
          spoofed: totals.spoofed_hits || 0,
        }),
        totals.verified_hits > 0 ? "good" : ""
      ),
      kpiCard(mt("kpiBlocked"), totals.blocked_hits || 0, mt("kpiBlockedSub"), totals.blocked_hits > 0 ? "fail" : ""),
      kpiCard(mt("kpiExposed"), totals.unique_urls || 0, mt("kpiExposedSub", { products: totals.product_urls || 0 })),
      kpiCard(mt("kpiReferrals"), totals.ai_referrals || 0, mt("kpiReferralsSub"), totals.ai_referrals > 0 ? "good" : ""),
      kpiCard(mt("kpiSpoofed"), totals.spoofed_hits || 0, mt("kpiSpoofedSub"), totals.spoofed_hits > 0 ? "warn" : "")
    );
    stack.append(kpis);

    // Trend chart
    const trendPanel = panel("mon-trend", mt("trendTitle"), {
      wide: true,
      count: mt("trendSub", { d: sum.window_days || state.windowDays }),
    });
    trendPanel.append(renderTimelineChart(sum.timeline));
    stack.append(trendPanel);

    // Verification mix + Operator share visual split
    stack.append(renderVisualSplit(totals, sum.by_operator));

    // Crawlers table
    const botsPanel = panel("mon-bots", mt("botsTitle"), {
      wide: true,
      count: sum.by_bot && sum.by_bot.length ? String(sum.by_bot.length) : "",
    });
    botsPanel.append(renderBotsTable(sum.by_bot));
    stack.append(botsPanel);

    // Top exposed pages & products
    const pagesPanel = panel("mon-pages", mt("pagesTitle"), {
      wide: true,
      count: sum.top_pages && sum.top_pages.length ? String(sum.top_pages.length) : "",
    });
    pagesPanel.append(renderTopPagesTable(sum.top_pages));
    stack.append(pagesPanel);

    // Referrals + Blocked alerts side-by-side
    const split = el("div", "mon-grid-2");
    split.append(renderReferralsPanel(sum.by_referral), renderBlockedAlertsPanel(sum.blocked_alerts));
    stack.append(split);

    // Recent events
    stack.append(renderRecentEventsPanel(sum.recent_events));

    // Integration snippets & log import
    if (canWrite || site.view_token) {
      stack.append(renderIntegrationPanel(site, sum));
    }

    return stack;
  }

  function renderQuickLogsTab() {
    const stack = el("div", "mon-stack");
    const inputPanel = panel("mon-qlog", mt("logsTitle"), { wide: true });
    inputPanel.append(el("p", "mon-sub", mt("logsDesc")));

    const form = el("form", "mon-form");
    form.style.marginTop = "14px";
    const ta = el("textarea", "mon-textarea");
    ta.placeholder = mt("logsPlaceholder");
    ta.value = state.logText;
    ta.addEventListener("input", () => {
      state.logText = ta.value;
    });

    const row = el("div", "mon-file-row");
    const fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.className = "mon-file-input";
    fileInput.accept = ".log,.txt,.json,.ndjson,.jsonl";

    const runBtn = document.createElement("button");
    runBtn.type = "submit";
    runBtn.className = "button";
    runBtn.style.minHeight = "40px";
    runBtn.style.padding = "8px 18px";
    runBtn.style.fontSize = "14px";
    runBtn.disabled = state.logBusy;
    runBtn.textContent = state.logBusy ? mt("logsAnalyzing") : mt("logsAnalyze");

    const sampleBtn = pillButton(mt("logsSample"));
    sampleBtn.addEventListener("click", () => {
      state.logText = SAMPLE_LOG_TEXT;
      ta.value = SAMPLE_LOG_TEXT;
      analyzeQuickLog(SAMPLE_LOG_TEXT, null);
    });

    row.append(fileInput, runBtn, sampleBtn);
    form.append(ta, row);
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const file = fileInput.files && fileInput.files[0];
      if (file) analyzeQuickLog("", file);
      else analyzeQuickLog(ta.value, null);
    });
    inputPanel.append(form);
    if (state.logError) inputPanel.append(el("div", "mon-notice err", state.logError));
    stack.append(inputPanel);

    const rep = state.logReport;
    if (!rep) return stack;

    const s = rep.summary || {};
    const exp = rep.exposure || {};
    const headNotice = el("div", "mon-notice", (rep.disclaimer || "") + " — " + mt("logsLines", {
      parsed: s.lines_parsed || 0,
      read: s.lines_read || 0,
      skipped: s.lines_skipped || 0,
    }));
    stack.append(headNotice);

    const acts = el("div", "mon-btn-row");
    if (rep.markdown) {
      const cp = pillButton(mt("copyMd"), "", "copy");
      cp.addEventListener("click", () => copySimple(String(rep.markdown), cp));
      acts.append(cp);
    }
    const dl = pillButton(mt("downloadJson"), "", "download");
    dl.addEventListener("click", () => downloadJson(rep));
    acts.append(dl);
    stack.append(acts);

    const kpis = el("div", "mon-kpis");
    kpis.append(
      kpiCard(
        mt("kpiCrawls"),
        s.ai_hits || 0,
        mt("kpiCrawlsSub", { verified: s.verified || 0, signed: s.signed_agents || 0, ua: s.ua_only || 0, spoofed: s.spoofed || 0 }),
        s.verified > 0 ? "good" : ""
      ),
      kpiCard(mt("kpiBlocked"), s.blocked_hits || 0, mt("kpiBlockedSub"), s.blocked_hits > 0 ? "fail" : ""),
      kpiCard(mt("kpiExposed"), s.unique_urls || 0, mt("kpiExposedSub", { products: s.product_urls || 0 })),
      kpiCard(mt("kpiReferrals"), s.ai_referrals || 0, mt("kpiReferralsSub"), s.ai_referrals > 0 ? "good" : ""),
      kpiCard(mt("kpiSpoofed"), s.spoofed || 0, mt("kpiSpoofedSub"), s.spoofed > 0 ? "warn" : "")
    );
    stack.append(kpis);

    const botsPanel = panel("qlog-bots", mt("botsTitle"), { wide: true, count: String((rep.by_bot || []).length) });
    botsPanel.append(renderBotsTable(rep.by_bot));
    stack.append(botsPanel);

    const pagesPanel = panel("qlog-pages", mt("pagesTitle"), { wide: true, count: String((exp.top_pages || []).length) });
    pagesPanel.append(renderTopPagesTable(exp.top_pages));
    stack.append(pagesPanel);

    const split = el("div", "mon-grid-2");
    split.append(renderReferralsPanel(exp.by_referral), renderBlockedAlertsPanel(exp.blocked_alerts));
    stack.append(split);

    if (rep.ip_lists && rep.ip_lists.length) {
      const ipPanel = panel("qlog-ips", mt("ipListsTitle"), { wide: true, count: String(rep.ip_lists.length) });
      const ul = el("ul", "mon-alert-list");
      for (const item of rep.ip_lists) {
        const li = el("li", "mon-saved-item");
        const left = el("div", "mon-chips");
        left.append(
          el("span", "mon-chip " + (item.ok ? "good" : "warn"), item.ok ? "OK" : "FAIL"),
          el("code", "mon-path", item.bot_id),
          el("span", "mon-site-id", item.url)
        );
        li.append(left, el("span", "mon-num", String(item.prefix_count || 0) + " prefixes"));
        ul.append(li);
      }
      ipPanel.append(ul);
      stack.append(ipPanel);
    }

    return stack;
  }

  function renderMonitor() {
    if (!monitorRoot || state.mode !== "monitor") return;
    const nodes = [];

    const header = el("div", "mon-header");
    const titleWrap = el("div", "mon-title-wrap");
    const titleRow = el("div", "mon-title-row");
    titleRow.append(el("h1", "mon-title", mt("pageTitle")), el("span", "wip-tag mon-wip-tag", mt("wipBadge")));
    titleWrap.append(titleRow, el("p", "mon-sub", mt("pageSub")));

    const subTabs = el("div", "tabs");
    subTabs.setAttribute("role", "tablist");
    [
      ["live", mt("tabLive")],
      ["logs", mt("tabLogs")],
    ].forEach(([id, label]) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "tab";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", state.tab === id ? "true" : "false");
      b.textContent = label;
      b.addEventListener("click", () => {
        state.tab = id;
        renderMonitor();
      });
      subTabs.append(b);
    });
    header.append(titleWrap, subTabs);
    nodes.push(header);
    nodes.push(el("div", "mon-notice warn", mt("wipNotice")));

    if (H.demoMode()) {
      nodes.push(el("div", "mon-notice err", mt("offlineNotice")));
    }

    if (state.tab === "logs") {
      nodes.push(renderQuickLogsTab());
    } else if (state.activeSite) {
      nodes.push(renderLiveDashboard());
    } else {
      if (state.notice) {
        nodes.push(el("div", "mon-notice " + (state.notice.kind === "ok" ? "ok" : "err"), state.notice.text));
      }
      nodes.push(renderOnboarding());
    }

    monitorRoot.replaceChildren(...nodes);
  }

  function bootMonitor() {
    for (const btn of modeButtons) {
      btn.addEventListener("click", () => setMode(btn.dataset.mode));
    }
    if (brandHome) {
      brandHome.addEventListener("click", (e) => {
        if (state.mode === "monitor") {
          e.preventDefault();
          setMode("audit");
        }
      });
    }
    window.addEventListener("eyelevel:lang", () => {
      if (state.mode === "monitor") renderMonitor();
    });
    window.addEventListener("hashchange", () => {
      const parsed = parseHash();
      if (parsed) {
        if (parsed.tab === "logs") state.tab = "logs";
        if (parsed.site && parsed.token) {
          state.activeSite = {
            site_id: parsed.site,
            name: parsed.site,
            domain: "",
            ingest_key: parsed.token.startsWith("elk_") ? parsed.token : "",
            view_token: parsed.token.startsWith("elk_") ? "" : parsed.token,
          };
          state.summary = null;
        }
        setMode("monitor", { updateHash: false });
      }
    });

    // Restore saved active site if present
    const saved = loadSavedSites();
    let storedActiveId = "";
    try {
      storedActiveId = localStorage.getItem(ACTIVE_STORAGE_KEY) || "";
    } catch (e) {
      storedActiveId = "";
    }
    if (storedActiveId) {
      const found = saved.find((item) => item && item.site_id === storedActiveId);
      if (found) state.activeSite = { ...found };
    }

    const parsed = parseHash();
    if (parsed) {
      if (parsed.tab === "logs") state.tab = "logs";
      if (parsed.site && parsed.token) {
        state.activeSite = {
          site_id: parsed.site,
          name: parsed.site,
          domain: "",
          ingest_key: parsed.token.startsWith("elk_") ? parsed.token : "",
          view_token: parsed.token.startsWith("elk_") ? "" : parsed.token,
        };
      }
      setMode("monitor", { updateHash: false });
    }
  }

  window.EyeLevelMonitor = {
    openForDomain(domain) {
      const clean = String(domain || "").trim();
      state.tab = "live";
      state.prefillDomain = clean;
      const saved = loadSavedSites();
      const match = clean && saved.find((item) => item && item.domain && item.domain.toLowerCase() === clean.toLowerCase());
      if (match) {
        state.activeSite = { ...match };
        state.summary = null;
      } else {
        state.activeSite = null;
        state.summary = null;
        state.notice = null;
      }
      setMode("monitor");
      window.scrollTo({ top: 0, behavior: "smooth" });
    },
  };

  bootMonitor();
})();
