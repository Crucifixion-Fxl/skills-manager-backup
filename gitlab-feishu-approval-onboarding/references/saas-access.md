# gitlab-feishu-approval-onboarding：认证与源码入口

日常认证正本：[auth-discovery.json](auth-discovery.json)；执行配置：[auth-profile.json](auth-profile.json)；源码、候选版本与部署缺口：[source-discovery.json](source-discovery.json)。原业务契约：[SKILL.md](../SKILL.md)。

认证路由：Feishu client native identity + current user GitLab OAuth。

默认生成预填的飞书端内链接（见 [界面与接口参考](api-reference.md#预填参数)），由用户在飞书中打开、选人并提交。宿主能操作飞书窗口时，在窗口内打开 /projects，复用会话或经 /auth/feishu/client 原生验证；本人绑定 GitLab 时完成自身 OAuth。

服务端 session cookie __Host-approval-session，Secure/HttpOnly，7 天；CSRF 与一次性 state 为独立门禁。无面向 Skill 的 PAT 登录。

身份与权限：页面本人姓名、GitLab 绑定、项目读取与审批人 Maintainer/Owner 预检；cookie 存在不证明权限。

失效与撤销：POST /auth/logout 撤销当前会话（Origin+CSRF）；session 7d；离职/停用时服务撤销该用户全部会话。GET /auth/status 只返回 provider 是否配置（feishu/gitlab），不是用户身份探针。已失效时走飞书原生重新验证，不导出 Cookie/PAT。

2026-11-16 只读核对：上午集群镜像 f6802fa4 对应 main f6802fa；09:22 UTC 后集群镜像 615adc34 对应 main 615adc3（含 /apply 直接提交、仓库核对、GitLab 404 入口）；入口 /bind（绑定）、/apply（仓库权限申请，归 gitlab Skill）、/projects（分支规则），只对公司网络 / VPN 开放。全局 MR 指派提醒已开启，全局审批为影子模式。未登录、未调用业务 API。

2026-10-12 只读核对：集群镜像 2437e67 对应 main 1a71e49（含标签触发）。预填、停用、撤回等能力随服务 MR !42 发布，使用前以页面实际控件为准。未登录、创建 Token 或调用业务 API。已有 runtime profile/fixture 的验收边界保留，新的发现不自动使 delegated profile 可执行。

人工网页登录使用 [web-access](../../../agent-harness/web-access/SKILL.md)；首次接入或漂移使用 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)，按 [source-policy](../../../agent-harness/platform-onboarding/references/source-policy.md) 分别记录 source/fixture/runtime。凭据只经宿主安全注入，不打印、不写聊天、仓库或命令行；本次扫描不读取私人凭据。业务写入继续服从原 owner 审批/发布/回读门禁。
