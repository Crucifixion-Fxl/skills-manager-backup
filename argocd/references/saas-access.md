# argocd：认证与官方能力路由

统一 CLI 可选路径及实例条件见 [cli-sso.md](cli-sso.md)，原认证入口保留，验证状态单列。

平台 owner：`argocd`。业务与门禁正本：[SKILL.md](../SKILL.md)；[认证 profile](auth-profile.json)；[认证发现事实](auth-discovery.json)。provider 保留 `delegated`，这表示委派现有契约，不表示统一 runtime provider 已接入。

## 目标与已有凭据

ARGOCD_SERVER + ARGOCD_AUTH_TOKEN or selected official argocd context; Bearer.

环境/域名/profile 以 owner SKILL 为准；只使用本次目标，不扫描其它 profile 或失败后自动换环境。凭据通过批准机制私密注入；不在命令参数、日志、聊天、仓库或回执中输出。

## 缺凭据与登录恢复

Target UI uses LOG IN VIA CASDOOR, Feishu login; argocd login --sso only after server/callback verification. CN tech-service endpoints argocd-cn-tech-service-tke.addx.live (primary) and argocd-cn-tech-service.addx.live (additionalUrls) belong to the same verified TKE instance (2026-10-19); see ../cicd-developer/references/cn-tencent-migration.md relative to the owner skill. Endpoint probes do not verify interactive SSO or resource permissions; check the selected subject and target resource separately. Do not fall back to legacy or AWS CN.

人工网页登录使用 [web-access](../../../agent-harness/web-access/SKILL.md)。网页 Session、平台 Token、CLI credential 是不同能力；不因为某个入口已登录就宣称另外两种可用。创建/撤销凭据必须另有明确授权。

## 身份、权限与生命周期

argocd account get-user-info and argocd account can-i get applications <project>/<app>; explicit cluster/server plus project/app RBAC.

Authorized local accounts with apiKey capability may use argocd account generate-token; delete token by ID via account delete-token. SSO session JWT is separate; never assume SSO subject may generate local API key.

只读探针失败按该实例的身份/权限/网络分别定位；HTTP 200、配置存在和本地模拟都不是完整资源权限证明。这里只描述探针，本轮没有执行。

## 部署版本与官方入口

argocd version against selected server or GET /api/version; choose matching release docs and instance Swagger /swagger/index.html.

[官方认证/CLI reference](https://argo-cd.readthedocs.io/en/stable/user-guide/commands/argocd_account/)。完整业务 API 按部署版本查询官方资料和 owner SKILL，保留 AddX 环境规则/私有扩展，不复制公开 API 全集。首次接入或具体版本、认证、接口漂移交给 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)；日常复用先读本 owner reference。

## 证据边界

2026-10-07：source-verified = 已读取 owner 契约并研究官方入口；fixture 未运行（仅 reference 变更）；runtime pending = 未登录、未创建线上 Token、未做线上业务调用。当前部署版本、实际 subject、目标资源权限和撤销效果尚未验收。
