# EyeLevel 审计报告

> 该分数只用于排列优化优先级，不代表被 AI 购物或问答代理推荐的概率。

- 输入 URL：https://www.logitech.com/en-us/products/mice/mx-master-3s.910-006560.html
- 审计时间：2026-12-01T03:04:57.842199+00:00
- 平台：unknown
- 抓取页面：1，其中商品页 1
- UA 探测：未执行
- 优先级分数：**89** / 100

总体分 = 各有效分类得分 × 权重 / 权重之和。不适用的检查不进入该分类分母；没有得分的分类不进入总体分。

## 分项

| 分类 | 分数 | 权重 | 说明 |
| --- | --- | --- | --- |
| 可访问性 | 100 | 0.2 | 按抓取结果 |

**可访问性的计分办法。** 按本次 HTTP 状态、耗时、meta robots、X-Robots-Tag，以及购物/问答相关 robots token 是否允许该路径计分。训练类 token 只做记录，不因为商家拒绝训练而扣分。未开启 UA 探测时，不把现场拦截算进这一项。

- `access.https` 最终 URL 使用 HTTPS：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- `access.status` HTTP 状态：20.0/20
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: HTTP 200
- `access.timing` 响应时间：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 634 ms
- `access.challenge` 浏览器 UA 未被挑战页拦住：15.0/15
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 没有看到挑战页标记
- `access.meta_robots` meta robots：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: robots: index,follow
- `access.x_robots` X-Robots-Tag：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 没有 X-Robots-Tag
- `access.robots_shopping` 购物/问答相关 robots token：25.0/25
  - 证据：https://www.logitech.com/robots.txt: 计分 token 12 个。被拒绝: 无。

| 原始 HTML | 100 | 0.15 | 按抓取结果 |

**原始 HTML的计分办法。** 只看原始 HTML，不执行 JavaScript。价格或库存若只出现在 JSON-LD 或内嵌 JSON 里，会如实注明，不会被当成浏览器里已经看见。

- `rendering.title` title：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: MX Master 3s Wireless Mouse - 8K Optical Sensor | Logitech
- `rendering.h1` h1：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: MX Master 3S Bluetooth Edition
- `rendering.visible_text` 可见文本长度：15.0/15
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 去掉 script/style 后约 7284 个字符。摘录：MX Master 3s Wireless Mouse - 8K Optical Sensor | Logitech SKIP TO MAIN CONTENT Cyber Monday: Up to 60% off Logitech G Business Education Outlet Support US,en Shop Shop by category
- `rendering.price_visible` 原始 HTML 中的可见或 meta 价格：15.0/15
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 可见文本=75.99 $; 可见文本=99.99 $; 可见文本=250 $
- `rendering.price_machine` 原始 HTML 中的机器可读价格：15.0/15
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 结构化数据或内嵌 JSON 价格: 75.99
- `rendering.availability` 原始 HTML 中的库存信号：15.0/15
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 可见文本=in stock
- `rendering.js_shell` 不是只有 JavaScript 壳：20.0/20
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 可见文本 7284 字符；结构化商品 1 个；内嵌商品 JSON 0 个

| 结构化数据 | 86 | 0.3 | 按抓取结果 |

**结构化数据的计分办法。** 对照 Google merchant listing 文档里的 required / recommended 属性，检查原始 HTML 中的 Product / ProductGroup。文档：https://developers.google.com/search/docs/appearance/structured-data/merchant-listing 。这不是 Google 的审核结果。

- `structured.product` Product 或 ProductGroup：12.0/12
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 1 个商品节点，语法: json-ld；类型: ['Product']
- `structured.name` name：8.0/8
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: MX Master 3S Bluetooth Edition
- `structured.image` image：8.0/8
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: https://resource.logitech.com/c_fill,q_auto,f_auto,dpr_1.0/d_transparent.gif/content/dam/logitech/en/products/mice/mx-master-3s/2025-update/mx-master-3s-bluetooth-edition-top-view-black-new-1.png
- `structured.offers` offers：8.0/8
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 2 个 Offer，类型 ['AggregateOffer', 'Offer']
- `structured.price` offers.price：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 价格: 75.99
- `structured.currency` offers.priceCurrency：8.0/8
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 币种: USD
- `structured.description` description：0.0/5
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 没有 description
- `structured.brand` brand：5.0/5
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: Logitech
- `structured.sku` sku：4.0/4
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 910-007500
- `structured.identifier` gtin 或 mpn：6.0/6
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: gtin=无; mpn=910-007500
- `structured.availability` offers.availability：6.0/6
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 2/2 个 Offer 有 availability；示例 https://schema.org/InStock
- `structured.condition` offers.itemCondition：2.0/3
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 商品 itemCondition=NewCondition；0/2 个 Offer 有该字段
- `structured.shipping` shippingDetails：0.0/4
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 没有 shippingDetails
- `structured.returns` hasMerchantReturnPolicy：0.0/4
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 没有 hasMerchantReturnPolicy
- `structured.rating` aggregateRating 或 review：2.0/2
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 有评分或评论
- `structured.attributes` color / size / material：3.0/3
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: color=Black
- `structured.variants` 变体：4.0/4
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 有 ProductGroup、hasVariant 或 model

| 一致性 | 90 | 0.15 | 按抓取结果 |

**一致性的计分办法。** 只比较这次实际解析到的结构化价格、可见价格、Open Graph 和 Shopify .json。对不上就记差异；缺一边就记为无法比对，不编造一致。

- `consistency.price` 价格一致：40.0/40
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 结构化价格 ['75.99']；可见/meta ['75.99', '99.99', '250']；Shopify JSON 无
- `consistency.availability` 库存一致：30.0/30
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 两边都有 ['in']
- `consistency.title` name 与 h1：20.0/20
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: name 与 h1 对齐：MX Master 3S Bluetooth Edition
- `consistency.og_title` og:title：0.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: og:title=MX Master 3s Wireless Mouse - 8K Optical Sensor | Logitech

| 可发现性 | 72 | 0.1 | 按抓取结果 |

**可发现性的计分办法。** 看 robots.txt、实际抓到的 sitemap 分片、canonical 和 hreflang。sitemap 没扫完时，不会把“未找到”说成“没有收录”。llms.txt 只做信息，不计分。

- `discovery.canonical` canonical：20.0/20
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: https://www.logitech.com/en-us/shop/p/mx-master-3s
- `discovery.hreflang` 语言：10.0/10
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 20 个 hreflang，示例 {'lang': 'es-ar', 'href': 'https://www.logitech.com/es-ar/shop/p/mx-master-3s'}
- `discovery.robots_file` robots.txt：15.0/15
  - 证据：https://www.logitech.com/robots.txt: HTTP 200，规则组已解析。Sitemap 指令 3 条。
- `discovery.sitemap` sitemap：20.0/20
  - 证据：https://www.logitech.com/sitemap.xml: https://www.logitech.com/sitemap.xml 是 urlset，读到 828 个 URL；https://www.logitech.com/sitemap_index.xml 是索引，含 104 个子地址；https://www.logitech.com/sitemap-image.xml → HTTP 404；https://www.logitech.com/fr-fr/sitemap.xml 是 urlset，读到 613 个 URL
- `discovery.url_listed` 商品 URL 是否出现在已抓取的 sitemap 分片：0.0/25
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 在已抓取的 sitemap 中找到 0/1。 未在已抓分片出现: https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- `discovery.lastmod` lastmod：不适用
  - 证据：没有匹配项，不评价 lastmod

| 内容质量 | 76 | 0.1 | 启发式 |

**内容质量的计分办法。** 启发式。用标题长度、描述长度、规格、兼容信息和政策链接估计代理能不能对上购买意图。失败不等于页面不能被推荐。

- `content.title_length` 标题长度：20.0/20，启发式
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 用作判断的标题（30 字符）: MX Master 3S Bluetooth Edition
- `content.title_specific` 标题不是占位词：15.0/15，启发式
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: MX Master 3S Bluetooth Edition
- `content.description` 描述长度：20.0/20，启发式
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 156 字符。来源摘录: Shop MX Master 3s Wireless Mouse. Features precision tracking, quiet click buttons, MagSpeed scroll wheel, app customization, flow between devices, and more
- `content.specs` 规格表或规格标题：0.0/15，启发式
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 没有 table / dl / 规格标题
- `content.compatibility` 兼容信息：不适用，启发式
  - 证据：页面文本里有机型或接口。不像配件页，这项不计分。
- `content.faq` FAQ：0.0/5，启发式
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: 没有 FAQ
- `content.policy` 退货或配送政策链接：10.0/10，启发式
  - 证据：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560: https://www.logitech.com/en-us/my-account/order-faqs#returns-and-cancellations

## 问题

### [medium] og:title 与商品名不一致

- 分类：`consistency`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：按抓取结果
- 证据：og:title=MX Master 3s Wireless Mouse - 8K Optical Sensor | Logitech
- 为什么和代理有关：部分抓取会先读 Open Graph。它和页面商品名冲突时，引用标题会错。
- 修复：og:title 使用商品名，不要只写站点口号。

### [medium] 已抓取的 sitemap 分片里没有这个商品 URL

- 分类：`discovery`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：按抓取结果
- 证据：在已抓取的 sitemap 中找到 0/1。 未在已抓分片出现: https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 为什么和代理有关：这里只报告实际下载的分片。没有全量抓取时，不能说该 URL 一定不在 sitemap 中。
- 修复：把商品最终 URL 放进 sitemap，并在下次审计时确认它出现在抓到的分片里。

### [medium] 缺少 description

- 分类：`structured_data`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：按抓取结果
- 证据：没有 description
- 为什么和代理有关：描述帮助代理区分相近商品。
- 修复：写一段真实的商品描述，不要只重复标题。

### [medium] 缺少 hasMerchantReturnPolicy

- 分类：`structured_data`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：按抓取结果
- 证据：没有 hasMerchantReturnPolicy
- 为什么和代理有关：退货条件是购物代理展示购买建议时常用的字段。
- 修复：把退货天数、费用和方式写进 MerchantReturnPolicy，并链到真实政策页。

### [medium] 缺少 shippingDetails

- 分类：`structured_data`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：按抓取结果
- 证据：没有 shippingDetails
- 为什么和代理有关：运费和到货时间会影响代理能不能把商品放进可购买的答案里。
- 修复：按商家真实运费填写 OfferShippingDetails，不要留空对象充数。

### [low] 没有明显的规格区

- 分类：`content`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：启发式
- 证据：没有 table / dl / 规格标题
- 为什么和代理有关：启发式：配件是否匹配，常常取决于接口、尺寸和兼容列表，而不是营销句。
- 修复：用表格或定义列表写出规格，并给它一个 Specifications 或“规格”标题。

### [low] itemCondition 写在商品上，没有写在每个 Offer 上

- 分类：`structured_data`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：按抓取结果
- 证据：商品 itemCondition=NewCondition；0/2 个 Offer 有该字段
- 为什么和代理有关：新品和翻新的价格不能混在同一个未说明的 Offer 里。
- 修复：把页面上的真实成色写到每个 Offer 的 itemCondition，使用 schema.org 的成色枚举，不要猜。

### [info] 没有 FAQ

- 分类：`content`
- 页面：https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- 性质：启发式
- 证据：没有 FAQ
- 为什么和代理有关：启发式：问答块能直接回答退货、兼容和包装问题。
- 修复：增加真实 FAQ。如果用 FAQPage，问题和答案必须在页面上可见。

## 厂商

每一家只列出已核对文档里的爬虫和字段。`not_checked` 表示 feed 或 API 这次没有调用，不是页面失败。

### OpenAI · 必填项通过，推荐项有缺口 (partial)

- 文档状态：已核对官方文档，核对日期 2026-12-01
- 说明：购物相关爬虫是 OAI-SearchBot 与 ChatGPT-User。GPTBot 只影响训练，不计入就绪。商品 feed 的页面字段按 OpenAI 的 file-upload 规范核对；ACP 结账 API 这次没有调用。
- 来源：<https://developers.openai.com/api/docs/bots> <https://developers.openai.com/commerce/specs/file-upload/products> <https://github.com/agentic-commerce-protocol/agentic-commerce-protocol>

| token | 角色 | 计入就绪 | 已核实 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| `GPTBot` | 训练 | 否 | 是 | allowed | 允许 |
| `OAI-SearchBot` | 搜索索引 | 是 | 是 | allowed | 允许 |
| `ChatGPT-User` | 用户触发抓取 | 是 | 是 | allowed | 允许 |

#### ChatGPT product feed · 必填项通过，推荐项有缺口

- 来源：<https://developers.openai.com/commerce/specs/file-upload/products>
- 文档已核对：是
- 说明：必填项里，seller_name、target_countries、store_country 属于 feed 文件，这次没有读取商家上传的 feed。item_id 只用页面上的 sku 当证据，没有 sku 就记缺失。
- `title` required / page / present：title=MX Master 3S Bluetooth Edition
- `description` required / page / present：description=Shop MX Master 3s Wireless Mouse. Features precision tracking, quiet click buttons, MagSpeed scroll wheel, app customization, flow between devices, and more
- `url` required / page / present：url=https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560
- `brand` required / page / present：brand=Logitech
- `image_url` required / page / present：有 image
- `availability` required / page / present：availability=https://schema.org/InStock
- `price` required / page / present：price=75.99 USD
- `item_id` required / page / present：用 sku 充当稳定 ID：910-007500
- `seller_name` required / feed / not_checked：feed 字段。页面结构化数据没有单独核对卖家名。
- `target_countries` required / feed / not_checked：feed 地理字段。标准上传文档写明常用 US，这次没有读取 feed 文件。
- `store_country` required / feed / not_checked：feed 地理字段，这次没有读取 feed 文件。
- `gtin` recommended / page / missing：gtin=没有解析到
- `condition` recommended / page / present：condition=NewCondition

#### Agentic Commerce Protocol · 这次商品页审计检查不到

- 来源：<https://github.com/agentic-commerce-protocol/agentic-commerce-protocol>
- 文档已核对：是
- 说明：ACP 由 OpenAI 与 Stripe 维护，当前规格在 beta。结账是商家实现的 REST API（创建、更新、完成 checkout session）。商品页 HTML 上看不到这些端点，本次不调用，也不把“没看到”当成失败。
- `checkout_api` required / api / not_checked：没有探测商家的 /checkout_sessions。

### Google · 必填项通过，推荐项有缺口 (partial)

- 文档状态：已核对官方文档，核对日期 2026-12-01
- 说明：Merchant listing 的必填项来自 Google Search Central。Google-Extended 只记录训练偏好，不计入就绪，也不控制 AI Overviews。UCP 结账 API 和 AP2 授权凭证这次都没有调用。
- 来源：<https://developers.google.com/search/docs/appearance/structured-data/merchant-listing> <https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers> <https://developers.google.com/crawling/docs/crawlers-fetchers/google-extended> <https://developers.google.com/merchant/ucp/guides/overview/native-checkout> <https://ap2-protocol.org/ap2/specification/>

| token | 角色 | 计入就绪 | 已核实 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| `Googlebot` | 搜索索引 | 是 | 是 | allowed | 允许 |
| `Storebot-Google` | 购物抓取 | 是 | 是 | allowed | 允许 |
| `Google-Extended` | 训练偏好 | 否 | 是 | allowed | 允许 |

#### Merchant listing 结构化数据 · 必填项通过，推荐项有缺口

- 来源：<https://developers.google.com/search/docs/appearance/structured-data/merchant-listing>
- 文档已核对：是
- 说明：只对照文档里的 required / recommended。这不是 Google 的审核结果。AggregateOffer 不算商家自己出售时要求的 Offer。
- `name` required / page / present：name=MX Master 3S Bluetooth Edition
- `image` required / page / present：有 image
- `offers` required / page / present：有 Offer
- `price` required / page / present：price=75.99
- `priceCurrency` required / page / present：priceCurrency=USD
- `description` recommended / page / present：description=Shop MX Master 3s Wireless Mouse. Features precision tracking, quiet click buttons, MagSpeed scroll wheel, app customization, flow between devices, and more
- `brand` recommended / page / present：brand=Logitech
- `sku` recommended / page / present：sku=910-007500
- `identifier` recommended / page / present：gtin=没有解析到; mpn=910-007500
- `availability` recommended / page / present：availability=https://schema.org/InStock
- `itemCondition` recommended / page / present：itemCondition=NewCondition
- `shippingDetails` recommended / page / missing：没有 shippingDetails
- `hasMerchantReturnPolicy` recommended / page / missing：没有 hasMerchantReturnPolicy

#### Universal Commerce Protocol · 必填项通过，推荐项有缺口

- 来源：<https://developers.google.com/merchant/ucp/guides/overview/native-checkout>
- 文档已核对：是
- 说明：Google 的 UCP 结账要商家提供 REST checkout session API。本次只记录 /.well-known/ucp 是否返回了清单，没有调用结账接口。
- `well_known` recommended / page / missing：没有解析到 UCP 清单（HTTP 502）。这只说明该 URL 这次没返回清单。
- `native_checkout` required / api / not_checked：没有调用创建 checkout session 的接口。

#### Agent Payments Protocol · 这次商品页审计检查不到

- 来源：<https://ap2-protocol.org/ap2/specification/>
- 文档已核对：是
- 说明：AP2 规范写明它兼容 UCP，并用 Checkout Mandate 与 Payment Mandate 做支付授权。本次没有验证任何签名凭证。缺少这些凭证不等于商品页不合格。
- `mandates` required / api / not_checked：没有看到或验证 mandate。商品页通常不会公开这些凭证。

### xAI / Grok · 官方没有公布可核对的要求，或这次无法判断 (unknown)

- 文档状态：爬虫身份未核实，核对日期 2026-12-01
- 说明：已核对 xAI Web Search 文档。该页只说明 Grok 可以搜索并浏览网页，没有公布 User-Agent、robots token、IP 段或购物字段。第三方日志里的名字没有写进目录。
- 来源：<https://docs.x.ai/developers/tools/web-search>

没有写入爬虫 token。

#### 爬虫与购物字段 · 官方没有公布可核对的要求，或这次无法判断

- 来源：<https://docs.x.ai/developers/tools/web-search>
- 文档已核对：是
- 说明：没有官方爬虫身份，也没有可引用的商品字段表。就绪结果是未知，不是失败。
- 字段：该来源没有给出可核对的字段表。

### Perplexity · 已核对的项目通过 (ready)

- 文档状态：已核对官方文档，核对日期 2026-12-01
- 说明：PerplexityBot 与 Perplexity-User 以官方爬虫文档为准。Merchant Program 的公告没有公布字段表，所以不编造 feed 必填项。
- 来源：<https://docs.perplexity.ai/docs/resources/perplexity-crawlers> <https://www.perplexity.ai/hub/blog/shop-like-a-pro>

| token | 角色 | 计入就绪 | 已核实 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| `PerplexityBot` | 搜索索引 | 是 | 是 | allowed | 允许 |
| `Perplexity-User` | 用户触发抓取 | 是 | 是 | allowed | 允许 |

#### Perplexity Merchant Program · 官方没有公布可核对的要求，或这次无法判断

- 来源：<https://www.perplexity.ai/hub/blog/shop-like-a-pro>
- 文档已核对：是
- 说明：2024-11-18 的公告说大型零售商可以提交商品规格，并提到 Buy with Pro。公告没有列出字段名或文件格式，本次只核对爬虫，不把缺字段当成不合规。
- 字段：该来源没有给出可核对的字段表。

### Microsoft Copilot / Bing · 已核对的项目通过 (ready)

- 文档状态：已核对官方文档，核对日期 2026-12-01
- 说明：Bingbot 以 Bing Webmaster 的爬虫页为准。购物字段来自 Microsoft Advertising 的 AI shopping 指南，那里把标题、描述、GTIN/MPN、库存和价格称为最重要的起点，但不是一份会拒收的 schema 表，所以标成推荐。Merchant Center 的 feed 文件本身没有下载。
- 来源：<https://www2.bing.com/webmasters/help/which-crawlers-does-bing-use-8c184ec0> <https://about.ads.microsoft.com/content/dam/sites/msa-about/global/common/content-lib/pdf/prepare-for-the-age-of-ai-shop.pdf>

| token | 角色 | 计入就绪 | 已核实 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| `Bingbot` | 搜索索引 | 是 | 是 | allowed | 允许 |

#### Microsoft Merchant Center 指南 · 已核对的项目通过

- 来源：<https://about.ads.microsoft.com/content/dam/sites/msa-about/global/common/content-lib/pdf/prepare-for-the-age-of-ai-shop.pdf>
- 文档已核对：是
- 说明：指南要求把完整目录送到 Merchant Center，并写明这些字段最影响 AI 推荐。本次只用页面上已经解析到的值对照，没有读取 Merchant Center。
- `title` recommended / page / present：title=MX Master 3S Bluetooth Edition
- `description` recommended / page / present：description=Shop MX Master 3s Wireless Mouse. Features precision tracking, quiet click buttons, MagSpeed scroll wheel, app customization, flow between devices, and more
- `gtin_mpn` recommended / page / present：gtin=没有解析到; mpn=910-007500
- `availability` recommended / page / present：availability=https://schema.org/InStock
- `price` recommended / page / present：price=75.99 USD
- `feed_file` required / feed / not_checked：没有下载或查询 Merchant Center 里的 feed。

### Anthropic · 已核对的项目通过 (ready)

- 文档状态：已核对官方文档，核对日期 2026-12-01
- 说明：ClaudeBot、Claude-SearchBot、Claude-User 的名字来自 Anthropic 帮助中心。该页没有给出完整 HTTP User-Agent 或 IP 列表，也没有商品 feed 字段。帮助中心不是第三方转载，但探针 UA 只含 token，因此目录里 example_ua_official 仍为 false。
- 来源：<https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler>

| token | 角色 | 计入就绪 | 已核实 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| `ClaudeBot` | 训练 | 否 | 是 | allowed | 允许 |
| `Claude-SearchBot` | 搜索 | 是 | 是 | allowed | 允许 |
| `Claude-User` | 用户触发抓取 | 是 | 是 | allowed | 允许 |

#### 商品字段 · 官方没有公布可核对的要求，或这次无法判断

- 来源：<https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler>
- 文档已核对：是
- 说明：帮助中心只说明如何用 robots.txt 管理这三个机器人，没有列出购物必填字段。
- 字段：该来源没有给出可核对的字段表。

### Amazon · 已核对的项目通过 (ready)

- 文档状态：已核对官方文档，核对日期 2026-12-01
- 说明：Amazonbot、Amzn-SearchBot、Amzn-User 以 Amazon 开发者文档为准。文档没有列出购物 feed 字段。Amazonbot 可能用于训练，不计入就绪；Amzn-User 可能不遵守全部 robots 规则。
- 来源：<https://developer.amazon.com/docs/amazonbot/amazonbot>

| token | 角色 | 计入就绪 | 已核实 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| `Amazonbot` | 产品改进 / 可能训练 | 否 | 是 | allowed | 允许 |
| `Amzn-SearchBot` | 搜索 | 是 | 是 | allowed | 允许 |
| `Amzn-User` | 用户触发抓取 | 是 | 是 | allowed | 允许 |

#### 商品字段 · 官方没有公布可核对的要求，或这次无法判断

- 来源：<https://developer.amazon.com/docs/amazonbot/amazonbot>
- 文档已核对：是
- 说明：已核对的 Amazonbot 文档只讲爬虫控制与校验，没有商品字段表。
- 字段：该来源没有给出可核对的字段表。

## JSON-LD 骨架

下面只填了这次抓到的值。`REPLACE_WITH_*` 不是真实数据，不能原样上线。价格和库存若已填入，也请再对一次后台。

```json
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "MX Master 3S Bluetooth Edition",
  "image": [
    "https://resource.logitech.com/c_fill,q_auto,f_auto,dpr_1.0/d_transparent.gif/content/dam/logitech/en/products/mice/mx-master-3s/2025-update/mx-master-3s-bluetooth-edition-top-view-black-new-1.png"
  ],
  "description": "Shop MX Master 3s Wireless Mouse. Features precision tracking, quiet click buttons, MagSpeed scroll wheel, app customization, flow between devices, and more",
  "sku": "REPLACE_WITH_REAL_SKU",
  "gtin13": "REPLACE_WITH_REAL_GTIN",
  "brand": {
    "@type": "Brand",
    "name": "Logitech"
  },
  "offers": {
    "@type": "Offer",
    "url": "https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560",
    "price": "75.99",
    "priceCurrency": "USD",
    "availability": "https://schema.org/InStock",
    "itemCondition": "REPLACE_WITH_REAL_CONDITION"
  }
}
```

## robots.txt

文件：https://www.logitech.com/robots.txt ，HTTP 200 ，可解析：True

| token | 运营商 | 用途 | 计入分数 | 已核实 | 结果 |
| --- | --- | --- | --- | --- | --- |
| `GPTBot` | OpenAI | training | 否 | 是 | 允许 |
| `OAI-SearchBot` | OpenAI | search_index | 是 | 是 | 允许 |
| `ChatGPT-User` | OpenAI | user_triggered_fetch | 是 | 是 | 允许 |
| `PerplexityBot` | Perplexity | search_index | 是 | 是 | 允许 |
| `Perplexity-User` | Perplexity | user_triggered_fetch | 是 | 是 | 允许 |
| `Googlebot` | Google | search_index | 是 | 是 | 允许 |
| `Storebot-Google` | Google | search_index | 是 | 是 | 允许 |
| `Google-Extended` | Google | training | 否 | 是 | 允许 |
| `ClaudeBot` | Anthropic | training | 否 | 是 | 允许 |
| `Claude-SearchBot` | Anthropic | search_index | 是 | 是 | 允许 |
| `Claude-User` | Anthropic | user_triggered_fetch | 是 | 是 | 允许 |
| `Bingbot` | Microsoft | search_index | 是 | 是 | 允许 |
| `Applebot` | Apple | search_index | 是 | 否 | 允许 |
| `Applebot-Extended` | Apple | training | 否 | 否 | 允许 |
| `CCBot` | Common Crawl | training | 否 | 否 | 允许 |
| `Amazonbot` | Amazon | training | 否 | 是 | 允许 |
| `Amzn-SearchBot` | Amazon | search_index | 是 | 是 | 允许 |
| `Amzn-User` | Amazon | user_triggered_fetch | 是 | 是 | 允许 |
| `Meta-ExternalAgent` | Meta | training | 否 | 否 | 允许 |

## 发现

- sitemap：https://www.logitech.com/sitemap.xml 是 urlset，读到 828 个 URL；https://www.logitech.com/sitemap_index.xml 是索引，含 104 个子地址；https://www.logitech.com/sitemap-image.xml → HTTP 404；https://www.logitech.com/fr-fr/sitemap.xml 是 urlset，读到 613 个 URL
- 扫描 URL 数：1441，截断：False
- llms.txt：HTTP 200 # Logitech United States Discover the innovative world of Logitech United States and shop workspace products like Keyboards, Mice, Webcams, Headsets, iPad Accessories, and more. ## Product Catalog - [Product Catalog](https://www.logitech.co

## 平台

- 判断：unknown。信号：无
- `products.json` HTTP 200 https://www.logitech.com/products.json?limit=10
  - 抽样：{'count': 0}

## 页面

- https://www.logitech.com/en-us/shop/p/mx-master-3s.910-006560 HTTP 200 ，634 ms ，商品页=True ，可读=True ，标题=MX Master 3s Wireless Mouse - 8K Optical Sensor | Logitech

## 备注

- /llms.txt 返回 200。开头：# Logitech United States Discover the innovative world of Logitech United States and shop workspace products like Keyboards, Mice, Webcams, Headsets, iPad Accessories, and more. ## Product Catalog - [Product Catalog](https://www.logitech.co

## 局限

- 该分数只用于排列优化优先级，不代表被 AI 购物或问答代理推荐的概率。
- 没有执行无头浏览器，也没有运行页面里的 JavaScript。
- 分数只根据这次抓到并解析出的内容计算。
- Shopify Catalog 是否开通，不能从店面 HTML 看出来。
- 厂商小节只引用已核对的官方文档。Feed 文件和结账 API 没有在这次商品页审计里调用。
- sitemap 本次最多抓取 4 个文件，扫描到 1441 个 URL。
- 这次没有用 AI UA 重新请求页面。robots.txt 规则不等于 WAF 是否放行。

## 抓取记录

- `browser` https://www.logitech.com/en-us/products/mice/mx-master-3s.910-006560.html → HTTP 200 ，634 ms
- `robots.txt` https://www.logitech.com/robots.txt → HTTP 200 ，81 ms
- `products.json` https://www.logitech.com/products.json?limit=10 → HTTP 200 ，701 ms
- `llms.txt` https://www.logitech.com/llms.txt → HTTP 200 ，349 ms
- `ucp` https://www.logitech.com/.well-known/ucp → HTTP 502 ，865 ms
- `sitemap` https://www.logitech.com/sitemap.xml → HTTP 200 ，185 ms
- `sitemap` https://www.logitech.com/sitemap_index.xml → HTTP 200 ，341 ms
- `sitemap` https://www.logitech.com/sitemap-image.xml → HTTP 404 ，402 ms
- `sitemap` https://www.logitech.com/fr-fr/sitemap.xml → HTTP 200 ，298 ms
