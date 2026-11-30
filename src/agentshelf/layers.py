"""Roadmap for later AgentShelf layers.

Only the audit layer is implemented. Planned entries have no package and no
behavior, so they cannot be mistaken for a working feed audit or experiment.
"""

LAYERS = [
    {
        "id": "audit",
        "name": "页面可读性审计",
        "status": "current",
        "package": "agentshelf.audit",
        "summary": "抓取页面，检查代理能否读取商品信息，并给出有证据的修复顺序。",
    },
    {
        "id": "feeds",
        "name": "Feed 与协议",
        "status": "planned",
        "package": None,
        "summary": "对照 OpenAI Product Feed 与 Google Merchant Center 的字段要求。",
    },
    {
        "id": "identifiers",
        "name": "标识与属性覆盖",
        "status": "planned",
        "package": None,
        "summary": "检查实体匹配需要的标识符和属性覆盖，而不是只看页面上有没有价格。",
    },
    {
        "id": "experiments",
        "name": "对照实验",
        "status": "planned",
        "package": None,
        "summary": "受控的 A/B 选择模拟，用来观察推荐结果是否随页面改动变化。",
    },
    {
        "id": "monitor",
        "name": "持续监测",
        "status": "planned",
        "package": None,
        "summary": "对同一批 URL 定期复检，并对照服务器日志里的真实爬虫访问。",
    },
]
