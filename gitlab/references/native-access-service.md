# 通过公司服务申请 GitLab 仓库访问

## 可用性与职责

本能力对应 [engineering/skills#419](https://gitlab.addx.ai/engineering/skills/-/issues/419)，实施v4与已接受全实例a2、统一主应用a3的契约。

**运行状态（2026-11-16 只读核对：服务 main 与集群镜像均为 `615adc3`）**：2026-11-13 在主应用A（现名「GitLab审批助手」）上线，11:12 UTC 起覆盖全实例。
同日完成一次真实验收：申请人私聊机器人提交→服务创建原生或签实例→真实 Maintainer 在飞书通过→以其本人 OAuth 写入 Developer/长期，GitLab 回读一致
（[部署 Task #8](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/work_items/8)）。那次消息由申请人在飞书客户端手动发送；下文 lark-cli 本人发送路径仍需在实际 profile 上验证收发相通。
健康检查成功不等于业务可用；服务或应用配置变更后重新核对。

用户侧要点：
- 真人用户最省事的入口是 `/apply`（2026-11-16 起直接提交，已真实验收）：填角色、期限、理由后点「提交申请」，飞书弹一次授权（`im:message` 与 `im:message.send_as_user`），服务用这次授权以本人身份把同格式消息发到本人与机器人的私聊，之后走同一受理流程；授权令牌只在这一次请求中使用、不保存。页面会先核对仓库是否存在、本人当前级别，不存在或已有该角色时不提交。入口只对公司网络 / VPN 开放。
- 给用户预填仓库：`https://applink.feishu.cn/client/web_url/open?mode=window&url=<URL 编码的 https://gitlab-feishu-approval.addx.live/apply?repository=<仓库路径>>`。GitLab 404 页面的「在飞书申请这个仓库的权限」按钮也走这条链接。
- 本节下文的 lark-cli 本人发送路径主要供 Agent 代用户提交；用户自己在场时优先给上面的预填链接。
- 服务会私聊申请人：已提交审批（含审批人）、未能提交（含原因）、已开通、写入失败、未通过（2026-11-13 上线，2026-11-16 已有真实发送）。消息只是通知，结果以 GitLab 回读为准。
- 直接在飞书审批中心发起的「GitLab 仓库权限申请」不会被处理（服务只认自己创建的实例），不要引导用户走那里。
- 审批人只取已在服务绑定 GitLab 的有效 Maintainer/Owner。一个都没有时申请会被阻塞（`manager_discovery_unavailable`），需要仓库 Maintainer 先打开 `/bind` 绑定，再重新申请。

固定服务仓库为 `DEV/gitlab-feishu-approval`；a3复用既有主应用A `cli_aa392dcc3eb81bd9`，定位为「GitLab扩展」，保留原MR/AX及本人GitLab绑定。原独立B `cli_aa67346cf322dc03`只作历史/遗留事务来源，不能用B的发布或消息证据证明A可用。机器人是应用的交互能力。只有后台官方 SDK 与飞书开放平台建立 WebSocket；Skill 调消息 API，不维持连接、不创建原生审批实例、不获得后台凭据。

服务读取目标 GitLab 的有效 Maintainer/Owner，排除申请人、机器人和失效身份，将可靠映射的候选填入原生 OR 审批节点，任一真人通过即可。最终角色/期限可不同于申请值，执行者是唯一实际批准者的本人 OAuth。只读发现身份不用于成员写入。

固定GitLab实例内当前及未来所有group/repo（含个人命名空间）自动接入，无逐资源登记。服务不可用、目标无法可靠核实或无合格候选时，明确阻塞原因，转到 [原生请求与负责人交接](access-requests.md) 判断可行路径。不能换管理员身份、改为整个组申请或绕过服务直接创建同模板审批单。

## 1. 本人、目标与必要参数

沿用 GitLab owner 的本人认证契约，核对 `glab api --hostname gitlab.addx.ai user`。收集目标、用途、最小角色和期限；已有明确申请授权则继续，不重复确认已有信息。私有仓库返回404不能区分不存在与不可见，也不能因此认定申请人没有资格。

目标接受完整 `namespace/repo`、HTTPS/SSH clone、现代 GitLab 文件/MR/Issue等深链接。保留多级子组、剥离 query/fragment。旧式歧义链接、仓库简称与未核实 Pages 映射需要补充源 repo；不任意抓取 URL 或枚举隐藏仓库。

使用随 Skill 分发的纯本地 helper，路径由已加载 Skill 目录定位：

```bash
python3 <skill-root>/scripts/access_request.py normalize --target 'https://gitlab.addx.ai/infra/mlflow/-/blob/main/deploy.yaml'
```

helper 得到候选不证明资源存在。向用户展示规范化目标和申请参数；变更目标或参数需要相应新授权。

## 2. 准备不可变的重试记录

角色为 Guest10、Reporter20、Developer30、Maintainer40，按原操作需要选择最小角色。期限为 `长期` 或未来 `YYYY-MM-DD`，原生到期是日期语义。已有直接成员只支持长期提权；不把短期申请改为长期，不声称到期恢复旧角色。

在任务私有目录准备记录，真实路径不可放入仓库、聊天或共享目录：

```bash
python3 <skill-root>/scripts/access_request.py prepare \
  --target 'infra/mlflow' --purpose '排查部署配置' --role 20 --expiry '长期' \
  --journal <private-task-dir>/request.json
```

helper 只生成规范化消息和0600记录，不联网、不发送、不授权。重复同参数使用同一记录和 UUID；相同编号改参数会拒绝。记录损坏、提交结果未知时先核实，不能删除记录后重新生成编号来重试。目的字段不得包含凭据、代码或无关个人信息。

线协议示例：

```json
{"version":1,"command":"request","request_id":"<UUID>","repository":"infra/mlflow","purpose":"排查部署配置","requested_role":20,"requested_expiry":"长期"}
```

消息中不加入 tenant、申请人、审批人列表、最终授予值、Token 或任意执行指令。服务从飞书可信 sender 获取本人身份并独立验证全部参数；本地记录不是授权凭证。

## 3. 用本人身份提交给已验证的GitLab扩展应用

先读取公司 `feishu-channel-rules` 和本机批准的 lark-cli/profile 策略，再读取 CLI 内置 `lark-shared`、`lark-im/references/lark-im-messages-send.md`。显式绑定已批准 profile 和 `--as user`，不切换默认 profile，不因缺 scope 改用 bot 身份。

收件人必须是通过实际应用资料及已验证本人会话唯一确认的本统一应用A；不能拿B或其他应用的open_id拼接使用，也不能猜 chat_id。本人发送 API 与目标应用私聊事件是否真正相通必须有实际验证。缺少用户授权/范围时按 lark-shared 恢复，不能把消息发送回执当成服务受理。

发送前按公司路由规则立即核对同 profile 的 whoami。仅在用户已授权目标和申请内容后，由 Agent 使用确定的会话、记录中的原始文本和相同稳定键发送：

```text
<approved lark-cli invocation> --profile <approved-profile> im +messages-send
  --as user --chat-id <verified-p2p-chat-id>
  --text <exact-prepared-JSON> --idempotency-key <same-request-UUID>
```

实际调用使用结构化 argv，直接读私有记录到进程内，不用 `eval`/`source`、不把用户文本拼进 shell。只有实际 scope 与已核实收件人匹配时才发送；不得用“全员可用”推断每位用户已经完成 OAuth。

保存消息回执中的 message_id/chat_id 和原请求编号。它只证明消息 API 接受发送。必须取得服务对同编号的受理/原生实例回执，才能报告审批已创建。服务回执（2026-11-16 起）以消息卡片回复在原消息下：标题是状态的中文说明，页脚为 `申请编号 <request_id> · 状态 <state>[ · 审批单 <instance_code>]`，审批入口是卡片上的「查看审批」按钮（飞书 AppLink）；按页脚的编号和状态核对，不要只看标题。服务创建超时的 unknown 保留待核实，不换 UUID、不直接调原生创建补单。

## 迁移期间的原请求

发送前连同原请求编号核对实际投递的App ID、本人会话和原消息回执。已投递B或结果未知的记录继续按原应用/实例核实，不改App ID/会话后重发A，不删记录重新生成编号。来源无法核实就阻塞并请求原记录回读；新A请求须有明确新申请授权，不能借迁移自动重建旧审批。

A的bot会话、审批定义、真实消息/OR/OAuth已于2026-11-13验收（见上）；仍不猜A bot open_id，不回退B发送。B遗留请求/unknown与恢复所需凭据由服务owner处理，确认终态/恢复证明后才退役；Skill不替代此判断。

## 4. 查询、撤回与结果核验

用同一本人身份、原请求实际绑定的同一应用会话发送 helper 生成的状态或撤回消息：

```bash
python3 <skill-root>/scripts/access_request.py status --request-id '<original-UUID>'
python3 <skill-root>/scripts/access_request.py withdraw --request-id '<original-UUID>'
```

查询是只读；撤回必须来自明确撤回授权。请求编号不赋予读取或撤回他人申请的权利。原生审批决定、服务授权状态、GitLab实际访问分别核对；服务回执必须与本人和原编号匹配。

审批人只在原生飞书审批中决策，可调整最终角色/期限。Skill不代替真人判断，不自动同意业务申请；没有实际通过任务、自批、负责人失去权限或未登记实例都不应触发成员写入。成员写入unknown时只读对账，不盲目重写或自行删除来源不明的成员。

获批后用申请人自己的 glab/原入口验证原操作。读取成功不证明可push，分支保护也不一定靠提权解决。Pages按实际访问设置与原页面核验最小角色，不承诺某个角色适用于所有Pages。

回执区分：消息已发送、服务已受理、原生审批已创建、待审批、拒绝/撤回、已批准待授权、未知/阻塞、实际生效。仅返回必要的请求编号、真实原生入口、申请/批准差异及验证结果，不暴露候选全量目录或后台凭据。

## 事实与维护

- [服务 v4 设计](https://gitlab.addx.ai/DEV/gitlab-feishu-approval/-/blob/codex/419-gitlab-access-design/docs/design/repository-access/service-message-intake.md)
- [飞书官方长连接](https://open.feishu.cn/document/ukTMukTMukTM/uYDNxYjL2QTM24iN0EjN/event-subscription-configure-)
- [GitLab 项目有效成员](https://docs.gitlab.com/api/project_members/)

[已接受a3与迁移边界](https://gitlab.addx.ai/engineering/skills/-/issues/419#note_1001712)明确统一A目标；这不是应用或服务部署回执。以上是实施与运行契约，不能当部署回执。服务和应用配置变更后，更新对应部署/真实消息/审批/授权验收证据，再启用流程。
