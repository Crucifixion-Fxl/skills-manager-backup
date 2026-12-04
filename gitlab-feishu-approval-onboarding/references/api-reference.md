# 界面与接口参考

核对日期：2026-11-16（服务 main `615adc3`；集群镜像 `615adc34`，09:22 UTC 起运行，只读核对）。2026-10-12 首版。来源是服务源码、只读集群核对和真实联调反馈，不是推测的开放 API。
页面实时显示优先；标签或状态与本文不一致时重新核对，不强行执行旧步骤。

## 服务版本

| 能力 | 状态 |
|---|---|
| 分支规则申请、转交、配置替换、新 MR 自动发现、标签触发 | 已部署（2026-10-12 起） |
| 链接预填、停用分支、撤回申请、作者优先可修改、规则批准人可未绑定、无合并权限与标签缺失提示、驳回/重开后新一轮、离职改派、立即合并（忽略 Pipeline） | 已部署（[MR !42](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/merge_requests/42)） |
| 统一应用「GitLab审批助手」、`/bind` 独立绑定页、`/` 跳转 `/bind` | 已部署（2026-11-13） |
| 全实例 MR 指派提醒（Reviewer/Assignee，仅发给已绑定的人，不补发旧指派） | 已开启（2026-11-16 02:32 UTC，`GLOBAL_MR_NOTIFY_MODE=on`） |
| 全实例受保护分支 MR 自动审批 | 影子模式（只计数不送审，`GLOBAL_MR_APPROVAL_MODE=shadow`）；开启后 `/projects`「默认规则」改为已启用 |
| 仓库权限申请（`/apply` 与机器人私聊，全实例） | 已上线（2026-11-13），流程归 `gitlab` Skill |
| `/apply` 直接提交（服务用本人一次性授权把申请发到本人与机器人的私聊）、`?repository=` 预填、仓库存在与本人当前级别核对 | 已上线并真实验收（2026-11-16）；授权申请 `im:message` 与 `im:message.send_as_user` |
| GitLab 404/403 页「在飞书申请这个仓库的权限」按钮 → `/from-gitlab/<路径>` → 飞书打开预填的 `/apply` | 已上线（2026-11-16，GitLab nginx `sub_filter`） |
| 入口只对公司网络 / VPN 开放 | 2026-11-14 起（Ingress office 安全组） |

判断依据是页面实际控件：没有「停用此分支的审批」「撤回申请」、预填提示或作者优先仍是禁用状态时，按旧版本处理，说明对应能力尚不可用，不用接口或脚本绕过。

## 页面定位

| 路径 | 页面 |
|---|---|
| `/bind` | 「绑定 GitLab 账号」：显示未绑定 / 已绑定 / 需重新授权，按钮「绑定 GitLab」；链接到「申请仓库权限」「分支审批规则」 |
| `/apply` | 「申请 GitLab 仓库权限」：仓库地址（`?repository=` 可预填，登录跳转后保留）、申请角色（默认 Developer）、期限、用途。填写后自动核对：仓库不存在、未开放或本人已有该角色时不提交。「提交申请」跳到固定登录页做一次飞书授权，以本人身份把申请发到私聊；备用按钮「改为复制后发给机器人」 |
| `/from-gitlab/<GitLab 页面路径>` | GitLab 404 按钮的目标：取出项目路径，302 到飞书 AppLink 打开预填的 `/apply`；不登录、不读数据 |
| `/projects` | 「自定义分支 MR 审批规则（可选）」，下表为其控件 |

申请详情 `/enrollments/{id}`。
页面是原生 HTML + JavaScript，没有 UI 框架和侧边栏。优先用当前快照里的可见文字；下面的 ID 只用于辅助定位。

| 可见文字 | 控件 ID | 说明 |
|---|---|---|
| 在飞书中打开 | `open-feishu` | 没有原生桥接时出现；进入飞书窗口后重新读取 |
| 在飞书中重新验证 | `login` | 重试原生验证，不是浏览器 OAuth |
| 绑定 / 更新 GitLab 授权 | `bind` | 本人绑定，不能替别人绑定；机器人/服务账号会被拒绝 |
| 代码仓库地址（要设置规则的仓库）/ 目标合并分支 | `repository` / `branch` | 修改任一项会使已读配置失效 |
| 读取这个分支的现有规则 | `inspect` | 读取后才显示规则与名单 |
| 何时发起 MR 审批 / 触发标签 | `trigger-mode` / `trigger-label` | 默认 `feishu-approval`，区分大小写、完整匹配 |
| （标签提示） | `label-status` | 「项目中还没有标签」时需先在 GitLab 创建 |
| 添加审批人 | `add-reviewer` | 名单顺序用于 AND；「无合并权限」仅提示 |
| 姓名、别名或拼音 | `person-query` | 单字、别名、完整拼音；最多 20 人 |
| MR 审批方式 | `mode` | `OR` / `AND` |
| 作者有合并权限时，优先交给作者 | `author-first` | 新版可修改，只影响之后新建的流程 |
| 规则批准人：选择审批人 / 更换审批人 | `choose-manager` | 未绑定可选，非 Maintainer 不可选 |
| 提交，等待 Maintainer 在飞书批准 | `submit` | 本 Skill 唯一的业务写入动作 |
| 停用此分支的审批 | `disable` | 仅 Maintainer/Owner；用户明确要求时由用户或在授权下点击 |
| 撤回申请 | `withdraw` | 申请详情页，仅申请人 |
| 查看本次申请 / 检查上次提交的申请 | 动态链接 | 读取实际链接，不拼造申请 ID |
| 同意并启用此配置 / 转交 / 拒绝 | `approve` / `transfer` / `reject` | 不在本 Skill 的范围内 |

切换应用后页面会清空表单，回来时自动恢复仓库和分支并重新读取；人员需要重新确认。
冷启动显示「通讯录正在加载，自动重试中…」时等页面自动重试，不连续点击。

## 预填参数

`/projects` 可识别这些查询参数，读取项目配置后填入表单，并显示「部分设置已按链接预填，请核对后提交」：

| 参数 | 取值 |
|---|---|
| `repository` | 仓库完整 HTTPS 地址 |
| `branch` | 准确分支名 |
| `mode` | `OR` / `AND` |
| `trigger` | `label` / `all` |
| `label` | 触发标签 |
| `author_first` | `1` / `0` |

参数暂存在本页会话里，经过飞书登录和 GitLab 绑定跳转后仍会保留。人员不能预填。
飞书端内打开：`https://applink.feishu.cn/client/web_url/open?mode=window&url=<编码后的完整地址>`。

## 业务模型

- 配置唯一键：组织＋GitLab 实例＋不可变项目 ID＋准确目标分支；仓库名只用于展示。
- 申请人要能用本人 GitLab 授权读取项目和分支。规则批准人批准时必须在职、已绑定，并且是 Maintainer / Owner。
- MR 审批人是可搜索的本组织在职成员，可未绑定；合并时始终以点击者实时的 GitLab 合并权限为准。
- 每次批准生成新版本，只影响之后新建的流程。`base_version` 是读取时的版本：并发修改要重新读取，不能覆盖。
- 停用后不再发现新 MR；重新获批即启用，「启用时间」从那一刻重新计算。
- 提交、飞书投递、批准启用、新 MR 待审批是四个独立状态，不能由前一个推断后一个。

## 接口契约：用于理解与定位，不是调用指南

接口依赖飞书原生登录的会话；写请求还校验同源 Origin、CSRF、版本和真实权限。Skill 只走 UI，没有独立 API key。

| 方法与路径 | 重点 |
|---|---|
| GET `/api/project-configuration` | `repository`、`branch` → `configuration`（含 `disabled`）与 `discovery` |
| POST `/api/project-configuration` | `action=disable`，本人须是 Maintainer/Owner |
| GET `/api/project-people` | `query` 搜人；`person` 预检规则批准人；`reviewer` 预估合并权限 |
| GET `/api/project-label` | 标签是否存在 |
| POST `/api/enrollments` | 创建待审批申请（页面生成 `request_id`），不会直接启用 |
| GET/POST `/api/enrollments/{id}` | 详情；`approve/reject/transfer` 由审批人操作，`withdraw` 由申请人操作 |

人员 ID 只来自页面的验证搜索结果，不请用户提供，也不从别的飞书应用拷贝。

## 故障处理

| 现象 | 下一步 |
|---|---|
| 页面一直转圈或连接超时 | 入口只对公司网络 / VPN 开放；先连 VPN 再打开，不要据此判断服务宕机 |
| 在飞书中打开 / feishu_client_required | 普通浏览器不能登录。交付预填链接，由用户在飞书中打开 |
| 正在验证身份 / 401 | 等原生登录自动完成；需要授权时交用户本人处理 |
| 需要绑定 GitLab / 428 | 用户点「绑定 / 更新 GitLab 授权」或打开 `/bind`，用本人账号 |
| `/apply` 提交后显示“没有提交成功 … send_scope_missing / 99991679” | 本人的授权里缺少发送权限：重新提交并在飞书授权弹窗点允许；仍失败时改用「改为复制后发给机器人」，并把页面上的阶段和错误码交给服务 owner |
| `/apply` 显示“提交结果待确认” | 可能已发出：先看机器人私聊；没有就点「返回修改后重试」，沿用同一申请编号，不会重复创建 |
| 仓库或分支无法读取 / 403、404 | 核对完整路径、准确分支和本人读取权限；GitLab 可能隐藏无权访问的项目，不能直接说项目不存在 |
| 没有匹配人员 | 用飞书姓名、别名、单字或完整拼音，不用 GitLab 用户名、手机号或邮箱 |
| 规则批准人不可选 | 已绑定但不是 Maintainer/Owner，换人；未绑定可以选 |
| 审批人显示「无合并权限」 | 可以保留；告诉用户此人同意后，需转交有权限的人才能合并 |
| 项目中还没有标签 | 找有标签管理权限的人在 GitLab 创建，不要换成近似标签 |
| 配置或审批状态已变化 / 409 | 先确认是不是同一申请结果未知；否则重新读取，核对用户原意 |
| 提交超时 / 上次提交结果待确认 | 用同一账号点「检查上次提交的申请」：存在就复用；明确不存在才用原编号重试；仍不确定就报告待确认 |
| 审批已结束 / 410 | 不能据此判断通过与否，回项目页读取实际启用版本 |
| 批准人的 GitLab 授权已失效 / 已没有项目 Maintainer 权限 | 新 MR 暂停或由名单中的维护者代读；提交新申请更换批准人 |
| 目标分支不存在 / 项目不可用 | 分支已删除改名或项目已归档；确认后重新接入正确分支，或停用此分支 |
| 被设为 Reviewer/Assignee 但没收到提醒 | 本人未绑定（绑定后不补发旧指派）、MR 是 Draft、或是自己指派给自己 |
| 受保护分支 MR 没有自动进飞书 | 全局审批未开启（看 `/projects`「默认规则」），或 MR 没有已绑定的 Reviewer/Maintainer（作者除外）；需要时配置分支规则或请 Maintainer 绑定 |
| 已启用但旧 MR 没有待办 | 启用前创建的 MR 不补发，用启用后新建的 MR 验证 |
| 新 MR 超过 10 分钟仍无待办 | 核对启用时间、准确目标分支、标签大小写与全称、非草稿；不要重复提交申请 |

## 可核查来源

以下链接固定在 main `615adc3`；服务后续变更时同步更新提交号并重新核对。

- [分支规则页面](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/web/projects.html) · [脚本](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/web/projects.js)
- [绑定页](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/web/bind.html) · [仓库权限申请页](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/web/apply.html)
- [接口与权限校验](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/enrollment.go)
- [分支规则的新 MR 发现](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/discovery.go) · [全局发现与审批](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/global_discovery.go) · [指派提醒](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/global_notify.go)
- [全局规则与发布顺序](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/docs/requirements/global/plan.md) · [接入说明与限制](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/docs/project-onboarding.md)
- [申请页直接提交](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/access_send.go) · [仓库核对](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/access_repository.go) · [GitLab 404 入口](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/from_gitlab.go)
- [固定原生登录](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/615adc34c2ef3386676cb043c258fab2f9f080ea/internal/server/web/client-login.js)
