# 截止时间后的条件结论

本文保留 `deadline-review-verdict/v1` 的旧结果契约供滚动升级兼容。所有本地与 CI 审查的阻断门槛统一以
[全阶段确定性结果政策](deterministic-review-verdict.md)为准；新 CI 接入应使用 `deterministic-review-verdict/v1`，
截止时间不再决定普通取证或覆盖缺口是否阻断。

仅当可信 CI 同时启用 `CODE_REVIEW_BOUNDED_EXECUTION=true`、`CODE_REVIEW_PHASED_EXECUTION=true`、
`CODE_REVIEW_CI_ASSESSMENT_ENABLED=true`、`CODE_REVIEW_DEADLINE_VERDICT_ENABLED=true`，并针对当前
Skill revision 独立协商 `ci-review-assessment/v1` 与
[`deadline-review-verdict/v1`](deadline-review-verdict-contract.json) 时使用。只有可信运行时确认研究截止已到，
并进入授权的 synthesis 阶段后，CI 才可传入 `deadlineVerdictEnabled=true` 或 `--deadline-verdict`。
此旧能力仅保留旧版 CI 的结果兼容；模型判断和本地/CI 的全局阻断标准仍按上方政策处理。
只有 partial conditional verdict 本身要等可信截止后的 synthesis 阶段。

## 允许的结果

截止后审查未完成时，只有同时满足以下条件，才可将 canonical 结果记为有条件通过：

- `conclusion="有条件通过"`、`score="N/A"`、`should_pass=true`。
- `ci_assessment.required_review_complete=false`，且 `reviewed_scope` 非空；其中每项必须是实际完成的审查范围。
- `incomplete_reasons` 非空，保留实际覆盖缺口；`remaining_checks` 非空，逐项披露未审范围，且全部 `blocking=false`。
- `red_lines` 为空；本策略下该字段只放 confirmed finding。不得把 P0 uncertain 候选项留在 `red_lines`。

这表达的是“已审部分无阻断，尚有内容未审”的合并决策，不把审查状态改成 complete，也不伪造完整评分、源码读取或页段回执。输出状态为 `partial`，保留 N/A 和原始缺口。

## 阻断判断

仅当当前固定证据证明一个具体未决问题会直接影响本次变更，并且能指出回答该问题所需的固定证据及解除条件时，才将剩余项标为阻断。P0 uncertain 候选项也按此规则处理：满足该事实门槛才作为 `blocking=true` 的 remaining check；证据不足时仅作 nonblocking 候选，不得留在 `red_lines`。沿用 [CI assessment 的阻断适用性规则](ci-review-assessment.md#blocker-applicability)，将变更入口、未决问题、`required_by`、解阻证据与审查阶段写入现有字段。

截止时间已到、工作尚未完成、台账/receipt 缺一项、单纯没有完整 coverage 记录，或宽泛固件基线仍为 unknown，本身均不能标为阻断。它们仍应作为真实的 incomplete reason 和 nonblocking remaining check 披露。若这些缺口使一个关于本次变更的具体正确性或安全问题无法回答，该问题可按上述事实和影响判为阻断。

## 优先级与失败边界

本旧契约只在完整 opt-in CI 中支持截止后的 partial verdict；全局 confirmed-only 红线和确定性阻断标准见上方政策。缺少必要基础材料、审查未启动、没有有效根结果、运行失败、渲染失败或评论发布失败也不能转成有条件通过。缺失的 coverage receipt 仍然缺失，不能从本结论推断回执齐全。

若任一旧能力 flag、capability、固定 source revision 或可信截止阶段证明缺失，旧 CI 继续使用原有 schema 行为：不完整结果为 `审查未完成`、`score=N/A`、`should_pass=false`。这不改变全局阻断阈值，也不能由模型输出的 flag、capability、截止声明或 summary 启用扩展。
