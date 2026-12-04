# harbor：认证与官方能力路由

新增统一 CLI 路径见 [cli-sso.md](cli-sso.md)，契约/原凭据消费与旧入口并存；本批生产状态单独记录。

平台 owner：`harbor`。业务与门禁正本：[SKILL.md](../SKILL.md)；[认证 profile](auth-profile.json)；[认证发现事实](auth-discovery.json)。provider 保留 `delegated`，这表示委派现有契约，不表示统一 runtime provider 已接入。

## 目标与已有凭据

HARBOR_HOST + HARBOR_USERNAME/PASSWORD Basic for API; scoped robot credentials for registry, exact host-specific Docker auth. CN canonical /service/token realm may use -pub while registry is private.

环境/域名/profile 以 owner SKILL 为准；只使用本次目标，不扫描其它 profile 或失败后自动换环境。凭据通过批准机制私密注入；不在命令参数、日志、聊天、仓库或回执中输出。

## 缺凭据与登录恢复

Have authorized admin issue project/system robot with intended scopes; use docker login --password-stdin only when authorized. Do not print robot secret as old business example suggests.

人工网页登录使用 [web-access](../../../agent-harness/web-access/SKILL.md)。网页 Session、平台 Token、CLI credential 是不同能力；不因为某个入口已登录就宣称另外两种可用。创建/撤销凭据必须另有明确授权。

## 身份、权限与生命周期

GET /api/v2.0/users/current for human account where supported; target project/repository read plus registry Bearer challenge realm/service/scope. Robot identity comes from robot metadata, not assumed human endpoint.

Robot creation/refresh/disable/delete per supported version; expires_at and project/system scopes differ. Push automation also needs pull for HEAD manifest; token realm endpoint consumes account credential.

只读探针失败按该实例的身份/权限/网络分别定位；HTTP 200、配置存在和本地模拟都不是完整资源权限证明。这里只描述探针，本轮没有执行。

## 部署版本与官方入口

GET /api/v2.0/systeminfo harbor_version; CN registry/token realm/domain aliases retained exactly per SKILL deployment evidence, no automatic host migration.

[官方认证/CLI reference](https://goharbor.io/docs/2.14.0/administration/robot-accounts/)。完整业务 API 按部署版本查询官方资料和 owner SKILL，保留 AddX 环境规则/私有扩展，不复制公开 API 全集。首次接入或具体版本、认证、接口漂移交给 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)；日常复用先读本 owner reference。

## 证据边界

2026-10-07：source-verified = 已读取 owner 契约并研究官方入口；fixture 未运行（仅 reference 变更）；runtime pending = 未登录、未创建线上 Token、未做线上业务调用。当前部署版本、实际 subject、目标资源权限和撤销效果尚未验收。
