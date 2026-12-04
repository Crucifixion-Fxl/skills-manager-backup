---
name: superset
description: Apache Superset 数据可视化与 BI 平台操作。查询 Dashboard、管理 Chart、浏览 Dataset、执行 SQL Lab 查询、查看数据库连接、或查询某业务库表在数仓的对应表名 / 某数仓表来自哪个业务库源表（经 data_sync 映射）时使用。
---

# superset

通过 Apache Superset REST API 管理 Dashboard、Chart、Dataset，执行 SQL 查询，浏览数据可视化资产。

## Description

首次接入/变更扫描与日常认证入口见 [SaaS 接入](references/saas-access.md)；已有平台业务契约与授权门禁仍在本 Skill 维护。

适用场景：Dashboard 浏览、Chart 管理、SQL Lab 即席查询、Dataset 巡检。

## Rules

### 默认从业务请求进入CLI SSO

用户直接说查询Superset本人信息或某个看板时，AI先加载 [authentik-saas-cli](../../security/authentik-saas-cli/SKILL.md)，自动检查/安装正式CLI并复用当前profile；未登录则发起设备授权，员工只完成本人认证及必要MFA。随后从当前身份目录选择目标实例，先校验原本人接口，再由本owner调用对应原API返回结果；不要求用户先手工准备CLI、profile、应用slug或Cookie。已登录不重复授权。默认用`saas_access_request.py`按原授权消费业务API，不维护接口白名单；兼容GET命令`saas_access_read.py`也不限定业务路径；`saas_access_sql.py`只组装SQL Lab原参数，不做本地SQL权限判断或改写SQL；未验API不冒充已通过，JWT/login2仅供用户明确指定的独立旧入口，不是SSO失败回退。

### 环境变量（仅显式使用既有 JWT/login2 入口）

| 变量 | 说明 | 必需 |
|------|------|------|
| `SUPERSET_URL` | 固定为 `https://superset-us.addx.live` | 是 |
| `SUPERSET_USERNAME` | 登录用户名 | 是 |
| `SUPERSET_PASSWORD` | 登录密码 | 是 |

### 认证（CLI 原 SSO）

按上面的默认入口准备或复用 `saas-access` 后，使用 [原SSO与业务请求](references/saas-access-sso.md)。Agent 默认调用 `scripts/saas_access_request.py`：应用入口从当前身份的 Authentik 目录取得，Superset原网页登录凭据（`session` Cookie）由脚本内部获取和使用；它与Agent的App Password分别管理，员工不复制凭据。本地会话文件的内容及保护边界见通用CLI的 [Session与文件](../../security/authentik-saas-cli/references/usage.md#session与文件)。默认沿用当前 profile，需要时才单次指定；此路径不依赖上表的 Superset 本地密码。

本入口支持员工、Agent机器profile和员工代登录后的身份；安装及身份选择见 [authentik-saas-cli](../../security/authentik-saas-cli/SKILL.md)。通用请求、兼容GET命令和SQL Lab参数工具使用同一原Cookie并由Superset核权限；写请求保留CSRF/Referer，SQL类型、语法及执行权限由Superset和数据库判断，具体见引用；普通非管理员在隔离 Linux 中通过，该owner接线的生产、Agent/代登录、其他业务API及宿主结果分别验收。失败保留无权、身份错误、需交互等分类，不自动改用下述 JWT/login2 或浏览器 Cookie。

### 认证（两步 JWT）

仅在明确选择JWT入口时，先通过login接口取得access_token，后续请求携带Bearer Token；该入口不作为员工CLI SSO的默认流程：

```bash
# Step 1: 获取 JWT Token
export SUPERSET_TOKEN=$(curl -s -X POST "$SUPERSET_URL/api/v1/security/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$SUPERSET_USERNAME\",\"password\":\"$SUPERSET_PASSWORD\",\"provider\":\"db\"}" \
  | jq -r '.access_token')

# Step 2: 后续所有请求携带 -H "Authorization: Bearer $SUPERSET_TOKEN"
```

> Token 有效期约 1 小时，过期后重新执行 Step 1。

### 认证（login2：Superset 里为 agent 创建的账号密码）

给 agent 用的服务账号（在 Superset 里创建、有本地密码）通过 `/login2/?next=...` 表单登录建立浏览器会话，完整契约与安全探针见 [login2 会话认证](references/login2-session.md)：保留登录页 CSRF、`Referer`、`User-Agent` 与同一个 cookie jar，以「目标页和目标 API 可读」作为成功判据。**login2 登录失败会重定向到 `/login/`**——那是 SSO 入口，是失败信号而不是可行路径；先核对用户名/密码是否同一服务账号的配对，不要据此判定密码失效。

个人用户不走 login2。员工 CLI 原 SSO 使用上面的独立入口；人工网页登录仍按 web-access 流程处理，不复制浏览器凭据给新 CLI。

### API 参考

API 用法通过 Context7 MCP 查询或访问 Swagger (`https://superset-us.addx.live/swagger/v1`)。

### 数据安全红线

- 分析查询默认使用只读SQL，并按任务需要选择时间范围和返回行数，通常使用 `LIMIT 1000`；工具不自动补写LIMIT或将1000作为本地权限上限。
- 用户明确授权的数据或结构变更按原API合同执行；Superset及数据库检查实际执行权限，不用客户端SQL关键词匹配代替授权。没有变更授权的分析任务不能自行执行DDL/DML。
- PII 字段（手机号、邮箱、身份证号）在结果中必须脱敏展示
- 大表查询必须加分区过滤条件（如日期分区），避免高额计算成本

### SQL Lab API 长查询（同步超时与异步轮询）

程序化执行 SQL 时，同步接口约 280s 会被断连（socket 超时）。重查询走 runAsync 轮询：

1. `POST /api/v1/sqllab/execute/`，body 带 `"runAsync": true` → 返回 `query.queryId`（state=pending）
2. 轮询 `GET /api/v1/query/<queryId>` → `result.status` 变 `success` 后取 `result.results_key`
3. 取结果 `GET /api/v1/sqllab/results/?q=(key:'<results_key>')`（注意 `q` 是 rison 编码，直接 `?key=...` 会报 400）

两个易踩的坑：POST 除 Bearer Token 外还必须带 `X-CSRFToken`（先 GET `/api/v1/security/csrf_token/`）和会话 Cookie；所有 sqllab 请求必须带 `Referer: $SUPERSET_URL/sqllab/`，否则 400 "The referrer header is missing"。

### 新建 Chart / Dashboard 分区规则

- **创建前必须确认真实分区字段** — 新建 Chart 前，先通过 DataHub / Data Search、Dataset 元数据或数据库元数据确认每张源表的分区字段及分区表达式；新建 Dashboard 时，其包含的每个 Chart 都必须通过此检查
- **不确定时检查真实 DDL** — 表执行 `SHOW CREATE TABLE <table>`；View 执行 `SHOW CREATE VIEW <view>` 找到底层源表，再对底层表执行 `SHOW CREATE TABLE`。不得根据 `dt`、`created_at` 等字段名猜测分区字段
- **每张源表必须独立过滤** — Dataset SQL 中 JOIN、UNION、CTE 涉及的每张物理源表都要使用各自的分区字段限制扫描；只在最外层过滤或添加 `LIMIT` 不能替代分区过滤
- **过滤必须进入实际查询** — 分区条件必须写入 Dataset SQL 或 Chart 保存的过滤条件，并使用有上下界的有限时间范围；创建后通过 Chart data 查询验证条件实际生效
- **分区字段因表而异** — 必须使用 DDL / 元数据确认出的实际分区字段，不得把一个表的字段照搬给其他表。例如：若某埋点事件表的 DDL 显示按 `days(dvce_created_tstamp)` 分区，则使用 `dvce_created_tstamp >= TIMESTAMP '2026-07-22 00:00:00' AND dvce_created_tstamp < TIMESTAMP '2026-07-29 00:00:00'` 限制扫描；其他表按各自的真实分区字段过滤
- **无法确认或无法过滤时停止创建** — 分区字段、底层源表或有效过滤条件尚未确认时，不得继续创建 Chart / Dashboard

### DataHub 联动

数据资产元数据（表/列/血缘）优先通过 DataHub / Data Search MCP 查询，Superset 中的 Dashboard/Chart 在 DataHub 中有元数据注册。

### 数仓表名溯源（业务库 ↔ 数仓映射）

用户问"某业务库表在数仓叫什么 / 数仓完整表名是什么"，或"这个 `ods_xxx` 数仓表是从哪个业务库源表同步来的"——这类业务库表 ↔ 数仓表的映射不在 Superset，而在 NocoDB `data_sync.jobs`（每条入仓同步任务都记录了 `source_table_name` + 源连接 → `dest_database.dest_table`）。用 **nocodb skill 的「查询数仓映射关系（业务库表 ↔ 数仓表，只读）」** 章节做双向查询，拿到数仓全名后再回 Superset SQL Lab / Dataset 查。

> **本节依赖 nocodb skill。** 若它不在你当前可用的 skills 列表里（用户本地没装），先引导用户安装本项目（同一仓库）的 nocodb skill 再继续：Claude Code 用 `/plugin install addx@addx`（没加过 marketplace 时，按本仓库 README「快速开始」先加 `addx` marketplace）；其它平台用 `npx skills add <本仓库 git 地址> --skill nocodb`（git 地址见本仓库 README）。装好并 reload 后再走上面的查询。

> 该查询需账号有 NocoDB `data_sync` 项目权限。没有就联系**数据团队同学邀请你进项目**，再到 https://nocodb.addx.live （头像 → API Tokens）自己生成 token；数据同学只负责拉你进项目，不代查。

### Dashboard 创建红线

- **Dashboard 创建后必须验证** — 不能只检查 API 返回 200，必须验证 chart 数据能正常返回（见"Dashboard 创建与验证"章节的验证清单）
- **viz_type 不能硬编码** — 每个 Superset 实例注册的 viz_type 不同，必须先从已有的正常 Dashboard 获取白名单
- **position_json 的 UUID 必须匹配真实 chart** — 从 GET /api/v1/chart/{id} 获取 uuid 字段，禁止伪造

### 常见工作流

- **Dashboard 浏览：** 列出 Dashboard → 按标题/标签筛选 → 查看详情获取 Chart 列表 → 逐个查看 Chart 数据源
- **即席查询：** 列出数据库连接 → 选择目标 database_id → 执行 SQL → 查看结果
- **数据资产审计：** 列出 Dataset → 检查 columns 和 metrics → 确认数据源连接状态

### Dashboard 创建与验证

#### 创建流程（五步）

```
Step 1: 发现已注册的 viz_type
  GET /api/v1/dashboard/{known_working_id}/charts
  → 提取所有 viz_type 值 → 构建白名单
  ⚠ 每个 Superset 实例注册的 viz_type 不同，不能硬编码。
    常见可用: table, big_number_total, echarts_timeseries_bar
    常见不可用: dist_bar, pie, echarts_bar, echarts_pie, echarts_funnel

Step 2: 确认分区并创建 Dataset
  → 确认每张源表的真实分区字段；不确定时执行 SHOW CREATE TABLE/VIEW
  → Dataset SQL 为每张源表添加各自的分区过滤，不得照搬其他表的字段
  POST /api/v1/dataset/ with database, schema, table_name

Step 3: 创建 Chart（只使用白名单内的 viz_type）
  POST /api/v1/chart/ with params 必须包含 datasource 字段
  params JSON 示例: {"datasource": "{dataset_id}__table", ...}

Step 4: 创建 Dashboard 并设置 position_json
  POST /api/v1/dashboard/
  ⚠ position_json 中的 chart UUID 必须匹配真实值：
    先 GET /api/v1/chart/{id} 获取 uuid 字段，再填入 position_json

Step 5: 验证（必须执行，不可跳过）
  见下方"验证清单"
```

#### 验证清单（每次创建 Dashboard 后必须执行）

```python
# 创建 Dashboard 后必须逐项验证，不能仅凭 API 返回 200 就认为成功
CHECKS = [
    "all physical source tables have confirmed partition fields",      # 已确认每张物理源表的分区字段
    "dataset SQL or chart filters use every source partition field",   # 每张源表均有分区过滤
    "partition predicates match SHOW CREATE TABLE/VIEW metadata",       # 过滤字段与真实 DDL / 元数据一致
    "viz_type in whitelist",                                      # viz_type 在白名单内
    "params contains datasource: '{id}__table'",                  # params 包含 datasource
    "query_context is not null",                                  # query_context 非空
    "POST /api/v1/chart/data with query_context returns data",    # chart 能返回数据
    "no duplicate labels (x_axis ∩ groupby = ∅)",                 # 无重复标签
    "position_json chart UUIDs match GET /api/v1/chart/{id} UUIDs", # UUID 匹配
    "GET /api/v1/dashboard/{id}/charts returns expected count",   # chart 数量一致
]
```

#### 常见陷阱

| 问题 | 症状 | 修复 |
|------|------|------|
| 未注册的 viz_type | "Item with key X is not registered" | 先从已有正常 Dashboard 获取白名单 |
| params 缺少 datasource | Chart 显示空白 | 在 params 中添加 `"datasource": "{id}__table"` |
| position_json 使用伪造 UUID | "no chart definition" | 通过 GET /api/v1/chart/{id} 获取真实 UUID |
| x_axis + groupby 重叠 | "Duplicate column/metric labels" | echarts_timeseries_bar 使用 `groupby: []`，仅设 x_axis |
| 缺少 query_context | Chart 不渲染数据 | 显式设置 query_context，或在 Explore 界面打开并保存 |
| echarts_bar 与 echarts_timeseries_bar 混淆 | viz_type 注册错误 | 使用 `echarts_timeseries_bar`，`echarts_bar` 通常未注册 |

#### 验证 API 模式

```bash
# 创建 Dashboard 后执行以下验证循环：

# 1. 检查 viz_type 是否在白名单内
for chart_id in $CHART_IDS; do
  viz=$(curl -s -H "Authorization: Bearer $SUPERSET_TOKEN" \
    "$SUPERSET_URL/api/v1/chart/$chart_id" | jq -r '.result.viz_type')
  # assert viz in WHITELIST
done

# 2. 检查 chart 数据能否正常返回
for chart_id in $CHART_IDS; do
  qc=$(curl -s -H "Authorization: Bearer $SUPERSET_TOKEN" \
    "$SUPERSET_URL/api/v1/chart/$chart_id" | jq '.result.query_context')
  # query_context 不能为 null
  result=$(curl -s -X POST -H "Authorization: Bearer $SUPERSET_TOKEN" \
    -H "Content-Type: application/json" \
    "$SUPERSET_URL/api/v1/chart/data" -d "$qc")
  # assert result[0].data 非空
done

# 3. 检查 Dashboard 包含所有预期 chart
charts=$(curl -s -H "Authorization: Bearer $SUPERSET_TOKEN" \
  "$SUPERSET_URL/api/v1/dashboard/$DASH_ID/charts" | jq '.result | length')
# assert charts == expected_count
```

## Examples

### Bad

```bash
# 无 LIMIT 全表扫描 — 超时 + 高额查询成本
{"database_id": 1, "sql": "SELECT * FROM huge_events_table"}

# 假设 DDL 显示该表示例按 days(dvce_created_tstamp) 分区：仅过滤业务时间字段无法保证分区裁剪
{"database_id": 1, "sql": "SELECT event_name, collector_tstamp FROM analytics.dwd_base_event_hi WHERE collector_tstamp >= TIMESTAMP '2026-07-22 00:00:00' LIMIT 500"}

# 未获变更授权的分析任务擅自执行 DDL
{"database_id": 1, "sql": "DROP TABLE user_data"}
```

### Good

```bash
# 示例：DDL 已确认该表按 days(dvce_created_tstamp) 分区，因此使用有界 dvce_created_tstamp 过滤和 LIMIT
{"database_id": 1, "sql": "SELECT event_name, collector_tstamp FROM analytics.dwd_base_event_hi WHERE dvce_created_tstamp >= TIMESTAMP '2026-07-22 00:00:00' AND dvce_created_tstamp < TIMESTAMP '2026-07-29 00:00:00' LIMIT 500", "schema": "analytics"}
```

### 服务账号来源与两端验证

使用用户明确指定的 Agent 环境文件时，仅在所在机器进程内读取 Superset 所需字段，不打印或复制整个文件，不执行文件里的 shell 代码。实际 `SUPERSET_USER`/`SUPERSET_USERNAME` 必须先与独立的 `SUPERSET_EXPECTED_USER` 比较；不能把 expected 值先赋给实际用户名再比较。SSH 登录 shell 的默认账号不代表指定 Agent 账号。

保持已有 login2 表单流程：先核验实际账号与预期身份，再以目标页及 `/api/v1/me/` 的真实响应确认登录。密码尽量留在凭据来源机器的进程中；需要跨机器使用会话时，通过加密、受控通道在进程内交接，不落盘或输出。分别验证本机和远端的目标身份及只读结果。原生 HTTP 消费、端口转发租约和浏览器身份是不同验证项，只记录实际完成的项。

### Cookie 与受限隧道闭环

两端直连成功不代替隧道验收。需要 tunnel 模式时，使用本任务隔离的 SSH 连接，将远端 loopback 转发到本机 loopback 的固定平台只读适配器；只允许明确的 GET 路径，固定 origin、预期身份与资源范围，用短时随机租约及本次平台 Cookie 校验请求。Cookie 只经受控 stdin/加密通道交接，不进入 URL、日志或配置文件。必须在远端发起真实请求、观察适配器实际转发，并与本机身份及业务结果比较。

SSH multiplex 控制 socket 路径要短：系统临时目录加 SSH 随机后缀可能超过 macOS Unix socket 长度限制。使用短路径的私有临时目录，不改全局 SSH 配置；避免继承用户已有转发。清理时终止本任务 SSH/适配器进程并删除临时控制目录，以转发端口已无监听作为证据；重新 bind 失败可能只是 TIME_WAIT，不能直接判为残留隧道。清理探针不携带 Cookie，也不额外调用已明确跳过的撤销后拒绝测试。

## 平台服务协作

- 规划入口 `data` / `@data-desk`，专业分流 `bi`。待正式绑定及验收。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
