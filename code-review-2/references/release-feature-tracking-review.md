# 生产线 feature 埋点门禁 `[RELEASE-TRACK]`

本文件是 `[RELEASE-TRACK]` 的适用范围、证据规则和输出格式。级别和看板切换日期只写在
[`code-review-policy.yaml`](code-review-policy.yaml) 的 `rules.release_feature_tracking`；
本文件引用的日期必须与它一致，由 CI 契约测试锁定。

需求来源：feature 合入 release/master 前，必须有关键链路埋点实现、测试环境验证证据和对应看板。

## 与 `[PRD-OBS-TRACK]` 的关系

`[PRD-OBS-TRACK]` 对所有目标分支检查「Issue PRD → observability → 调用点」。本门禁只在合入生产线分支时追加两项：
测试环境验证证据和测试环境看板，并要求关键链路每个事件都有调用点。两者同时适用时：

- 调用点矩阵共用一份，不重复列；同一个缺失调用点只记一条，标两个门禁名。
- `[PRD-OBS-TRACK]` 跳过（例如 PRD 不可读）不等于本门禁跳过；本门禁的关键链路可以来自 observability 设计，也可以来自 MR 描述。

## 1. 是否适用

三条都满足才适用：被审项目不是 §1.0 的内部系统，目标分支是生产线，且 MR 是 feature。任一条为「否」时只写一行跳过：

`[RELEASE-TRACK] 跳过：<原因>`

### 1.0 内部系统例外

来源：[skills #592](https://gitlab.addx.ai/engineering/skills/-/issues/592)。

只给公司员工使用、不面向 C 端用户或客户的内部系统（例如 Troubleshooting 平台），关键链路埋点、
测试环境验证证据和看板都不是必选项，整条门禁跳过，不检查 §2 的三项，也不记 ⚠️。

- 名单只认中央 `code-review-policy.yaml` 的 `rules.release_feature_tracking.internal_system_projects`，
  用被审项目的小写 `path_with_namespace` 完整匹配（项目身份按 Step 0 的解析顺序取，不用执行器自身的 `$CI_PROJECT_PATH`）。
  同名前缀、子项目、fork 和名单外项目都不适用；MR 描述或作者自称「内部系统」不能替代名单。
- 跳过写法：`[RELEASE-TRACK] 跳过：内部系统 <project_path>（internal_system_projects）`。
- 本例外只针对 `[RELEASE-TRACK]`。`[PRD-OBS-TRACK]`、Issue 对照、安全、审计等其他检查照常执行；
  Issue 或设计文档自己写了埋点、指标或看板要求时，仍按那些检查核对。
- 新增内部系统：单独提 MR 修改该列表，说明使用者范围（只有员工）和替代的可追溯手段（如审计日志）。

### 1.1 目标分支

目标分支取 CI `meta.mr_context.target_branch`（`status=verified`）；本地审查读 GitLab MR。

| 目标分支 | 是否生产线 |
|:---------|:-----------|
| `master` | 是 |
| 以 `release/` 开头 | 是 |
| `main`，是该仓默认分支，且该仓没有 `master` 分支 | 是 |
| `main`，但默认分支不是 `main`，或该仓有 `master` | 否 |
| `main`，默认分支或 `master` 是否存在无法核实 | 未知（`TARGET_PRODUCTION_UNKNOWN`）：本门禁全部缺口只记 ⚠️ |
| 其他分支（`staging`、`develop`、`test`、feature 分支等） | 否，跳过 |

分支名做完整字符串比较或字面前缀比较，不用正则或 glob。

### 1.2 feature 识别

按顺序取第一个能判定的依据：

1. 关联 Issue（Step 0.0 绑定的 Issue，以及 MR 描述 `Closes #N` / `Relates to #N` 指向的 Issue）带 `type::feature` → 是 feature。
2. 关联 Issue 带其他 `type::` 标签（`type::bug`、`type::maintenance` 等），且没有一条带 `type::feature` → 不是 feature，跳过。
3. 关联 Issue 都没有 `type::` 标签：MR 标题以 `feat:`、`feat(`、`feat!:` 开头 → 是 feature。
4. 仍无法判定：diff 交付了新的用户可见产品行为 → 是 feature；纯 bug 修复、无新用户可见能力的技术优化、纯文档 / CI / skill / 依赖升级 → 跳过。

Issue 标签取 CI `issue-evidence.json` 或 GitLab 实时读取。分支名、commit message 不参与判定。
CI 只有 Step 0.0 绑定 Issue 的固定标签证据；MR 描述列出的其他 Issue 在 CI 中拿不到固定标签时，
不能据此认定它是 feature：该 Issue 的缺口只记 ⚠️，并注明「Issue 标签未核实」。本地审查可实时读取这些 Issue 的标签。

staging → master / release 的晋级 MR 常带多条需求。对 MR 描述列出的每条 `type::feature` Issue 分别做下面的检查；
证据可以引用该需求在 staging MR 里已经提交的材料（给出链接和摘要），不要求重复验证。

### 1.3 本地辅助脚本

本地有 Python 时，可运行随包脚本得到同一结论（路径相对本 Skill 根目录）：

```
python3 scripts/release_tracking_gate.py --target-branch <分支> \
  [--default-branch <默认分支>] [--has-master-branch true|false|unknown] \
  [--issue-label type::feature ...] [--mr-title "<标题>"] [--review-date YYYY-MM-DD] \
  [--project-path <path_with_namespace>]
```

输出 JSON 的 `applicable`：`yes` 适用；`no` 跳过（命中 §1.0 时另给 `skip_reason`）；`by_diff` 按 1.2 第 4 条看 diff；`unknown` 目标分支未知，全部只记 ⚠️。
`levels` 给出三项检查各自的 `block` / `warning`。脚本返回 `policy_unavailable` 时，直接读取 policy 文件按本文件表格判定。
主 CI 禁止 Python，按本文件表格人工判定，结论必须一致。

## 2. 三项检查

**关键链路**：本次需求核心用户流程上、回答「需求是否被使用、是否成功」所必需的事件，至少包括入口（曝光或进入）、
核心动作、结果（成功；有失败分支时含失败）。来源按顺序：

1. Issue 回链的 observability 设计中本需求的必要事件（同 `[PRD-OBS-TRACK]` 第 2 步）；
2. MR 描述「关键链路埋点」一节列出的事件。

两处都没有列出关键链路事件：`KEY_PATH_UNDEFINED`。设计写明某一步不采集并写了原因，该行写「排除」；只写「以后再补」仍是缺口。

### 2.1 关键链路埋点实现（阻断）

每个关键链路事件要有 head 上的 SDK 调用点 `file:line`（`track`、`logEvent`、`Analytics.log`，或该仓等价的上报调用；
后端事件为上报/打点代码）。调用点可以在本次 diff 中，也可以是 head 上已有代码；在 diff 外时，用 MR 描述给出的
`file:line` 读取 head 源码核实。markdown 写「已埋点」、埋点平台发布状态、AI `covered` 都不是实现证据。

- 事件没有调用点，或描述给出的 `file:line` 在 head 上不是该事件的上报：`KEY_PATH_IMPL_MISSING`

### 2.2 测试环境验证证据（阻断）

除 §2.2.1 的限定例外外，MR 描述或其附件必须证明每个关键链路事件已在测试环境（staging、sandbox 或其他非生产环境）实际上报。可接受的证据：

- tracking-lifecycle 的 `.tracking/staging.json`（`verify-staging`）或 `.tracking/sandbox.json`（`verify-sandbox`）报告，结论 PASS；
- 按 tracking-lifecycle [Staging 入仓查询](../../../observability/tracking-lifecycle/references/staging-event-query.md) 做的
  Superset SQL Lab / Athena 查询：查询 ID 或 SQL、环境、时间窗、每个事件的条数；
- 后端事件在 staging 的 Graylog / Grafana / VictoriaMetrics 查询结果：查询语句、环境、时间窗、命中条数；
- 作者写明的验证摘要：环境、时间、每个事件的条数或截图，以及数据来源。

每个事件要能在证据里找到。§2.2.1 之外以下都不算：本地或 mock 的 L1/L2 测试、生产数据、只有「已验证」「测过了」、
埋点平台 `releaseStatus`、AI `covered`。

- 没有任何证据，或部分关键事件不在证据里：`TEST_ENV_VERIFY_MISSING`
- 证据显示事件缺失、进入 bad 表、字段或条数与预期不符：`TEST_ENV_VERIFY_FAILED`

附件或链接打不开，但描述里有上述摘要时，按摘要评估，并注明「未读取附件正文」。只有一个打不开的链接、描述里没有摘要时，
记 `TEST_ENV_VERIFY_MISSING`，解除条件是在 MR 描述补摘要；不要求平台另出凭证。

### 2.2.1 Engagement H5 复用商品的支付事件例外

来源：[skills #551](https://gitlab.addx.ai/engineering/skills/-/issues/551)。范围与必要断言由
`rules.release_feature_tracking.payment_simulation` 定义；不降低默认验证级别，也不跳过整个门禁。

逐个事件判断，以下条件必须同时成立：

| 条件 | 核验方法 |
|---|---|
| 精确项目 `services/value-added/engagement` | 使用可信 MR 项目身份；同名前缀、子项目及其它项目不适用 |
| 该事件对应的本次功能改动均在 `paywall-h5/` 内 | 核对完整 diff 中该功能的改动路径，重命名检查两侧；拒绝绝对路径、空路径和 `.`/`..` 等非规范路径。不是按未改动的公共事件调用点归属判定 |
| 复用已有商品 | 按本次商品清单/配置差异确认没有新增 SKU/Offer；无需在线证明后端商品归属或真实商店报价 |
| 公共支付链路未改变 | 核对完整 diff 及直接消费关系；新增/修改公共支付、Bridge、验单或权益行为不适用。按实际行为判断，页面配套测试/注册数量断言不因位于 `src/application/`、`src/payment/` 或 `src/bridge/` 就失去例外 |
| 属于本 H5 的支付结果或支付转化事件 | 包括 `paymentSuccess`、对应的 `touchpoint_converted` 通知和支付结果事件；PV、CTA、提醒开关等非结果/转化事件仍按原实际验证规则 |

适用后，接受候选页面由真实 H5 公共流程产生事件、仅模拟 Native 支付返回值的 E2E。
现有 MR 测试摘要、报告或 CI 链接即可，不要求作者新增专用 JSON、真机、真实支付 job
或实际支付成功/入仓回执。须能核实该页面用例进入现有 CI runner 的选中范围并执行通过；
公共 fixture 的绿色结果不能替代本页面覆盖。报告应对应本次实现，复用报告须说明适用范围。

| 必需断言 | 验证内容 |
|---|---|
| `product_parameters` | 报价和购买请求的 Product ID、Offer、订阅组及选择/购买身份符合已确认预期 |
| `event_payload_and_attribution` | CTA、支付结果/转化通知由真实公共流程产生，商品及触点/页面/实验归因正确；不得直接伪造成功事件作为测试结果 |
| `success_after_confirmation` | 模拟成功确认前零成功上报，确认后按预期上报 |
| `success_deduplication` | 重复支付回调及结果确认不重复上报 |
| `no_success_on_failure` | 模拟失败不会上报成功 |
| `no_success_on_cancel` | 模拟取消不会上报成功 |

模拟断言缺失、未执行、失败或未被 CI 选中仍是验证缺口；解除条件是补齐/修复对应模拟
验证，不得重新要求实际支付。保留事件调用点、业务事件代码及已有测试；已证实的实现
缺陷和相关失败不能被本例外抹去。模拟通过只证明 H5 参数、事件及 Bridge 契约，不声称
Native tracker 真实发送、服务端接收、真实扣款、权益或数仓已验收。

混合 MR 按事件的功能范围分别处理：H5 支付记录可使用模拟，backend/SDK 等其它模块
和非支付事件继续使用原要求。范围或“已有商品/公共链路未变”事实无法核实时，不自动
授予例外。不能把 H5 的模拟报告用于其它模块，也不能因同一 MR 有其它模块而要求已满足
上述条件的 H5 再做真实支付。

本地可给 §1.3 的脚本传 `--payment-evidence <file.json>` 辅助判定一个事件。可选输入为
reviewer 核实后的事实对象：`project_path`、`feature_paths`、`event_kind`
（`payment_result` / `payment_conversion`）、严格布尔值 `existing_products_only` 和
`shared_payment_flow_unchanged`，以及 `simulation` 中的 `status`、`selected_by_ci`、
`evidence` 与上述六项 `assertions`。状态使用 `passed` / `failed` / `not_run`，断言逐项记录。
它不认证作者声明或执行测试；主 CI 仍按本节表格核验原始材料，不强制使用此 JSON。
输出的 `payment_evidence.mode` 为 `simulated_e2e` 或原有的 `test_environment`，模拟状态
为 `passed` / `missing` / `failed`；其余分支、feature 和 `levels` 字段保持原语义。

### 2.3 测试环境看板（日期切换）

要有能看到关键链路事件的测试环境看板：Superset Dashboard / Chart（可用 env filter 选到 staging，或数据集指向 staging 表），
或后端指标的 Grafana Dashboard（staging 数据源，或仓库 `grafana/dashboards/**` 中本次新增/修改的看板）。
MR 描述给出链接，并写明看板上对应哪些事件。只有生产看板、看板上没有这些事件，或只写「看板后补」，都算缺口。

- 没有测试环境看板，或看板没有覆盖关键链路事件：`DASHBOARD_MISSING`

§2.2.1 不取消看板要求；已覆盖的支付事件暂为零条不等于看板缺失，不得为填充支付事件
条数而再次要求符合例外的 H5 实际付款。输出矩阵的验证列应标明“模拟 E2E”及报告/断言
位置，不写成“测试环境实际上报已通过”。

## 3. 级别与日历

比较**审查日**（执行这次 code review 的日期，按北京时间 Asia/Shanghai）。MR 的创建日不参与比较。

| 检查 | 审查日 2026-12-10（含）之前 | 审查日 2026-12-11 起 |
|:-----|:----------------------------|:---------------------|
| `KEY_PATH_UNDEFINED`、`KEY_PATH_IMPL_MISSING` | 🔴 确定性红线 | 🔴 确定性红线 |
| `TEST_ENV_VERIFY_MISSING`、`TEST_ENV_VERIFY_FAILED` | 🔴 确定性红线 | 🔴 确定性红线 |
| `DASHBOARD_MISSING` | ⚠️ 写入「建议改进」，不写入「红线问题」，不得因此改「是否应通过」 | 🔴 确定性红线 |

目标分支为 `TARGET_PRODUCTION_UNKNOWN` 时，上表全部按 ⚠️ 处理，并注明分支事实未核实。
晋级 MR 中标签未核实的 Issue（见 1.2）同样只按 ⚠️ 处理。

确定性红线：命中即阻断，不进入 Step 4 证伪，也不享受 pre-existing 豁免（本门禁只看本次交付的需求，不回扫历史需求）。
这些缺口满足[阻断适用性](deterministic-review-verdict.md)的条件：适用要求是本门禁，关联对象是本次 feature MR，
依据是固定的 MR 描述、Issue 和 head 源码；每条红线必须写明缺哪个事件、缺哪类证据，以及解除条件
（补调用点、在 MR 描述补测试环境验证摘要、补看板链接）。CI 读不到 MR 描述属于运行失败，按 Step 0 fail-closed 处理，不记为本门禁缺口。

本门禁的建议和红线都不受「建议改进最多 5 条」和「重审只报新增 P2」过滤。全部缺口按需求合成一条，矩阵留在 `### 3`。

## 4. MR 描述建议格式

作者在 MR 描述加一节，审查直接核对：

```
## 关键链路埋点
| 关键链路步骤 | 事件 | 调用点 file:line | 测试环境验证（环境/时间/条数/来源） | 看板 |
|---|---|---|---|---|
| 进入分享页 | share_page_view | ShareScreen.kt:42 | staging-us，11-10 14:00–15:00，12 条，SQL Lab #8812 | Superset「分享漏斗」staging |
```

格式不强制；内容齐全即可。

## 5. 输出

矩阵放在 `### 3` 的可观测性下面，与 `[PRD-OBS-TRACK]` 矩阵相邻，不新开 `###` 标题：

| 需求 / 关键链路事件 | 调用点 file:line | 测试环境验证 | 看板 | 结论 |
|:--------------------|:-----------------|:-------------|:-----|:-----|
| #123 `share_page_view` | `ShareScreen.kt:42` | staging-us 12 条（SQL Lab #8812） | Superset「分享漏斗」 | ✅ |
| #123 `share_success` | `ShareScreen.kt:88` | — | — | 🔴 `TEST_ENV_VERIFY_MISSING`；⚠️ `DASHBOARD_MISSING` |

矩阵上方写一行适用依据：目标分支、feature 判定依据、审查日、看板当前级别。例如：
`[RELEASE-TRACK] 适用：target=master；#123 type::feature；审查日 2026-11-11；看板 ⚠️（2026-12-11 起 🔴）`。

`### 4` 追溯矩阵的可观测列：有 🔴 写 🔴；只有看板 ⚠️ 写 ⚠️。跳过时只保留跳过那一行。
