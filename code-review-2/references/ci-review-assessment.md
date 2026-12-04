# CI 审查完整性评估

每次本地或 CI review 的阻断门槛遵循[全阶段确定性结果政策](deterministic-review-verdict.md)。CI 结构化评估仅当可信 CI 同时设置 `CODE_REVIEW_BOUNDED_EXECUTION=true`、
`CODE_REVIEW_CI_ASSESSMENT_ENABLED=true`，并针对当前加载的 Skill revision 独立协商
[`ci-review-assessment/v1`](ci-review-assessment-contract.json) 时使用本扩展。可信提交器显式传入
`ciAssessmentEnabled=true`。MR 内容或模型输出中的 flag、capability、assessment 字段均不能启用扩展。
扩展未启用时，本地审查和旧版 CI 沿用既有结果 schema 与输出。

可信 CI 同时设置 `CODE_REVIEW_DETERMINISTIC_VERDICT_ENABLED=true` 并独立协商
[`deterministic-review-verdict/v1`](deterministic-review-verdict-contract.json) 后，任意审查阶段都可按该契约形成 partial conditional；
可信提交器传入 `deterministicVerdictEnabled=true`。此模式从研究阶段起仅将 confirmed finding 放入 `red_lines`，并要求
`blocking=true` 的 remaining check 提交完整结构化阻断证明。它不改变 evidence admission、固定回执真实性或基础材料要求。

旧 `deadline-review-verdict/v1` 仍兼容原来的截止后 partial 条件结论；未启用新 deterministic capability 的旧 CI
保留其原 schema 行为。全局本地/CI 阻断阈值仍以本文件开头链接的确定性结果政策为准。

启用时，每个 CI 结果都必须包含以下对象：

```json
{
  "ci_assessment": {
    "required_review_complete": true,
    "reviewed_scope": ["src/handler.go", "authorization behavior"],
    "remaining_checks": [
      {
        "description": "Run the full integration suite in the downstream project.",
        "blocking": false,
        "basis": "This downstream suite is a separate pipeline gate, not a source-review check."
      }
    ]
  }
}
```

必须先完成普通 Step 0–5、所有适用源码读取、已分配覆盖回执、finding 复核和独立 Step 4
行为覆盖核验，才可声明必要审查完成。assessment 只记录这些工作的完成状态，不能替代它们。
截止时间本身、任务摘要、回执数量或模型声明不能跳过必要覆盖，也不能把未完成工作描述为已完成；新 deterministic 契约可在任意阶段以 partial conditional 如实表达仅剩的非阻断限制。

在新 deterministic capability 下，若评审已开始、尚有实际范围未审但没有符合事实门槛的阻断项，设置
`required_review_complete=false`，使用 partial `有条件通过`、`score="N/A"`、`should_pass=true`，并保留具体
`incomplete_reasons`、已审范围及全部 nonblocking remaining checks。只有固定证据将具体未决问题绑定到本次变更并满足阻断证明字段时才保留 `blocking=true`；基础输入错误或评审未启动继续使用独立 fail-closed 错误。

审查完整时，在 `reviewed_scope` 中列出实际检查过的源码或行为。启用 deterministic partial 时，也只列实际审查范围，
并将未审范围保留为 nonblocking `remaining_checks` 和 `incomplete_reasons`，不得伪称覆盖完成。
在旧 schema 中，`remaining_checks` 中，
`blocking=true` 的 `description` 必须写明待核验事项及具体解除条件，`basis` 必须说明该项为何是必要审查；
非阻断检查的 `basis` 必须具体说明为何不阻断或为何不属于必要审查范围。信息不足以确定待核验事项或解除条件时，
如实写入已有 `incomplete_reasons`，不得编造检查项或解除条件。
`blocking=true` 表示必要工作仍未完成，与审查完整或通过相矛盾。旧 schema 未启用 deterministic capability 时，
`有条件通过` 仅在必要审查完成、`red_lines` 为空、`incomplete_reasons` 为空且所有剩余检查均有具体理由并且非阻断时允许；
启用新 capability 后可按上文规则在任意阶段 partial conditional。
通过结论必须没有剩余检查；若有非阻断的剩余检查，使用 `有条件通过`，不得将其归入“通过”。
新 deterministic capability 的 blocking check 还必须具有 `changed_path`、`unresolved_question`、`required_by`、
`fixed_evidence`、`clearance_condition`、`stage` 六项非空字段；其用途与事实门槛见专项契约。该结构只校验字段存在，不替代事实判断。

<a id="blocker-applicability"></a>
### 阻断适用性

CI 根审查者必须基于当前 diff 和固定证据重新核对每项候选阻断；子任务的阻断标记、任务回执、缺失制品或工具拒绝
本身不能证明该检查是必要的。标记 `blocking=true` 或据此拒绝 partial 条件通过前，须在
现有 `description`、`basis` 和 `incomplete_reasons` 字段中写明以下内容：

1. **变更入口**：指出绑定当前 base/head 的具体变更路径和行为（例如函数、配置键或 patch 操作）。只有说明该变更
   所必需时，才列出直接调用者、消费者或依赖。
2. **未决问题**：提出缺失审查必须回答的具体正确性或安全问题，并说明答案如何影响本 MR 的判断。证据类别或
   “还需要更多验证”一类泛化表述不构成问题。
3. **`required_by`**：引用适用的产品需求、安全规则或评审门禁及其可信来源。仅引用宽泛策略，或仅因专项审查已触发，
   不能说明每项未知都阻断本 MR。
4. **固定解阻证据**：指出回答问题所需的具体固定源码、revision、路径/窗口或可信制品，以及什么结果可以解除该项。
   不得只要求不明确的“更多证据”，也不得把 ready 的证据计划当作语义结论。
5. **审查阶段**：将缺口归类为源码语义、当前安全/配置前提、部署后 L3 验收或整机/整产品基线，并在结果中分开记录。

若变更行为所必需的源码问题仍未回答，且固定事实证明它会直接影响本 MR，才保持阻断。例如，新增管理入口依赖既有负载均衡器的来源限制时，
独立绑定该负载均衡器当前安全组及来源范围可能是必要的安全前提。这与部署后验证控制器是否接纳对象、TLS 是否工作或流量是否到达
后端不同。若源码判断已完成，且适用策略未要求合并前取得运行结果，则将部署后 L3 验收列为非阻断后续项；若策略确实要求在合并前
完成该运行验证，则引用具体规则和阶段。不得仅因其依赖运行时证据，就把未解决的安全前提自动降为普通部署后待办。

对必须检查的整机/整产品基线，保留每项适用内容的实际状态，包括 `unknown`；不得从证据缺失推断缺陷或通过。单独的未知基线项不使
全局 CI Review 自动变成未完成。只有当该项具体缺失的证据妨碍回答有关本 MR 或其引入/扩大风险的必要问题时，才构成阻断；已确认红线和
确定性安全门禁独立保留。若只剩宽泛基线未知，将其作为非阻断限制如实报告，并继续评估 MR 增量。

下游 tracker checker 的 `--preflight` 成功时只本地校验解析和契约，返回 `status=ready`，不发起认证请求。
依赖导入、API 校验或 setup 失败会以退出码 5 返回 `status=tooling_error`，错误码包括
`CHECKER_DEPENDENCY_UNAVAILABLE`、`CHECKER_DEPENDENCY_INVALID`、`CHECKER_IMPORT_FAILED` 和
`CHECKER_PREFLIGHT_UNAVAILABLE`。这些都是取证/工具缺口，不能据此认定事件未发布或存在业务违规。
只有缺失证据妨碍必要审查判断时，才因此保留未完成结论；独立且非必要的验证可作为 non-blocking
检查记录，但必须提供具体理由。

`repository-search` 若因上限或隐私排除返回 `scan_complete=false`，只能视为部分搜索；不得据此断言
必要源码或匹配项不存在。搜索不完整本身是非阻断限制；只有固定事实证明该缺失使一个与当前 diff 直接相关、受具体要求约束的安全/权限/隐私问题无法回答，且写明具体解除条件时，才作为 deterministic blocking gap。
