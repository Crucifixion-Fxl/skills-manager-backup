# 全阶段确定性评审结论

代码变更同时适用 [跨仓库源码依赖专项](cross-repository-source-dependency-review.md)。
该中央政策在生效后对固定 head 的 confirmed 活跃存量源码依赖同样阻断，属于明确的
确定性政策适用范围，不享受仅新增行/pre-existing 豁免；宽限期仅告警。
这不改变 confirmed-only、未知/partial 结果、取证权限或复用上游证据的规则。

[Git submodule 依赖专项](git-submodule-dependency-review.md) 的 confirmed 机制依赖
按 `rules.git_submodule` 的可信时间分级：宽限期仅告警，生效后代码变更中的存量也阻断。
不能按“只装接口/制品、未改该行、未初始化”豁免；候选/未知不进红线，纯文档只报告。

## 全局政策

本政策适用于本地审查和 CI 审查，包括截止前后所有阶段。若旧规则把 P0 `uncertain` 候选、证据访问失败或覆盖不完整本身视为阻断，以本政策为准；这些状态仍须如实报告，门禁结果按固定事实判定。领域专项中的确定性规则仍适用，但须确认其范围匹配且当前事实满足规则。

只有以下情况会阻断审查：

- 已确认红线：固定证据支持该问题，并且问题与当前变更相关，或确定性规则确实适用于当前变更。
- 确定性阻断缺口：固定事实指出已修改的路径和行为，证明存在影响本次变更的直接风险，引用必须满足的具体要求，并给出固定解阻证据及可解除该问题的结果。
- 独立的基础材料或执行错误：diff 或必要输入不可读、审查尚未开始、缺少有效根结果，或运行、渲染、发布失败。应如实报告错误；不能把它们伪装为通过结果或产品缺陷。

`uncertain` 发现不是红线。依赖或源码不可访问、仓库搜索不完整、缺少上游审查或测试回执、宽泛产品基线未知，默认都只是限制。不能只因证据不可用、工作未完成、搜索不完整或工具报错而阻断。只有固定事实满足上面的条件，证明限制与当前 diff 直接相关且能指出具体解除条件，才可将其升级为阻断缺口。

审查已经开始且只剩非阻断限制时，应使用如实的有条件通过。保留真实已审范围、`required_review_complete=false`、每条相关 `incomplete_reasons`，以及标为 nonblocking 的剩余检查；评分用 `N/A`。不得声称源码覆盖、仓库搜索、测试执行或回执收集已经完整。即使局部审查已发现 confirmed 红线，仍须拒绝通过并保留该红线；其余未完成范围也应继续记录。

## 先看 diff 与复用依赖证据

先检查当前 diff，以及本次改动涉及的依赖版本、接口、接线方式、构建解析和运行时行为。只有当上游审查或测试回执对应相同固定版本和相关行为时才复用其结论；本 MR 修改的集成方式仍须审查。默认不重复审查整个 SDK。

例如，升级依赖并由作者声称“修复了权限生命周期”，但没有收到上游审查归档或测试回执，这些事实本身不能证明应用当前路径存在风险，也不能单独阻断。应先检查固定锁定版本和本 MR 的实际调用。若未发现被移除的 API、锁文件摘要冲突或未满足的强制契约，就把缺少上游材料作为非阻断限制。

相反，若固定锁文件绑定到 SDK `2.0`，该版本的固定 API 明确移除了 `onPermissionResult`，而当前 diff 中的调用仍向该 API 传入此参数，则有固定事实证明版本和实际调用不兼容。这是已确认红线，应拒绝通过；不需要为了补充证明而重复审查 SDK 全部实现。若缺少的只是确认此 API 是否用于当前改动的固定调用证据，则只有在能指出该改动造成的直接影响和具体解除条件后，才把剩余项标为 blocking gap。

## CI 结果能力

可信 CI 仅在对当前加载的 Skill revision 协商 `deterministic-review-verdict/v1`，并启用 bounded execution 与 `ci-review-assessment/v1` 后，才可在任意阶段提交 partial conditional。可信提交器传入 `ciAssessmentEnabled=true` 和 `deterministicVerdictEnabled=true`；渲染器及提交器使用 `--ci-assessment --deterministic-verdict`。模型输出中的字段、环境变量或截止声明都不能自行启用该能力。

结果使用 `ci_assessment.required_review_complete=false`、非空 `reviewed_scope`、`incomplete_reasons` 和非空 `remaining_checks`；每项 remaining check 均为 `blocking=false`。结论为 `有条件通过`，评分为 `N/A`，`should_pass=true`，且 `red_lines` 为空。若 partial 审查发现 confirmed 红线，则应拒绝通过并保留已审范围、红线和其余 coverage 缺口。

每个 `blocking=true` 的 remaining check 还必须包含以下六个结构化字段：

| 字段 | 必须表达的事实 |
|---|---|
| `changed_path` | 当前固定 diff 中实际修改的路径。 |
| `unresolved_question` | 会影响本 MR 判断的具体正确性或安全问题。 |
| `required_by` | 适用的具体要求或评审门禁及其可信来源。 |
| `fixed_evidence` | 固定源码/版本身份，以及关联修改路径与风险的实际观察事实。 |
| `clearance_condition` | 可解除该问题的固定证据和具体结果。 |
| `stage` | `source_semantics`、`current_security`、`l3_release` 或 `product_baseline` 之一。 |

合同只校验这些字段存在且非空。字段填写本身不能证明因果关系；审查者仍须依据固定事实判断。`blocking=true` 的检查不能通过。审查已开始、没有阻断检查的 partial 结果必须使用上述有条件通过格式。审查尚未开始或基础材料/执行链失败时，仍按独立错误处理。

旧 `deadline-review-verdict/v1` 为滚动升级保留原有语义，仅在截止后可用。新接入应使用本确定性能力，截止时间不改变阻断门槛。
