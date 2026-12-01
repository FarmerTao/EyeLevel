const SAMPLES = [
  { id: "logitech", label: "罗技 MX Master 3S", file: "reports/logitech.json" },
  { id: "native-union", label: "Native Union 手机壳", file: "reports/native-union.json" },
];

const switcher = document.querySelector("#switch");
const status = document.querySelector("#status");
const report = document.querySelector("#report");

SAMPLES.forEach((sample, index) => {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = sample.label;
  button.addEventListener("click", () => load(sample, button));
  switcher.append(button);
  if (index === 0) load(sample, button);
});

async function load(sample, button) {
  for (const node of switcher.querySelectorAll("button")) node.setAttribute("aria-pressed", "false");
  button.setAttribute("aria-pressed", "true");
  status.textContent = "正在读取 " + sample.label + " …";
  report.replaceChildren();
  try {
    const response = await fetch(sample.file);
    if (!response.ok) throw new Error("HTTP " + response.status);
    render(await response.json());
    status.textContent = "这是保存的报告，不是刚刚从该网站重新抓取的。";
  } catch (error) {
    status.textContent = "读不到报告文件。请通过 HTTP 打开这个目录，不要用 file://。 " + error.message;
  }
}

function render(data) {
  const banner = el("section", "banner", data.disclaimer || "");
  const score = el("section", "score");
  const num = el("div", "score-num");
  num.append(document.createTextNode("优先级分数"), el("strong", "", String(data.scores?.overall ?? "—")));
  const meta = el("div", "card");
  meta.append(
    el("p", "", data.input_url || ""),
    el("p", "", "平台 " + (data.platform?.name || "未知") + " · " + (data.audited_at || "")),
  );
  score.append(num, meta);
  const vendors = el("section", "");
  vendors.append(el("h2", "", "按厂商"));
  for (const vendor of data.vendors || []) {
    vendors.append(vendorCard(vendor));
  }
  if (!(data.vendors || []).length) {
    vendors.append(el("p", "", "这份 JSON 还没有厂商小节。"));
  }
  report.append(banner, score, vendors);
}

function vendorCard(vendor) {
  const card = el("article", "card");
  const head = el("div", "head");
  head.append(el("h3", "", vendor.name), tag(vendor.readiness, vendor.readiness_label));
  card.append(head, el("p", "", vendor.summary || ""));
  if ((vendor.crawlers || []).length) {
    const table = document.createElement("table");
    table.innerHTML = "<thead><tr><th>token</th><th>角色</th><th>结果</th></tr></thead>";
    const body = document.createElement("tbody");
    for (const row of vendor.crawlers) {
      const tr = document.createElement("tr");
      tr.append(cell(row.token), cell(row.role), cell(row.status + " · " + (row.evidence || "")));
      body.append(tr);
    }
    table.append(body);
    card.append(table);
  }
  for (const protocol of vendor.protocols || []) {
    const block = el("div", "");
    block.append(el("h3", "", protocol.name + " · " + protocol.result_label), el("p", "", protocol.note || ""));
    const list = document.createElement("ul");
    for (const field of protocol.fields || []) {
      list.append(el("li", "", field.id + " · " + field.level + "/" + field.scope + "/" + field.status + "：" + field.evidence));
    }
    if ((protocol.fields || []).length) block.append(list);
    card.append(block);
  }
  const sources = document.createElement("ul");
  for (const url of vendor.sources || []) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = url;
    link.textContent = url;
    item.append(link);
    sources.append(item);
  }
  card.append(sources);
  return card;
}

function tag(kind, label) {
  return el("span", "tag " + (kind || "unknown"), label || kind || "");
}
function cell(text) {
  return el("td", "mono", text);
}
function el(tagName, className, text) {
  const node = document.createElement(tagName);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}
