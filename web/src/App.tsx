import { useEffect, useState, type FormEvent } from "react";

type Check = {
  id: string;
  label: string;
  earned: number;
  max_points: number;
  applicable: boolean;
  heuristic: boolean;
  evidence: string;
};

type Category = {
  id: string;
  label: string;
  score: number | null;
  weight: number;
  heuristic: boolean;
  rubric: string;
  checks: Check[];
};

type Issue = {
  id: string;
  severity: string;
  category: string;
  title: string;
  evidence: string;
  why: string;
  fix: string;
  heuristic: boolean;
  page_url?: string | null;
};

type Report = {
  disclaimer: string;
  input_url: string;
  audited_at: string;
  elapsed_ms: number;
  probe_ua: boolean;
  page_count: number;
  product_page_count: number;
  limitations: string[];
  scores: { overall: number; formula: string; categories: Category[] };
  issues: Issue[];
  notes: { kind: string; text: string }[];
  suggested_jsonld?: string | null;
  platform: {
    name: string;
    signals: string[];
    ucp?: { version?: string; services?: string[] } | null;
    endpoints: { name: string; url: string; status: number | null; sample?: Record<string, unknown> }[];
  };
  robots: {
    url: string;
    status: number | null;
    parseable: boolean;
    entries: {
      token: string;
      operator: string;
      purpose: string;
      affects_score: boolean;
      verified: boolean;
      paths: { url: string; allowed: boolean | null; rule: string | null }[];
    }[];
  };
  probe?: {
    disclaimer: string;
    results: {
      id: string;
      verified: boolean;
      affects_score: boolean;
      status: number | null;
      challenge: boolean;
      title?: string | null;
      error?: string | null;
      example_ua_official: boolean;
    }[];
  } | null;
  pages: { final_url: string; status: number | null; elapsed_ms: number; is_product: boolean; readable: boolean; title?: string | null; error?: string | null }[];
  fetches: { label: string; url: string; status: number | null; elapsed_ms: number; error?: string | null }[];
  markdown: string;
  discovery: { urls_scanned: number; truncated: boolean; sitemap_found: boolean; llms_txt: { status: number | null; excerpt?: string } };
  vendors?: VendorProfile[];
};

type VendorField = {
  id: string;
  label: string;
  level: string;
  scope: string;
  status: string;
  evidence: string;
  source: string;
};

type VendorProfile = {
  id: string;
  name: string;
  verified: boolean;
  checked_on: string;
  readiness: string;
  readiness_label: string;
  summary: string;
  sources: string[];
  crawlers: { token: string; role: string; affects_readiness: boolean; verified: boolean; status: string; evidence: string }[];
  protocols: { id: string; name: string; source: string; verified: boolean; result: string; result_label: string; note: string; fields: VendorField[] }[];
};

type Bot = {
  id: string;
  operator: string;
  purpose: string;
  robots_token: string;
  verified: boolean;
  affects_score: boolean;
  http_probe: boolean;
  docs_url?: string | null;
  ip_list_url?: string | null;
  source: string;
  notes: string;
};

const EXAMPLES = [
  { label: "Shopify 手机壳", url: "https://www.nativeunion.com/products/reclassic-case-for-iphone" },
  { label: "非 Shopify 鼠标", url: "https://www.logitech.com/en-us/products/mice/mx-master-3s.910-006560.html" },
];

const SEVERITY: Record<string, string> = {
  critical: "bg-[#f8d7d2] text-[#7a1f1a]",
  high: "bg-[#fde3cf] text-[#8a3d12]",
  medium: "bg-[#f6edc8] text-[#6d5310]",
  low: "bg-[#e3efe4] text-[#245533]",
  info: "bg-[#e4eef3] text-[#234556]",
};

const SEVERITY_LABEL: Record<string, string> = {
  critical: "严重",
  high: "高",
  medium: "中",
  low: "低",
  info: "信息",
};

function download(filename: string, content: string, type: string) {
  const blob = new Blob([content], { type });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

export default function App() {
  const [tab, setTab] = useState<"audit" | "logs" | "bots">("audit");
  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-10">
      <header className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm tracking-[0.18em] text-[#0f5e56]">第 1 层 · 页面审计</p>
          <h1 className="serif mt-1 text-4xl text-[#1c1915] sm:text-5xl">EyeLevel</h1>
          <p className="mt-2 max-w-xl text-[#5c564c]">
            检查购物和问答代理能不能抓到、读懂这个商品页。分数只用来排修复顺序。
          </p>
        </div>
        <nav className="flex gap-1 rounded-full bg-[#1c1915] p-1 text-sm text-[#f4efe6]">
          {(
            [
              ["audit", "审计"],
              ["logs", "访问日志"],
              ["bots", "机器人目录"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              className={`rounded-full px-4 py-2 ${tab === id ? "bg-[#f4efe6] text-[#1c1915]" : "text-[#f4efe6]/80"}`}
              onClick={() => setTab(id)}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>
      {tab === "audit" && <AuditPanel />}
      {tab === "logs" && <LogsPanel />}
      {tab === "bots" && <BotsPanel />}
    </div>
  );
}

function AuditPanel() {
  const [url, setUrl] = useState(EXAMPLES[0].url);
  const [probe, setProbe] = useState(false);
  const [maxPages, setMaxPages] = useState(3);
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    if (!loading) return;
    const started = Date.now();
    const timer = window.setInterval(() => setElapsed(Math.round((Date.now() - started) / 1000)), 400);
    return () => window.clearInterval(timer);
  }, [loading]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setReport(null);
    setElapsed(0);
    try {
      const response = await fetch("/api/audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, probe_ua: probe, max_pages: maxPages }),
      });
      const body = await response.json();
      if (!response.ok) {
        setError(typeof body.detail === "string" ? body.detail : "审计没有完成");
      } else {
        setReport(body as Report);
      }
    } catch {
      setError("无法连接审计服务。确认本机 API 已启动。");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <form onSubmit={onSubmit} className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-5 shadow-sm sm:p-6">
        <label className="block text-sm font-medium" htmlFor="url">
          商品页或店铺首页
        </label>
        <div className="mt-2 flex flex-col gap-3 sm:flex-row">
          <input
            id="url"
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            placeholder="https://商店/products/商品"
            className="min-w-0 flex-1 rounded-2xl border border-[#d2c8b8] bg-white px-4 py-3 outline-none ring-[#0f5e56] focus:ring-2"
          />
          <button
            type="submit"
            disabled={loading || !url.trim()}
            className="rounded-2xl bg-[#0f5e56] px-5 py-3 font-medium text-white disabled:opacity-50"
          >
            {loading ? `抓取中 ${elapsed}s` : "开始审计"}
          </button>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {EXAMPLES.map((example) => (
            <button
              key={example.url}
              type="button"
              className="rounded-full border border-[#d2c8b8] px-3 py-1 text-sm text-[#3d3832]"
              onClick={() => setUrl(example.url)}
            >
              {example.label}
            </button>
          ))}
        </div>
        <div className="mt-4 flex flex-col gap-3 text-sm text-[#4e4942] sm:flex-row sm:items-center sm:justify-between">
          <label className="flex items-start gap-2">
            <input type="checkbox" className="mt-1" checked={probe} onChange={(event) => setProbe(event.target.checked)} />
            <span>
              用各 AI 的 User-Agent 再请求一次（命令行 <span className="mono">--probe-ua</span>
              ）。请求不来自官方 IP，CDN 可能另眼相看，结果只供参考。
            </span>
          </label>
          <label className="flex items-center gap-2">
            首页最多再看
            <input
              type="number"
              min={1}
              max={10}
              value={maxPages}
              onChange={(event) => setMaxPages(Number(event.target.value))}
              className="w-16 rounded-xl border border-[#d2c8b8] bg-white px-2 py-1"
            />
            个商品
          </label>
        </div>
      </form>

      {!report && !loading && !error && (
        <section className="rounded-3xl border border-dashed border-[#cfc4b2] bg-[#f7f3ec]/70 p-6 text-[#4e4942]">
          <p>还没有报告。输入一个公开 URL 后，服务器会低频率抓取 robots.txt、页面 HTML 和少量发现文件。</p>
          <p className="mt-2">只报告实际解析到的字段。启发式检查会标明。这里不预测 ChatGPT、Gemini 或 Perplexity 会不会推荐这件商品。</p>
        </section>
      )}
      {loading && (
        <section className="rounded-3xl bg-[#1c1915] p-6 text-[#f4efe6]">
          <p className="serif text-2xl">正在抓取，已等待 {elapsed} 秒</p>
          <p className="mt-2 text-[#f4efe6]/75">请求之间会停一下。开了 UA 探测时会更久。页面上的 JavaScript 不会执行。</p>
        </section>
      )}
      {error && <section className="rounded-3xl bg-[#f8d7d2] p-5 text-[#7a1f1a]">{error}</section>}
      {report && <ReportView report={report} />}
    </div>
  );
}

const READINESS_TONE: Record<string, string> = {
  ready: "bg-[#e3efe4] text-[#245533]",
  partial: "bg-[#f6edc8] text-[#6d5310]",
  gaps: "bg-[#fde3cf] text-[#8a3d12]",
  unknown: "bg-[#ece7df] text-[#3d3832]",
  not_checked: "bg-[#ece7df] text-[#3d3832]",
};

function VendorProfiles({ vendors }: { vendors: VendorProfile[] }) {
  if (!vendors.length) return null;
  return (
    <section className="space-y-3">
      <h2 className="serif text-2xl">按厂商</h2>
      <p className="text-sm text-[#5c564c]">
        共享检查仍在上面。这里只引用已核对的官方文档。Feed 文件和结账 API 标成未检查，不当成页面失败。
      </p>
      {vendors.map((vendor) => (
        <article key={vendor.id} className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-lg font-medium">{vendor.name}</h3>
            <span className={`rounded-full px-2 py-0.5 text-xs ${READINESS_TONE[vendor.readiness] || READINESS_TONE.unknown}`}>
              {vendor.readiness_label}
            </span>
            <span className="text-xs text-[#6a645b]">{vendor.verified ? "文档已核对" : "爬虫身份未核实"} · {vendor.checked_on}</span>
          </div>
          <p className="mt-2 text-sm text-[#4e4942]">{vendor.summary}</p>
          <ul className="mt-2 space-y-1 text-xs text-[#5c564c]">
            {vendor.sources.map((url) => (
              <li key={url}>
                <a className="underline" href={url}>
                  {url}
                </a>
              </li>
            ))}
          </ul>
          {vendor.crawlers.length > 0 && (
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-xs text-[#6a645b]">
                  <tr>
                    <th className="py-1 pr-3">token</th>
                    <th className="py-1 pr-3">角色</th>
                    <th className="py-1 pr-3">结果</th>
                  </tr>
                </thead>
                <tbody>
                  {vendor.crawlers.map((row) => (
                    <tr key={row.token} className="border-t border-[#e4dccf]">
                      <td className="py-1 pr-3 mono text-xs">{row.token}</td>
                      <td className="py-1 pr-3">{row.role}{row.affects_readiness ? "" : " · 不计就绪"}</td>
                      <td className="py-1 pr-3">{row.status} · {row.evidence}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className="mt-3 space-y-3">
            {vendor.protocols.map((protocol) => (
              <div key={protocol.id}>
                <p className="text-sm font-medium">
                  {protocol.name} · {protocol.result_label}
                </p>
                <p className="text-sm text-[#5c564c]">{protocol.note}</p>
                <ul className="mt-1 space-y-1 text-sm">
                  {protocol.fields.map((field) => (
                    <li key={field.id}>
                      <span className="mono text-xs">{field.id}</span> {field.level}/{field.scope}/{field.status}：{field.evidence}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </article>
      ))}
    </section>
  );
}

function ReportView({ report }: { report: Report }) {
  const score = report.scores.overall;
  return (
    <div className="space-y-6">
      <section className="rounded-3xl border border-[#e0c48a] bg-[#fff8e8] p-5">
        <p className="font-medium">{report.disclaimer}</p>
      </section>
      <section className="grid gap-4 lg:grid-cols-[220px_1fr]">
        <div className="rounded-3xl bg-[#1c1915] p-6 text-[#f6f1e8]">
          <p className="text-sm text-[#f6f1e8]/70">优先级分数</p>
          <p className="serif mt-2 text-7xl leading-none">{score}</p>
          <p className="mt-3 text-sm text-[#f6f1e8]/70">不是推荐概率</p>
        </div>
        <div className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm text-[#6a645b]">
                {report.platform.name} · {report.product_page_count} 个商品页 · {report.fetches.length} 次请求 · {Math.round(report.elapsed_ms / 1000)} 秒
              </p>
              <p className="mt-1 break-all text-sm">{report.input_url}</p>
            </div>
            <div className="flex gap-2">
              <button
                className="rounded-full border border-[#1c1915] px-3 py-1.5 text-sm"
                onClick={() => download("eyelevel-report.json", JSON.stringify(report, null, 2), "application/json")}
              >
                导出 JSON
              </button>
              <button
                className="rounded-full bg-[#1c1915] px-3 py-1.5 text-sm text-white"
                onClick={() => download("eyelevel-report.md", report.markdown, "text/markdown")}
              >
                导出 Markdown
              </button>
            </div>
          </div>
          <p className="mt-3 text-sm text-[#5c564c]">{report.scores.formula}</p>
        </div>
      </section>
      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {report.scores.categories.map((category) => (
          <article key={category.id} className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
            <div className="flex items-baseline justify-between">
              <h2 className="font-medium">{category.label}</h2>
              <p className="serif text-3xl">{category.score ?? "—"}</p>
            </div>
            <p className="text-xs text-[#6a645b]">权重 {category.weight}{category.heuristic ? " · 启发式" : ""}</p>
            <div className="mt-3 h-1.5 rounded-full bg-[#e4dccf]">
              <div className="h-1.5 rounded-full bg-[#0f5e56]" style={{ width: `${category.score ?? 0}%` }} />
            </div>
            <details className="mt-3 text-sm text-[#4e4942]">
              <summary className="cursor-pointer">计分办法与证据</summary>
              <p className="mt-2">{category.rubric}</p>
              <ul className="mt-2 space-y-2">
                {category.checks.filter((check) => check.applicable).map((check) => (
                  <li key={check.id}>
                    <span className="mono text-xs">{check.id}</span> {check.label} {check.earned}/{check.max_points}
                    {check.heuristic ? " · 启发式" : ""}
                    <span className="mt-1 block text-[#5c564c]">{check.evidence}</span>
                  </li>
                ))}
              </ul>
            </details>
          </article>
        ))}
      </section>
      <VendorProfiles vendors={report.vendors || []} />
      <section>
        <h2 className="serif mb-3 text-2xl">先改这些</h2>
        {report.issues.length === 0 ? (
          <p className="rounded-3xl bg-[#f7f3ec] p-4">这次没有记下问题。</p>
        ) : (
          <div className="space-y-3">
            {report.issues.map((issue, index) => (
              <article key={`${issue.id}-${index}`} className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`rounded-full px-2 py-0.5 text-xs ${SEVERITY[issue.severity] || SEVERITY.info}`}>
                    {SEVERITY_LABEL[issue.severity] || issue.severity}
                  </span>
                  {issue.heuristic && <span className="rounded-full bg-[#ece7de] px-2 py-0.5 text-xs">启发式</span>}
                  <h3 className="font-medium">{issue.title}</h3>
                </div>
                {issue.page_url && <p className="mono mt-2 break-all text-xs text-[#6a645b]">{issue.page_url}</p>}
                <p className="mt-3 text-sm"><span className="font-medium">证据。 </span>{issue.evidence}</p>
                <p className="mt-2 text-sm"><span className="font-medium">为什么和代理有关。 </span>{issue.why}</p>
                <p className="mt-2 text-sm"><span className="font-medium">修复。 </span>{issue.fix}</p>
              </article>
            ))}
          </div>
        )}
      </section>
      {report.suggested_jsonld && (
        <section className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
          <h2 className="serif text-2xl">JSON-LD 骨架</h2>
          <p className="mt-2 text-sm text-[#5c564c]">只填了这次抓到的值。REPLACE_WITH_ 开头的都不是真实数据。</p>
          <pre className="mono mt-3 max-h-80 overflow-auto rounded-2xl bg-[#1c1915] p-4 text-xs leading-5 text-[#f6f1e8]">{report.suggested_jsonld}</pre>
        </section>
      )}
      <section className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
        <h2 className="serif text-2xl">robots.txt</h2>
        <p className="mt-1 text-sm text-[#5c564c]">{report.robots.url} · HTTP {report.robots.status ?? "失败"} · {report.robots.parseable ? "已解析" : "未能解析"}</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="text-[#6a645b]">
              <tr>
                <th className="py-2 font-medium">token</th>
                <th className="font-medium">运营商</th>
                <th className="font-medium">用途</th>
                <th className="font-medium">计分</th>
                <th className="font-medium">核实</th>
                <th className="font-medium">该路径</th>
              </tr>
            </thead>
            <tbody>
              {report.robots.entries.map((entry) => (
                <tr key={entry.token} className="border-t border-[#e6dfd4]">
                  <td className="mono py-2">{entry.token}</td>
                  <td>{entry.operator}</td>
                  <td>{entry.purpose}</td>
                  <td>{entry.affects_score ? "是" : "否"}</td>
                  <td>{entry.verified ? "已核实" : "未核实"}</td>
                  <td>{entry.paths.map((row) => (row.allowed === false ? row.rule || "拒绝" : row.allowed ? "允许" : "未能判断")).join("；")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      {report.probe && (
        <section className="rounded-3xl border border-[#e0c48a] bg-[#fff8e8] p-4">
          <h2 className="serif text-2xl">UA 探测</h2>
          <p className="mt-2 text-sm">{report.probe.disclaimer}</p>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead>
                <tr className="text-[#6a645b]">
                  <th className="py-2 font-medium">机器人</th>
                  <th className="font-medium">核实</th>
                  <th className="font-medium">HTTP</th>
                  <th className="font-medium">挑战页</th>
                  <th className="font-medium">标题</th>
                </tr>
              </thead>
              <tbody>
                {report.probe.results.map((row) => (
                  <tr key={row.id} className="border-t border-[#ead9b0]">
                    <td className="mono py-2">{row.id}</td>
                    <td>{row.verified ? "已核实" : "未核实"}{row.example_ua_official ? "" : " · UA 非官方全文"}</td>
                    <td>{row.status ?? row.error}</td>
                    <td>{row.challenge ? "是" : "否"}</td>
                    <td>{row.title}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <section className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
          <h2 className="font-medium">这次实际看到的</h2>
          <ul className="mt-2 space-y-2 text-sm">
            {report.notes.map((note, index) => (
              <li key={index}>{note.text}</li>
            ))}
            <li>sitemap {report.discovery.sitemap_found ? "有解析结果" : "没有拿到"}，扫描 {report.discovery.urls_scanned} 个 URL{report.discovery.truncated ? "，已截断" : ""}。</li>
            <li>llms.txt HTTP {report.discovery.llms_txt.status ?? "失败"}。只做信息，不计分。</li>
            {report.platform.ucp && <li>UCP version {report.platform.ucp.version}，services {(report.platform.ucp.services || []).join(", ") || "无"}。</li>}
          </ul>
        </div>
        <div className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
          <h2 className="font-medium">抓取记录</h2>
          <ul className="mono mt-2 max-h-64 space-y-1 overflow-auto text-xs">
            {report.fetches.map((fetch, index) => (
              <li key={index}>{fetch.label} · HTTP {fetch.status ?? fetch.error} · {fetch.elapsed_ms} ms</li>
            ))}
          </ul>
        </div>
      </section>
      <section className="rounded-3xl bg-[#efe8dc] p-4 text-sm text-[#4e4942]">
        <h2 className="font-medium text-[#1c1915]">局限</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          {report.limitations.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function LogsPanel() {
  const [report, setReport] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const file = (event.currentTarget.elements.namedItem("file") as HTMLInputElement).files?.[0];
    if (!file) return;
    setLoading(true);
    setError("");
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch("/api/logs", { method: "POST", body });
      const payload = await response.json();
      if (!response.ok) setError(payload.detail || "没有解析这份日志");
      else setReport(payload);
    } catch {
      setError("无法连接审计服务。");
    } finally {
      setLoading(false);
    }
  }

  const summary = (report?.summary || null) as Record<string, number> | null;
  return (
    <div className="space-y-4">
      <form onSubmit={onSubmit} className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-5">
        <p className="font-medium">上传访问日志</p>
        <p className="mt-1 text-sm text-[#5c564c]">支持 Combined 格式，以及带 ClientIP / http_user_agent 的 JSON 行。IP 会拿去对运营商公布的地址段，不做反向 DNS。</p>
        <div className="mt-3 flex flex-col gap-3 sm:flex-row">
          <input name="file" type="file" accept=".log,.txt,.json,text/plain" className="text-sm" />
          <button className="rounded-2xl bg-[#0f5e56] px-4 py-2 text-white" disabled={loading}>
            {loading ? "核对中" : "核对爬虫"}
          </button>
        </div>
      </form>
      {error && <p className="rounded-3xl bg-[#f8d7d2] p-4 text-[#7a1f1a]">{error}</p>}
      {summary && (
        <section className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-5">
          <p className="font-medium">{String(report?.disclaimer || "")}</p>
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label="AI 命中" value={summary.ai_hits} />
            <Stat label="已核实" value={summary.verified} />
            <Stat label="疑似伪造" value={summary.spoofed} />
            <Stat label="只能看 UA" value={summary.ua_only} />
          </div>
          <div className="mt-4 flex gap-2">
            <button className="rounded-full border border-[#1c1915] px-3 py-1.5 text-sm" onClick={() => download("eyelevel-logs.json", JSON.stringify(report, null, 2), "application/json")}>导出 JSON</button>
            <button className="rounded-full bg-[#1c1915] px-3 py-1.5 text-sm text-white" onClick={() => download("eyelevel-logs.md", String(report?.markdown || ""), "text/markdown")}>导出 Markdown</button>
          </div>
        </section>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-2xl bg-[#efe8dc] p-3">
      <p className="text-xs text-[#6a645b]">{label}</p>
      <p className="serif text-3xl">{value}</p>
    </div>
  );
}

function BotsPanel() {
  const [bots, setBots] = useState<Bot[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    fetch("/api/meta")
      .then((response) => response.json())
      .then((body) => setBots(body.bots.bots))
      .catch(() => setError("目录没有加载。"));
  }, []);
  if (error) return <p className="rounded-3xl bg-[#f8d7d2] p-4">{error}</p>;
  return (
    <section className="rounded-3xl border border-[#d9d0c2] bg-[#f7f3ec] p-4">
      <p className="text-sm text-[#5c564c]">verified 只在对照过 OpenAI、Perplexity、Google 官方文档时为真。其余条目保留来源，但标成未核实。</p>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead className="text-[#6a645b]">
            <tr>
              <th className="py-2 font-medium">token</th>
              <th className="font-medium">运营商</th>
              <th className="font-medium">用途</th>
              <th className="font-medium">核实</th>
              <th className="font-medium">计分</th>
              <th className="font-medium">IP 清单</th>
            </tr>
          </thead>
          <tbody>
            {bots.map((bot) => (
              <tr key={bot.id} className="border-t border-[#e6dfd4] align-top">
                <td className="mono py-2">{bot.robots_token}</td>
                <td>{bot.operator}</td>
                <td>{bot.purpose}</td>
                <td>{bot.verified ? "已核实" : "未核实"}</td>
                <td>{bot.affects_score ? "是" : "否"}</td>
                <td className="max-w-xs break-all text-xs">{bot.ip_list_url || "无"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
