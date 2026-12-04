# 固定项目源码审计事实

本文件定义消费边界，不声明当前中央工具已安装该操作。仅当根会话已有一个具体且尚未解决、可由这些受限事实回答的源码审计问题时使用；可在 wave 前（问题已由 intake/diff 明确）或 wave 后（问题由 wave 暴露）调用。不因项目身份、文件名或 review 规模自动扩展取证。

## 默认关闭与新旧兼容

仅当以下条件全部成立时，根会话才可调用本能力：

1. 可信 Skills 包同时提供 [`source-context-contract.json`](source-context-contract.json) 的
   `fixed-source-context/v1` 与本文件旁的
   [`project-source-audit-contract.json`](project-source-audit-contract.json)：
   `schema_version=1`、`tool=read_review_source`、`operation=project-source-audit`，并由可信
   installer 默认设置 `CODE_REVIEW_PROJECT_SOURCE_AUDIT_ENABLED=false`；只有两端协商匹配后才启用。
2. 当前工具列表确实包含 `read_review_source`，且其操作枚举广告 `project-source-audit`。
3. 可信固定上下文中的 project/base/head 与本次 review 的 meta 一致；其 capability 列表同时包含
   `fixed-source-context/v1` 和 `project-source-audit/v1`。工具响应还必须与该固定身份一致。

| 组合 | 行为 |
|---|---|
| 旧技能 + 旧工具 | 保留既有权限，不调用新操作 |
| 旧技能 + 新工具 | 缺少独立契约，不授权新操作 |
| 新技能 + 旧工具 | 工具未广告该操作，不尝试新操作 |
| 新技能 + 新工具 | 全部可信身份和能力匹配后，才使用下述固定投影 |

缺契约、flag、工具枚举、meta 字段或身份不匹配时保持 UNKNOWN。不得自行设置 flag、改用 `file/search`、Git/API/网络、业务目录 Read/Glob 或自编脚本绕过。该能力不改变既有源码权限，也不向其他项目或其他工具操作授予权限。

## 固定输入与请求

能力只适用于 project `1296`、`source=root`。中央读取器只从固定 head 读取以下两个精确 JSON 文档来派生待核验计划：

- `docs/requirements/1332/current-source-callsite-audit.json`
- `docs/requirements/1332/implementation.json`

`source_revision` 取自固定 head 的审计文档字段 `audit.sourceRevision`，并用 `implementation.json` 的调用清单交叉核对；它不是从可信 review 身份推导出的值。读取器核验其为 commit SHA，并用它读取声明的源文件。请求不接收路径、query、revision 或 SHA；调用者不得指定或改写这些值。不得请求父提交链、追加祖先搜索，或把该能力用于其他项目、路径、分支或提交。

```json
{"operation":"project-source-audit","source":"root"}
```

`source` 可省略；如显式提供，只能为 `root`。以上以外的字段均不属于请求协议。

## 响应核对与证据边界

成功投影必须有 `status="ok"`、`project_id=1296`、`operation="project-source-audit"`、`schema_version=1`、`coverage="source_audit_facts_only"`。核对 `parent_base_sha` 与 `parent_head_sha` 匹配可信 meta，`target_base` 精确等于 `parent_base_sha`，并确认 `source_revision` 等于固定 head 审计文档中声明的40位小写十六进制 commit SHA。它只提供该固定 revision 的事实，不证明它与 base/head 之间存在任何祖先关系。

`audit_documents.audit` 与 `audit_documents.implementation` 分别绑定上述两份 JSON：每项只含固定 `path`、该文档的 Git blob SHA `git_blob_sha` 和原始字节 `sha256`。这两个审计输入不在 `sources` 中。`sources` 是审计文档声明的唯一 Dart 证据文件列表（至多64项），路径限于 `app-packages/<package>/{lib,test}/...dart` 或 `apps/golf-app/lib/...dart`。每项包含 `path`、声明的 `sha256`、`current_sha256`、`retained_revision_sha256`、`references`，以及当前/保留版本对应的 `current_git_blob_sha`、`retained_revision_git_blob_sha`。逐项核对声明摘要与当前、保留版本摘要一致；Git blob SHA 是对象身份补充，不替代原始字节摘要。

`call_inventory` 仅含 `matches`、`call_count`、`sha256`；`evidence` 仅含 `call_chains_present`、`calls_with_evidence`、`reference_count`、`unique_source_count`、`current_hashes_match`、`retained_revision_hashes_match`、`anchors_checked`、`anchors_match`。这些是绑定、摘要、锚点和清单事实；它们不返回原始 JSON、源码、调用点 ID、锚点内容或 `entryChain`。

行锚点沿用业务 verifier 的兼容语义：比较当前行与声明锚点各自 `trim()` 后的文本；源码 SHA-256 仍对原始字节精确校验。`anchors_match=true` 不代表锚点两侧空白相同，也不应扩展解释为完整源码语义验证。

`status="ok"` 只表示受限投影成功，不表示源码调用链语义成立、测试运行过、行为正确或审查通过。即使 `matches`、哈希或 anchor 标志为 true，也不能代替从允许的 diff/源码证据理解调用链；计数和摘要同样不能证明未列出的行为不存在。必要语义或测试证据仍须按原有审查规则取得，否则保留具体 UNKNOWN/incomplete。`status="unknown"` 或任一身份、路径、摘要不一致均不得解释为不存在或通过；reason 必须按固定代码如实记录，不自行降级为业务缺陷。

此操作不会提供源码/JSON 正文，也不解释被审内容。不会读取额外祖先、枚举新路径或执行测试。由本投影得出的任何事实都不能扩大 Step 0、Step 4 或结果提交的职责边界。
