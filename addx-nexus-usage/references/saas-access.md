# nexus：认证与官方能力路由

平台 owner：`addx-nexus-usage`。业务与门禁正本：[SKILL.md](../SKILL.md)；[认证 profile](auth-profile.json)；[认证发现事实](auth-discovery.json)。provider 保留 `delegated`，这表示委派现有契约，不表示统一 runtime provider 已接入。

## 目标与已有凭据

NEXUS_URL=https://nexus-sg.addx.live; anonymous download inside network allowlist; upload Basic NEXUS_USER/NEXUS_PASSWD (legacy NEXUS_PASS only existing Java templates).

环境/域名/profile 以 owner SKILL 为准；只使用本次目标，不扫描其它 profile 或失败后自动换环境。凭据通过批准机制私密注入；不在命令参数、日志、聊天、仓库或回执中输出。

### 本机管理员 API 鉴权

对已授权的 Nexus SG 管理操作，可通过 [credential-provider](../../../security/credential-provider/SKILL.md) 使用公司 Vaultwarden 中的 `NEXUS_ADMIN_USER` 和 `NEXUS_ADMIN_PASSWORD`。由凭据维护人配置这两个 Hidden 自定义字段，读取权限按维护职责分配。CI 发布继续使用项目自己的发布凭据。

1. 在管道左侧的独立子 shell 内关闭命令追踪，捕获并应用 `credential-provider env --shell zsh --no-sso-token` 的输出。CLI 会导出当前可读的所有字段。左侧只用 shell 内置 `printf` 将上述两个字段写到管道，右侧的请求进程由原始调用方启动，通过 stdin 接收这两个值。这样请求进程不会继承左侧的其他凭据。向 `https://nexus-sg.addx.live` 发 HTTPS Basic Auth 请求，关闭请求重定向。
2. 先读取目标账号或角色。Nexus SG 的只读探针可调用 `GET /service/rest/v1/security/roles/nx-admin`。HTTP 200 证明本次角色读取成功。按授权执行实际变更后，通过对应 GET 回读结果。[账号与角色操作](ci-publish.md#选择和授权发布账号)
3. 凭据缺失、会话锁定或过期时，按 [Vaultwarden 的恢复说明](../../../security/vaultwarden/SKILL.md) 让用户在本机解锁或续登。管理员也可以在本机通过不回显的终端提示输入现有 Nexus 密码，或使用已登录的管理界面。

## 缺凭据与登录恢复

No Feishu SSO. Request an upload account from the [Nexus maintainer](../SKILL.md#description). CI uses a team account. For anonymous download failures, check VPN, the network allowlist, and the repository URL.

人工网页登录使用 [web-access](../../../agent-harness/web-access/SKILL.md)。网页 Session、平台 Token、CLI credential 是不同能力；不因为某个入口已登录就宣称另外两种可用。创建/撤销凭据必须另有明确授权。

## 身份、权限与生命周期

Target repository read/download and admin-supplied user/role repository privileges; anonymous success does not identify upload subject. No stable self-subject API established.

维护人或有权限的 Nexus 管理员负责发放、轮换和禁用本地上传账号。账号与角色可通过 Security → Users / Roles 管理，也可由管理员通过 HTTP Basic Auth 调用官方 REST API。具体步骤见 [Nexus CI 接入与发布](ci-publish.md)。

只读探针失败时，分别核对该实例的身份、权限和网络。写入权限按实际请求及回读结果核验。

## 部署版本与官方入口

2026-11-27，Nexus SG 的 [实例 Swagger](https://nexus-sg.addx.live/service/rest/swagger.json) 回报 `3.92.0-03`，管理页面显示 Community Edition。Swagger 列出了 `GET / POST /service/rest/v1/security/users` 和 `GET / POST /service/rest/v1/security/roles`。账号管理和 PyPI 发布使用本地账号及 HTTP Basic Auth。Sonatype User Token 是付费版能力，其 name code 和 passcode 供支持的客户端用作 Basic Auth 凭据。npm、Dart Pub 和 NuGet 的格式专用认证按实例启用情况及客户端要求核对。[Sonatype User Tokens](https://help.sonatype.com/en/user-tokens.html)

[官方认证/CLI reference](https://help.sonatype.com/en/authentication.html)。完整业务 API 按部署版本查询官方资料和 owner SKILL，保留 AddX 环境规则/私有扩展，不复制公开 API 全集。首次接入或具体版本、认证、接口漂移交给 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)；日常复用先读本 owner reference。

### 清理能力

Nexus SG 社区版 `3.92.0-03` 已核对 **Settings → Repository → Cleanup Policies** 管理入口。公开 Swagger 未列出 Cleanup Policies API，`GET /service/rest/v1/cleanup-policies` 返回 404。策略绑定、预览和定时执行待实例验收。Sonatype 当前 Cleanup Policies 文档页的适用版本标记列出 Pro、Pro+ 和 Enterprise。[实例 Swagger](https://nexus-sg.addx.live/service/rest/swagger.json) · [Sonatype Cleanup Policies](https://help.sonatype.com/en/cleanup-policies.html)

## 证据边界

- 2026-10-07 的发现工作核对了 owner 契约和官方文档，统一 provider 的运行验证仍待完成。
- 2026-11-29，GolfMetrics 的正式版和开发版均已通过实际 CI 发布，并从 `pypi-group` 下载、比对 SHA-256、隔离安装及调用验证。账号的实时权限以 Nexus 角色配置及授权工单为准。[GolfMetrics 验收](https://gitlab.addx.ai/ALGO/golfmetrics/-/issues/3#note_1224326)
- 2026-11-30，本机 Codex 通过 `credential-provider` 按次注入 Vaultwarden 凭据。Nexus SG 的角色和用户只读请求均返回 200，同一角色接口的匿名请求返回 403。
- 同一鉴权方式已验证 Nexus SG 管理员写入与回读。包括创建 Raw hosted 仓、创建发布角色和本地账号、启用账号，以及向现有角色追加指定仓的删除权限。统一 runtime provider 仍待验证。[Raw 接入回执](https://gitlab.addx.ai/engineering/skills/-/issues/485#note_1227839) · [删除权限回执](https://gitlab.addx.ai/DEV/nexus-sg/-/work_items/8#note_1228529)
