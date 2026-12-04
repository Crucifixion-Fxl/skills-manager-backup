# jenkins：认证与官方能力路由

统一 CLI 可选路径及实例条件见 [cli-sso.md](cli-sso.md)，原认证入口保留，验证状态单列。

平台 owner：`jenkins`。业务与门禁正本：[SKILL.md](../SKILL.md)；[认证 profile](auth-profile.json)；[认证发现事实](auth-discovery.json)。provider 保留 `delegated`，这表示委派现有契约，不表示统一 runtime provider 已接入。

## 目标与已有凭据

JENKINS_USER/JENKINS_TOKEN or expressly approved Codex credential file, Basic injected via stdin curl config; controller selected by job URL.

环境/域名/profile 以 owner SKILL 为准；只使用本次目标，不扫描其它 profile 或失败后自动换环境。凭据通过批准机制私密注入；不在命令参数、日志、聊天、仓库或回执中输出。

## 缺凭据与登录恢复

User configures API token in selected controller user Configure; legacy password route remains owner-specific. IdP not documented; no cross-controller retry by default.

人工网页登录使用 [web-access](../../../agent-harness/web-access/SKILL.md)。网页 Session、平台 Token、CLI credential 是不同能力；不因为某个入口已登录就宣称另外两种可用。创建/撤销凭据必须另有明确授权。

## 身份、权限与生命周期

GET /whoAmI/api/json and target job /api/json; verify authenticated user plus Overall/Read and Job/Read. No crumb needed for read-only probes.

User API token generate/revoke in Configure. API token auth may exempt crumb on modern Jenkins, but existing owner write crumb gate remains until version-specific verification.

只读探针失败按该实例的身份/权限/网络分别定位；HTTP 200、配置存在和本地模拟都不是完整资源权限证明。这里只描述探针，本轮没有执行。

## 部署版本与官方入口

Root API response X-Jenkins: historical next 2.462.1, legacy 2.225. Match controller, folders/plugins and version, not just newest host.

[官方认证/CLI reference](https://www.jenkins.io/doc/book/system-administration/authenticating-scripted-clients/)。完整业务 API 按部署版本查询官方资料和 owner SKILL，保留 AddX 环境规则/私有扩展，不复制公开 API 全集。首次接入或具体版本、认证、接口漂移交给 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)；日常复用先读本 owner reference。

## 证据边界

2026-10-07：source-verified = 已读取 owner 契约并研究官方入口；fixture 未运行（仅 reference 变更）；runtime pending = 未登录、未创建线上 Token、未做线上业务调用。当前部署版本、实际 subject、目标资源权限和撤销效果尚未验收。
