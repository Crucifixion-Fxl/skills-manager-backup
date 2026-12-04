# superset：认证与官方能力路由

平台 owner：`superset`。业务与门禁正本：[SKILL.md](../SKILL.md)；[认证 profile](auth-profile.json)；[认证发现事实](auth-discovery.json)。provider 保留 `superset-service`，这表示委派现有契约，不表示统一 runtime provider 已接入。

## 目标与已有凭据

SUPERSET_URL=https://superset-us.addx.live; service account SUPERSET_USER (canonical; SUPERSET_USERNAME only if unset)/SUPERSET_PASSWORD; SUPERSET_EXPECTED_USER enforces selected service identity and mismatch stops before network produces JWT via /api/v1/security/login. login2 service-account browser route is distinct.

环境/域名/profile 以 owner SKILL 为准；只使用本次目标，不扫描其它 profile 或失败后自动换环境。凭据通过批准机制私密注入；不在命令参数、日志、聊天、仓库或回执中输出。

## 缺凭据与登录恢复

Service account may use login2 with CSRF/Referer/User-Agent/same cookie jar per local reference. Personal users use SSO; redirect from login2 to /login/ is failure and never automatic fallback.

人工网页登录使用 [web-access](../../../agent-harness/web-access/SKILL.md)。网页 Session、平台 Token、CLI credential 是不同能力；不因为某个入口已登录就宣称另外两种可用。创建/撤销凭据必须另有明确授权。

## 身份、权限与生命周期

GET /api/v1/me/ when available and authorized chart/dashboard metadata; target API/page readability verifies session. Confirm roles and database dataset access; CSRF token is not identity.

JWT expiry from actual response/config; renew only approved service account flow. Session logout and JWT expiry are distinct; no universal JWT revoke endpoint established.

只读探针失败按该实例的身份/权限/网络分别定位；HTTP 200、配置存在和本地模拟都不是完整资源权限证明。这里只描述探针，本轮没有执行。

## 部署版本与官方入口

Deployment image/About/version from owner plus /swagger/v1 instance spec; historical approximate 1-hour expiry not guaranteed.

[官方认证/CLI reference](https://superset.apache.org/docs/api/)。完整业务 API 按部署版本查询官方资料和 owner SKILL，保留 AddX 环境规则/私有扩展，不复制公开 API 全集。首次接入或具体版本、认证、接口漂移交给 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)；日常复用先读本 owner reference。

## 证据边界

2026-10-07：source-verified = 已读取 owner 契约并研究官方入口；fixture 未运行（仅 reference 变更）；runtime pending = 未登录、未创建线上 Token、未做线上业务调用。当前部署版本、实际 subject、目标资源权限和撤销效果尚未验收。

## 员工 CLI 原 SSO（开发分支）

新增 [原 SSO 与业务入口](saas-access-sso.md)、[认证契约](auth-contract.json) 与两个脚本：`saas_access_auth.py` 只通过 CLI 私有管道处理原登录/身份验证；`saas_access_request.py` 是默认业务消费者，内部获取原 Cookie 后调用原后端，不向模型输出凭据；`saas_access_read.py`保留GET命令兼容，不限定业务路径。两者不维护实例清单，使用本次选定目录目标；现有 JWT/login2 为显式独立路径。

2026-11-23：固定官方 Authentik 2026.8.4、官方 ak/Agent 0.73.0 和原 Superset 登录模块的隔离 Linux 旅程通过：普通员工授权、目录、原 Cookie、原用户、允许/拒绝看板、缓存及本业务脚本。原后端未改；真人飞书/公司策略、生产与区域双实例尚未验收，具体证据以身份项目 E2 记录为准。
