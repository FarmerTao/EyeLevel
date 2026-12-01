"""Roadmap for later EyeLevel layers.

Only the audit layer is implemented. Planned entries have no package and no
behavior, so they cannot be mistaken for a working feed audit or experiment.
"""

LAYERS = [
    {
        "id": "audit",
        "name": "页面可读性审计",
        "status": "current",
        "package": "eyelevel.audit",
        "summary": "抓取页面，检查代理能否读取商品信息，并给出有证据的修复顺序。",
        "name_en": "Page audit",
        "summary_en": "Fetch the page, check whether agents can read the product facts, and give an evidence-backed fix order.",
    },
    {
        "id": "feeds",
        "name": "Feed 与协议",
        "status": "planned",
        "package": None,
        "summary": "对照 OpenAI Product Feed 与 Google Merchant Center 的字段要求。",
        "name_en": "Feeds and protocols",
        "summary_en": "Compare against the field requirements of the OpenAI Product Feed and Google Merchant Center.",
    },
    {
        "id": "identifiers",
        "name": "标识与属性覆盖",
        "status": "planned",
        "package": None,
        "summary": "检查实体匹配需要的标识符和属性覆盖，而不是只看页面上有没有价格。",
        "name_en": "Identifiers and attributes",
        "summary_en": "Check the identifier and attribute coverage that entity matching needs, not only whether a price is on the page.",
    },
    {
        "id": "experiments",
        "name": "对照实验",
        "status": "planned",
        "package": None,
        "summary": "受控的 A/B 选择模拟，用来观察推荐结果是否随页面改动变化。",
        "name_en": "Controlled experiments",
        "summary_en": "Controlled A/B choice simulations, to see whether recommendations change when the page changes.",
    },
    {
        "id": "monitor",
        "name": "持续监测",
        "status": "planned",
        "package": None,
        "summary": "对同一批 URL 定期复检，并对照服务器日志里的真实爬虫访问。",
        "name_en": "Ongoing monitoring",
        "summary_en": "Re-check the same URLs on a schedule and compare them with real crawler visits in server logs.",
    },
]
