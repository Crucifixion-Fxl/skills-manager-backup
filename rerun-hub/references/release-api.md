# Rerun Hub 功能与 HTTP API

本页按功能定位接口。生产版本 `3aa50478` 的 OpenAPI 定义了 121 个 HTTP 操作（按方法和完整路径计数），同版本控制台注册表生成 72 个动作。与上线前的 US `2fbe5171`（53 个操作）、EU `e7da9117`（44 个操作）分别比较，新增 70 和 79 个操作（其中 9 个采集接口为 US 已有、EU 本次新增），两区各移除 2 个。已有接口也可能调整字段或权限。完整参数、请求体、响应、错误码和 `x-hub-permission` 查同版本 OpenAPI 的对应 operationId。SDK 原生 gRPC 单独按平台接入文档调用。 [发布版 OpenAPI](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/hub/openapi.json) · [控制台动作清单](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/web/console/skill/console-actions.md)

## 项目导航与版本边界

- **已上线导航（`3aa50478`）**。侧边栏分 首页（`#/`）、工作台（收件箱 `#/inbox`、工作流 `#/workflows`）、数据（时序数据 `#/datasets`、表 `#/tables`、文件 `#/filesets`、SQL `#/sql`）、接入（提交与索引 `#/ingest`）、访问（权限申请 `#/access`）与帮助（文档 `#/help`）；通过项目选择器切换当前项目。设置按三级作用域隔离：个人设置（`#/settings/personal/...`：个人资料、偏好设置、个人 API 口令）、项目设置（`#/settings/project/<project>/...`：项目概览、成员、角色与权限、上传凭证、Buzz 配置、权限复核；项目角色不授予 Hub 全局管理权限）与 Hub 管理（`#/settings/hub/...`，仅 `hub_admin`：项目目录、项目创建申请、服务 API 凭证、审计记录、公司通讯录），兼容保留 `#/members`、`#/collect`、`#/tokens`、`#/admin`。 [导航路由源码](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/web/console/src/route.ts) · [设置页面源码](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/web/console/src/pages/Settings.tsx)
- **尚在开发的新导航**。将「项目设置」直接提升为当前项目主导航入口，以及按项目优化的 Buzz 频道/Agent 配置体验仍在独立开发中，尚未随 `3aa50478` 上线；不要把尚在开发的新导航路径当作已上线生产行为。

## 操作与验收

- **项目创建、授权审批、邀请与复核**。建项目走专用接口 `applyProjectCreation`（必填 `project`、`display_name`、`use_case`，可选 `purpose`/`data_sources`/`may_contain_customer_data`/`co_owners`），用 `listProjectCreationRequests`（`scope=mine|review`）回读，`cancelProjectCreationRequest` / `syncProjectCreationRequest` 撤回或同步飞书结果；`POST /hub/v1/projects` 已停用 HTTP 直建（含 `hub_admin`）。发布版控制台动作清单（72 个动作）的 `project.create` 仍列着旧路由 `GET/POST /hub/v1/access-requests`，控制台实际调用专用项目创建接口。已有项目/数据集角色申请走 `createAccessRequest`，用 `listAccessRequests` / `getAccessRequest` 回读，事件丢失或 `GRANT_FAILED` 时用 `syncAccessRequest` 对账重试。共同负责人邀请由被邀请本人调用 `acceptProjectOwnerInvitation` / `declineProjectOwnerInvitation`（接受无需二次审批）。权限包（`*AccessBundle`）、访问策略（`*AccessPolicy`）与权限复核（`get`/`decide`/`completeAccessReview`，决定与完成限本人 `kind=user`）写入需 `manage @ project`。飞书批准后用申请人会话核验项目可见性与角色；临时 viewer 验收完或复核撤销后，由项目管理员调用 `revokeMember` 并回读 `listMembers`。 [控制台实现](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/web/console/src/api.ts#L925) · [双区审批验收](https://gitlab.addx.ai/infra/ai-data-platform/-/merge_requests/129#note_1126573)
- **项目内 Buzz 频道/Agent 配置与评论投递**。读取 `getProjectBuzzChannel` / `getProjectAgents` 需当前项目任意角色（无项目角色返 `403 forbidden`，项目不存在返 `404`）；中继或元数据不可用时返回显式 `200`（`available=false`、`reason`/`cause`），不回退缓存名称，`runtime_ready` 固定为 `false`（发现不等于数据授权或在线）。写入 `configureProjectBuzzChannel` / `configureProjectAgents` 需当前项目 `manage`（project owner 或 `hub_admin`，否则 `403`），且必须携带最新读取的共享 `revision`（非负整数）做乐观锁 CAS，并发或过期提交返 `409 revision-conflict`（先重新 GET 核对后再保存）。频道保存体 `{channel_id, revision}`（UUID、`buzz://channel/<uuid>` 或 `null` 清空，已被其他项目占用返 `409 buzz-channel-taken`，切换频道会清空默认 Agent）；Agent 默认偏好体为封闭字段 `{channel_id, default_id, revision}`，拒收 `enabled_ids`（`400 manual-agent-selection-removed`），频道变更返 `409 channel-changed`，不合资格返 `409 agent-ineligible`，仅记录默认偏好而不授予执行或数据权限。评论投递 `deliverProjectBuzzMessage` 限已登录人员（`kind=user`，排除服务与 Notebook 凭据，否则 `403 people-only`）且具备当前项目角色；必填 `agent_id`、`action_id`（`comment.add`/`comment.reply`）、`message`、`idempotency_key`（16–128 位 `[A-Za-z0-9_-]`），评论恢复附 `comment_id`。写评论后回读评论 ID、投递 ID（`bd_*`）与 `event_id`；从绑定频道按该精确 `event_id` 独立取回签名事件，核对 BIP-340 签名、区域 Hub 发送方、收件 Agent、项目、请求人与投递 ID。状态未知先按原 ID 对账，重试沿用同一 `idempotency_key`（不同内容复用同 key 返 `409 idempotency-conflict`）。 [Buzz 服务端实现](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/hub/src/hub_catalog/project_buzz.py) · [US 验收](https://gitlab.addx.ai/infra/ai-data-platform/-/merge_requests/129#note_1126843) · [EU 验收](https://gitlab.addx.ai/infra/ai-data-platform/-/merge_requests/129#note_1128572)
- **工作流**。全部工作流控制台接口限已登录人员（非服务/Notebook 凭据，否则 `403 people-only`）。先用 `getWorkflow` 读当前 `revision`；`createWorkflow` 及 `draft`/`publish`/`discard`/`rename`/`rollback`/`enabled` 需项目非 viewer 角色（owner/producer/analyst），且变更操作必填 `revision`（过期返 `409`）。保存草稿后用 `getWorkflow` 核对步骤、`revision` 与所选 Agent；发布后用 `listWorkflowVersions` 回读版本。`startWorkflowRun` 需 `write @ project` + `read @ dataset scope`，启动后按 run ID 用 `getWorkflowRun` / `listWorkflowDeliveries` / `listWorkflowInbox` 回读；`actWorkflowRun` 仅允许人工动作并拒绝 Agent/system 事件。四个 `workflowAgent*` 接口要求该任务专用 NIP-98 身份证明与当前委托权限，不接受人工会话。 [工作流客户端](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/web/console/src/features/workflows/api.ts)
- **文件集、快照、收件箱与采集**。文件集按 `listFileSets`（`project`）、`createFileSet` / `deleteFileSet`（`create_dataset @ project`）管理，`listFileSetVersions` / `getFileSetTree` 通过 Hub 只读 GitLab Token 查询（未配置或仓库不在允许 group 返 `409`），写入后回读列表或版本。快照用 `createSnapshot` / `listSnapshots` / `getSnapshot` / `verifySnapshot`（`read @ dataset`；层并发替换返 `409 dataset-changing`），创建后以 `getSnapshot` 和 `verifySnapshot` 校验。`listInbox` 返回调用者可见的待处理提交（本人 `REJECTED`/`RAW_READY`、所管数据集 `REJECTED`）、访问申请及 30 天内结果、30 天内 @ 提及或参与线程回复评论；工作流待办查 `listWorkflowInbox`（必填 `project`）。采集 9 个接口为 EU 新增（US 已有）：管理侧 5 个接口由项目 owner（`manage_collect_credentials`，`hub_admin` 不替代 owner）管理全部凭证，在线非 owner 带 `scope=mine` 仅管理本人基于有写权限数据集签发的 `producer_self` 凭证；`renewCollectCredential` 必填 `expected_version`（冲突返 `409`），`revokeCollectCredential` 幂等，签发明文仅返回一次，变更后回读 `listCollectCredentials`；服务侧 4 个接口限白名单服务凭据。
- **权限报错与空结果区分**。不要把过滤后的空列表与权限报错混淆：（1）**按能力静默过滤（`200` 空列表，不报 `403`）**：`listEntries`（`/hub/v1/datasets`）、`listProjects`（`/hub/v1/projects`）、`listInbox`（`/hub/v1/inbox`）、`listTokens`（非 `hub_admin` 仅见本人）——空结果既可能无数据，也可能当前主体缺授权或 Notebook 口令未勾选目标 Dataset，先查 `GET /hub/v1/me` 与授权范围；（2）**防探测隐藏（无权与不存在同返 `404`）**：`getDataset`、`updateDatasetMeta`、`getAccessRequest`、`listFileSetVersions`、`getFileSetTree`；（3）**明确拒绝（`401`/`403`）**：凭据缺失/过期/吊销返 `401`，主体类型不符（如服务/Notebook 口令调仅限人员接口返 `403 people-only`）或缺少项目/资源角色返 `403`；（4）**冲突与依赖不可用（`409`/`503` 及显式不可用态）**：`revision`/`expected_version` 冲突返 `409`，SpiceDB/飞书/中继不可用返 `503`（或 Buzz 读接口显式 `200 available=false` + `reason`/`cause`），均不能当作空数据静默重试。
- **口令与旧客户端迁移**。个人、Notebook、服务与工作流 Agent 凭据各有适用范围；`devLogin` 仅用于 local/test，staging 和生产使用 OIDC。两区均移除了 `POST /hub/v1/session` 和 `POST /hub/v1/projects/{project}/members`：人员登录走平台飞书 OIDC 流程；为已有项目申请角色走 `createAccessRequest`，按申请 ID 回读审批和授权结果。
- **契约与实际 smoke 区分**。下表 121 个 HTTP 操作是 `3aa50478` 的源码 OpenAPI 契约，不代表全部接口已在生产逐一实跑。**staging 双区已实跑 smoke**：飞书审批与临时 viewer 回收（`note_1126573`）、评论触发 Hub→Buzz 签名投递及按 `event_id` 独立中继回读（US `note_1126843`、EU `note_1128572`，含 EU 工作流草稿保存选定 Desk 并重载回读，未启动 run）。**生产双区已实跑 smoke**：发布镜像摘要、`GET /health`、原生 gRPC `Version` `0.38.1`、登录后 `/hub/v1/me` / `/hub/v1/datasets` / `/hub/v1/inbox` 读取，以及双区 ConfigMap / ExternalSecret 就绪（`note_1129024`）。生产端到端飞书审批/项目创建、生产 Buzz 实际投递、工作流运行与 Agent 委托回调、权限复核、快照/文件集及 EU 采集 APP 路径尚未在生产实跑，保持契约与实际验收分开记录。 [生产验收记录](https://gitlab.addx.ai/infra/ai-data-platform/-/merge_requests/129#note_1129024)

## 工作流设计、版本与运行

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /hub/v1/workflows` | `listWorkflows` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |
| `POST /hub/v1/workflows` | `createWorkflow` | US、EU 新增 | non-viewer role @ project (owner/producer/analyst)；仅人员 |
| `GET /hub/v1/workflows/{id}` | `getWorkflow` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |
| `GET /hub/v1/workflows/{id}/versions` | `listWorkflowVersions` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |
| `GET /hub/v1/workflows/{id}/history` | `listWorkflowHistory` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |
| `POST /hub/v1/workflows/{id}:draft` | `draftWorkflow` | US、EU 新增 | non-viewer role @ project (owner/producer/analyst)；仅人员；revision必填 |
| `POST /hub/v1/workflows/{id}:publish` | `publishWorkflow` | US、EU 新增 | non-viewer role @ project (owner/producer/analyst)；仅人员；revision必填 |
| `POST /hub/v1/workflows/{id}:discard` | `discardWorkflow` | US、EU 新增 | non-viewer role @ project (owner/producer/analyst)；仅人员；revision必填 |
| `POST /hub/v1/workflows/{id}:rename` | `renameWorkflow` | US、EU 新增 | non-viewer role @ project (owner/producer/analyst)；仅人员；revision必填 |
| `POST /hub/v1/workflows/{id}:rollback` | `rollbackWorkflow` | US、EU 新增 | non-viewer role @ project (owner/producer/analyst)；仅人员；revision必填 |
| `POST /hub/v1/workflows/{id}:enabled` | `enabledWorkflow` | US、EU 新增 | non-viewer role @ project (owner/producer/analyst)；仅人员；revision必填 |
| `POST /hub/v1/workflows/{id}/runs` | `startWorkflowRun` | US、EU 新增 | write @ project + read @ dataset scope; people only |
| `GET /hub/v1/workflow-runs` | `listWorkflowRuns` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |
| `GET /hub/v1/workflow-runs/{id}` | `getWorkflowRun` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |
| `GET /hub/v1/workflow-runs/{id}/deliveries` | `listWorkflowDeliveries` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |
| `POST /hub/v1/workflow-runs/{id}:action` | `actWorkflowRun` | US、EU 新增 | read @ project 和 dataset；还须本版本工作或审批角色；Agent/system事件拒绝 |
| `GET /hub/v1/workflow-inbox` | `listWorkflowInbox` | US、EU 新增 | 已登录人员；当前 project 对应能力，运行另查 dataset read |

## 工作流 Agent 委托任务

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `POST /hub/v1/workflow-agent-tasks/{task}:context` | `workflowAgentContext` | US、EU 新增 | Exact finite Desk task NIP-98 proof and current delegated owner/data authority; no human session |
| `POST /hub/v1/workflow-agent-tasks/{task}:read` | `workflowAgentRead` | US、EU 新增 | Exact finite Desk task NIP-98 proof and current delegated owner/data authority; no human session |
| `POST /hub/v1/workflow-agent-tasks/{task}:result` | `workflowAgentResult` | US、EU 新增 | Exact finite Desk task NIP-98 proof and current delegated owner/data authority; no human session |
| `POST /hub/v1/workflow-agent-tasks/{task}:receipt` | `workflowAgentReceipt` | US、EU 新增 | Exact finite Desk task NIP-98 proof and current delegated owner/data authority; no human session |

## 项目申请、负责人邀请与权限治理

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /hub/v1/projects/{project}/members` | `listMembers` | 两区已有 | manage @ project（project owner 或 hub_admin）；需要 HUB_AUTHZ=spicedb，否则 409 |
| `POST /hub/v1/projects/{project}/members:revoke` | `revokeMember` | 两区已有 | manage @ project（project owner 或 hub_admin）；需要 HUB_AUTHZ=spicedb，否则 409 |
| `GET /hub/v1/projects/{project}/people` | `listProjectPeople` | 两区已有 | manage @ project（project owner 或 hub_admin）；需要 HUB_AUTHZ=spicedb，否则 409 |
| `GET /hub/v1/directory` | `listDirectory` | US、EU 新增 | 已登录的人（kind=user）或 hub_admin；服务口令 403 |
| `GET /hub/v1/access-requests` | `listAccessRequests` | US、EU 新增 | 已认证；scope=project 时要 manage @ project |
| `POST /hub/v1/access-requests` | `createAccessRequest` | US、EU 新增 | 已登录的人（kind=user）；需要 HUB_AUTHZ=spicedb，否则 409 |
| `GET /hub/v1/access-requests/{id}` | `getAccessRequest` | US、EU 新增 | 申请人本人，或 manage @ 申请所在 project |
| `POST /hub/v1/access-requests/{id}:cancel` | `cancelAccessRequest` | US、EU 新增 | 申请人本人 |
| `POST /hub/v1/access-requests/{id}:sync` | `syncAccessRequest` | US、EU 新增 | 申请人本人，或 manage @ 申请所在 project |
| `GET /hub/v1/people` | `searchPeople` | US、EU 新增 | 登录的人（kind=user，不含 notebook 凭据）或 hub_admin |
| `POST /hub/v1/people:sync` | `syncDirectory` | US、EU 新增 | hub_admin |
| `GET /hub/v1/project-creation-requests` | `listProjectCreationRequests` | US、EU 新增 | Authenticated employee; review scope requires the designated approver or Hub administrator. |
| `POST /hub/v1/project-creation-requests` | `applyProjectCreation` | US、EU 新增 | Authenticated employee, for themselves; never a service or notebook credential. |
| `POST /hub/v1/project-creation-requests/{id}:cancel` | `cancelProjectCreationRequest` | US、EU 新增 | Applicant only for withdrawal; applicant, designated immutable native approver or Hub admin for sync. |
| `POST /hub/v1/project-creation-requests/{id}:sync` | `syncProjectCreationRequest` | US、EU 新增 | Applicant only for withdrawal; applicant, designated immutable native approver or Hub admin for sync. |
| `GET /hub/v1/project-owner-invitations` | `listProjectOwnerInvitations` | US、EU 新增 | Authenticated employee; only invitations naming the caller. |
| `POST /hub/v1/project-owner-invitations/{id}:accept` | `acceptProjectOwnerInvitation` | US、EU 新增 | Only the invited person (exact Hub subject, still the same active directory person); never a service or notebook credential. |
| `POST /hub/v1/project-owner-invitations/{id}:decline` | `declineProjectOwnerInvitation` | US、EU 新增 | Only the invited person (exact Hub subject, still the same active directory person); never a service or notebook credential. |
| `GET /hub/v1/projects/{project}/bundles` | `listAccessBundles` | US、EU 新增 | A signed-in person (kind=user) or hub_admin |
| `POST /hub/v1/projects/{project}/bundles` | `createAccessBundle` | US、EU 新增 | manage @ project |
| `POST /hub/v1/projects/{project}/bundles/{bundle_id}` | `updateAccessBundle` | US、EU 新增 | manage @ project |
| `POST /hub/v1/projects/{project}/bundles/{bundle_id}:delete` | `deleteAccessBundle` | US、EU 新增 | manage @ project |
| `GET /hub/v1/projects/{project}/access-policy` | `getAccessPolicy` | US、EU 新增 | Authenticated |
| `POST /hub/v1/projects/{project}/access-policy` | `setAccessPolicy` | US、EU 新增 | manage @ project |
| `GET /hub/v1/projects/{project}/access-review` | `getAccessReview` | US、EU 新增 | manage @ project |
| `POST /hub/v1/projects/{project}/access-review:decide` | `decideAccessReview` | US、EU 新增 | manage @ project (the person themselves, kind=user) |
| `POST /hub/v1/projects/{project}/access-review:complete` | `completeAccessReview` | US、EU 新增 | manage @ project (the person themselves, kind=user) |

## Buzz 频道、Agent 和投递

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /hub/v1/projects/{project}/buzz-channel` | `getProjectBuzzChannel` | US、EU 新增 | Current project role; metadata unavailable is explicit, with no cached name fallback. |
| `POST /hub/v1/projects/{project}/buzz-channel` | `configureProjectBuzzChannel` | US、EU 新增 | manage |
| `GET /hub/v1/projects/{project}/buzz-agents` | `getProjectAgents` | US、EU 新增 | Current project role. Only signed same-channel Agent identities are eligible; unavailable and runtime gates remain explicit. |
| `POST /hub/v1/projects/{project}/buzz-agents` | `configureProjectAgents` | US、EU 新增 | Current project manage capability and mandatory channel/revision CAS. Optional default preference grants no execution or data authority. |
| `POST /hub/v1/projects/{project}/buzz-deliveries` | `deliverProjectBuzzMessage` | US、EU 新增 | user |

## 评论、Shot 配对、文件集与快照

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /hub/v1/datasets/{dataset}/snapshots` | `listSnapshots` | US、EU 新增 | read @ dataset |
| `POST /hub/v1/datasets/{dataset}/snapshots` | `createSnapshot` | US、EU 新增 | read @ dataset |
| `GET /hub/v1/snapshots/{id}` | `getSnapshot` | US、EU 新增 | read @ 快照所属数据集 |
| `POST /hub/v1/snapshots/{id}:verify` | `verifySnapshot` | US、EU 新增 | read @ 快照所属数据集 |
| `GET /hub/v1/filesets` | `listFileSets` | US、EU 新增 | 能看到这个 project |
| `POST /hub/v1/filesets` | `createFileSet` | US、EU 新增 | create_dataset @ project（project owner） |
| `GET /hub/v1/filesets/{name}/versions` | `listFileSetVersions` | US、EU 新增 | 能看到文件集所属 project（看不到时 404） |
| `POST /hub/v1/filesets/{name}:delete` | `deleteFileSet` | US、EU 新增 | create_dataset @ project（project owner） |
| `GET /hub/v1/comments` | `listComments` | US、EU 新增 | read @ dataset；kind=submission 时提交者本人也可 |
| `POST /hub/v1/comments` | `createComment` | US、EU 新增 | read @ dataset；kind=submission 时提交者本人也可 |
| `POST /hub/v1/comments/{id}:delete` | `deleteComment` | US、EU 新增 | 作者本人，或 admin @ dataset |
| `POST /hub/v1/comments/{id}:resolve` | `resolveComment` | US、EU 新增 | 根评论作者，或 admin @ dataset |
| `GET /hub/v1/shots` | `getShotPairing` | US、EU 新增 | read @ dataset |
| `GET /hub/v1/filesets/{name}/tree` | `getFileSetTree` | US、EU 新增 | 能看到文件集所属 project（看不到时 404） |

## 采集凭据与上传登记

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /hub/v1/projects/{project}/collect-access` | `getCollectAccess` | EU 新增 | manage_collect_credentials on current project owner; scope=mine: write on a dataset of the project |
| `GET /hub/v1/projects/{project}/collect-credentials` | `listCollectCredentials` | EU 新增 | manage_collect_credentials on current project owner; scope=mine: own producer_self credentials |
| `POST /hub/v1/projects/{project}/collect-credentials` | `createCollectCredential` | EU 新增 | manage_collect_credentials on current project owner, or write on every bound dataset for own producer_self credentials |
| `POST /hub/v1/projects/{project}/collect-credentials/{jti}:renew` | `renewCollectCredential` | EU 新增 | manage_collect_credentials on current project owner, or write on every bound dataset for own producer_self credentials |
| `POST /hub/v1/projects/{project}/collect-credentials/{jti}:revoke` | `revokeCollectCredential` | EU 新增 | manage_collect_credentials on current project owner, or write on every bound dataset for own producer_self credentials |
| `POST /hub/v1/collect-credentials:check` | `checkCollectCredential` | EU 新增 | allowlisted service + target capability |
| `POST /hub/v1/collect-targets:inspect` | `inspectCollectTarget` | EU 新增 | allowlisted service + target capability |
| `POST /hub/v1/collect-registrations:register` | `registerCollectUpload` | EU 新增 | allowlisted service + target capability |
| `POST /hub/v1/collect-registrations:undo` | `undoCollectRegistration` | EU 新增 | allowlisted service + target capability |

## 提交、收件箱与对象下载

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `POST /hub/v1/upload` | `uploadLayer` | 两区已有 | write @ dataset；数据集不存在时为 create_dataset @ project |
| `GET /hub/v1/submissions/{id}` | `getSubmission` | 两区已有 | read_meta @ dataset，且 read @ dataset 或本人提交 |
| `GET /hub/v1/submissions/{id}/object` | `downloadSubmissionObject` | 两区已有 | download_raw @ dataset，且是 hub_admin 服务口令（R11） |
| `GET /hub/v1/submissions/{id}/object-url` | `getSubmissionObjectUrl` | 两区已有 | download_raw @ dataset，且是 hub_admin 服务口令（R11） |
| `POST /hub/v1/references:check` | `checkReferences` | 两区已有 | write @ 任一 dataset |
| `GET /hub/v1/inbox` | `listInbox` | US、EU 新增 | 已认证即可；只返回调用者能看到的条目 |
| `POST /hub/v1/submissions/{id}:reindex` | `reindexSubmission` | US、EU 新增 | 提交者本人且有 write @ dataset，或 admin @ dataset（project owner） |

## 查询、目录与数据模型

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /hub/v1/datasets` | `listEntries` | 两区已有 | 任意有效 token（结果按 read_meta 过滤） |
| `GET /hub/v1/tables/{name}/rows` | `listTableRows` | 两区已有 | read @ 表 |
| `GET /hub/v1/schemas` | `listSchemas` | 两区已有 | 任意有效 token |
| `POST /hub/v1/schemas` | `registerSchema` | 两区已有 | hub_admin |
| `GET /hub/v1/schemas/{name}` | `getSchema` | 两区已有 | 任意有效 token |
| `GET /hub/v1/datasets/{dataset}` | `getDataset` | 两区已有 | read_meta @ dataset（没有时 404） |
| `POST /hub/v1/datasets/{dataset}/meta` | `updateDatasetMeta` | 两区已有 | admin @ dataset（条目所在 project 的 owner） |
| `GET /hub/v1/datasets/{dataset}/schema` | `getDatasetSchemaBinding` | 两区已有 | read_meta @ dataset |
| `POST /hub/v1/datasets/{dataset}/schema` | `bindDatasetSchema` | 两区已有 | write @ dataset；数据集不存在时为 create_dataset @ project |
| `POST /hub/v1/sql` | `querySql` | 两区已有 | read @ dataset |
| `POST /hub/v1/shares` | `createShare` | 两区已有 | share @ dataset |
| `POST /hub/v1/subdatasets` | `createSubdataset` | 两区已有 | read @ 源 dataset；write @ 目标 dataset（不存在时 create_dataset @ project） |
| `GET /hub/v1/queries` | `listSavedQueries` | US、EU 新增 | 能看到这个 project（有它的任何角色，或能看到它的某个数据集） |
| `POST /hub/v1/queries` | `saveQuery` | US、EU 新增 | read @ dataset（查询所指的数据集，必须属于该 project） |
| `POST /hub/v1/queries/{id}:delete` | `deleteSavedQuery` | US、EU 新增 | 作者本人，或 manage @ project |

## 身份、项目、凭据与运维

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /health` | `health` | 两区已有 | none |
| `GET /metrics` | `prometheusMetrics` | 两区已有 | none |
| `GET /hub/v1/access` | `getAccessSummary` | 两区已有 | none |
| `GET /hub/v1/me` | `getMe` | 两区已有 | 任意有效 token |
| `GET /hub/v1/projects` | `listProjects` | 两区已有 | 任意有效 token（结果按能力过滤） |
| `POST /hub/v1/projects` | `createProject` | 两区已有 | hub_admin（兼容占位，HTTP 直建已停用；建项目走 `applyProjectCreation`） |
| `POST /hub/v1/projects/{project}/meta` | `updateProjectMeta` | 两区已有 | hub_admin |
| `GET /hub/v1/tokens` | `listTokens` | 两区已有 | 任意有效 token（非 hub_admin 只看到自己的） |
| `POST /hub/v1/tokens` | `createToken` | 两区已有 | 个人 token：本人；其它（服务 token、替别人签）：hub_admin |
| `POST /hub/v1/tokens/{jti}:revoke` | `revokeToken` | 两区已有 | 本人的 token，或 hub_admin |
| `GET /hub/v1/audit` | `listAudit` | 两区已有 | hub_admin |
| `GET /hub/v1/metrics` | `getHubMetrics` | 两区已有 | 任意有效 token |
| `GET /hub/v1/auth/login` | `authLogin` | 两区已有 | none |
| `POST /hub/v1/auth/login` | `devLogin` | US、EU 新增 | none |
| `GET /hub/v1/auth/callback` | `authCallback` | 两区已有 | OIDC 登录事务 |
| `GET /hub/v1/auth/session` | `getAuthSession` | 两区已有 | 有效 OIDC 会话 cookie |
| `POST /hub/v1/auth/logout` | `authLogout` | 两区已有 | 有效会话 cookie、同源 Origin 与 X-Hub-CSRF |

## Viewer 分发

| 方法与路径 | operationId | 相对上版 | 契约权限 |
|---|---|---|---|
| `GET /viewer/install.sh` | `viewerInstallSh` | 两区已有 | public |
| `GET /viewer/install.ps1` | `viewerInstallPs1` | 两区已有 | public |
| `GET /viewer/manifest` | `getViewerManifest` | 两区已有 | public |
| `GET /viewer/download` | `downloadViewer` | 两区已有 | public |
| `POST /viewer/releases/init` | `initViewerRelease` | 两区已有 | viewer-publish-token |
| `POST /viewer/releases/complete` | `completeViewerRelease` | 两区已有 | viewer-publish-token |
