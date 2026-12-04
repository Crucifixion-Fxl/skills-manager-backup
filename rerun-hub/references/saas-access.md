# Rerun Hub 接入与认证

平台 owner：`rerun-hub`。认证正本：[auth-discovery.json](auth-discovery.json)；执行配置：[auth-profile.json](auth-profile.json)。日常认证由 [web-access](../../../agent-harness/web-access/SKILL.md)协调，首次或变化由 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)更新本 owner。

业务命令和现有门禁仍由 [rerun-hub-data](../../../data/rerun-hub-data/SKILL.md)承担。本平台 owner 保存实例、登录/Token、身份权限和官方能力路由；业务消费者不复制认证事实。已有 CLI/客户端属于原实现，调用前读取本 owner 的认证契约。

只有 source 证据时保持 delegated/runtime pending；未验证部署版本、身份和资源权限不能宣称已接入。申请/撤销凭据或业务写入沿用本次明确授权及原业务门禁，未知结果先对账，不自动重放。凭据仅私有注入，不写仓库、日志、argv或聊天。

## 实例与协议

| 区域 | Console、HTTP API（`RERUN_HUB_HTTP`） | 原生 SDK（`RERUN_HUB_URL`） |
|---|---|---|
| Staging US | `https://rerun-hub-staging-us.addx.live` | `rerun+https://rerun-hub-staging-us.addx.live` |
| Staging EU | `https://rerun-hub-staging-eu.addx.live` | `rerun+https://rerun-hub-staging-eu.addx.live` |
| Prod US | `https://rerun-hub-us.addx.live` | `rerun+https://rerun-hub-us.addx.live` |
| Prod EU | `https://rerun-hub-eu.addx.live` | `rerun+https://rerun-hub-eu.addx.live` |

入口需要办公网/VPN。443 同一主机按 Content-Type 分流，`application/grpc` 和 `application/grpc+proto` 进入原生 gRPC，浏览器、gRPC-Web 和 `/hub/v1/*` 走 HTTP 入口。浏览器/REST 使用 HTTPS URL，SDK 使用 `rerun+https://`，无需另配后端端口。先在目标区域不带凭据访问 `/health`，再以本人的同区域口令验证 `GET /hub/v1/me` 和必要的资源权限。HTTP 健康、SDK gRPC、浏览器身份及数据权限分别验证；列表类接口（`/hub/v1/datasets`、`/hub/v1/projects`、`/hub/v1/inbox`）按能力过滤返回空结果而非 `403`，与明确权限报错（`401`/`403`）及防探测 `404` 区分核验。Notebook 用 `rerun-sdk[catalog]==0.38.1`，以 `version_info()` 核对服务端。其他环境查[平台环境文档](https://pages.addx.ai/infra/ai-data-platform/site/docs/hub.html#environments)。

路由证据见 [US staging gRPC Ingress](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/hub/k8s/overlays/staging-us/ingress-grpc.yaml)、[EU staging gRPC Ingress](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/hub/k8s/overlays/staging-eu/ingress-grpc.yaml)、[US prod gRPC Ingress](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/hub/k8s/overlays/prod-us-restricted-admin/ingress-grpc.yaml)及 [EU prod gRPC Ingress](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/hub/k8s/overlays/prod-eu-restricted-admin/ingress-office-grpc.yaml)。

## 飞书登录与授权

1. 在目标环境和区域的 Console 用本人飞书身份登录，切到指定项目。在目录或「权限申请」选择目标资源、满足任务所需的最小角色和期限，提交本人申请。飞书审批通过后由 Hub 授权。可在 Console 查看进度并在需要时同步审批结果，再回读目标资源的权限。
2. 确认权限后在「我的口令」按任务选择用途。Notebook/SDK 取数或 RRD 下载选择 Notebook 只读凭据，明确勾选目标 Dataset、选择期限、填写备注。明文只显示一次，存入本人受控凭据存储并私有注入。已有口令的显式资源范围不随新增授权自动扩大。
3. 按原授权撤回申请或吊销本人口令。项目成员与授权回收由有管理权限的主体执行，先核对项目、主体、角色和范围，按控制台动作要求确认后执行并回读。权限不足时使用本人审批流程。

## 控制台动作

按当前目标环境的动作注册表和 HTTP OpenAPI 执行。[生成的动作清单及路由](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/web/console/skill/console-actions.md)（72 个动作）和 [OpenAPI](https://gitlab.addx.ai/infra/ai-data-platform/-/blob/3aa504781575d8cd61c5d61e18fb93835bbda844/hub/openapi.json)（121 个 HTTP 操作）绑定同一源码版本 `3aa50478`。执行前核对部署是否支持所需动作，按指令限定项目，名称查得到唯一对象后再操作，遵照前置检查及人工确认标记。动作文档中的 HTTP Base URL 对应本页的 `RERUN_HUB_HTTP`。写入后按清单回读状态，结果未知先对账。注意：该生成清单中的 `project.create` 仍列着旧路由 `access-requests`，实际项目创建请按[发布版 API 索引](release-api.md)调用专用接口 `POST /hub/v1/project-creation-requests`。飞书审批、成员授权/撤销、Token 签发和采集凭证管理均按清单与 OpenAPI 中的身份与资源边界执行。

项目导航（含已上线三级设置与尚在开发的新导航边界）、项目申请、权限包、访问复核、工作流、文件集/快照、收件箱、采集和 Buzz 频道/Agent 配置与投递验收均按[发布版 API 索引](release-api.md)定位。Staging 和生产使用各自的飞书应用，按目标环境核对申请和审批实例。
