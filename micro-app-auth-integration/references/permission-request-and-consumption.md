# 权限申请与消费：逐步接入

本页说明业务资源怎样做到「能申请、能审批、能检查、能列出、能撤权」。事实核对自平台 `WEB/micro_app_platform` master `7ff11ae3a12428696c88cfe7bdca8a291622395a`，引用写成 `文件:行`（路径相对平台仓根目录）。其他版本须按固定 SHA 重新核对，不沿用本页结论。标「未在本页核对」的项须先按固定 SHA 核对源码或在目标环境读回。规则摘要见 [SKILL.md](../SKILL.md)，平台登记门禁见 [platform-registration.md](platform-registration.md)。

## 0. 先选资源模型

| 资源 | SpiceDB 类型与 ID | 可申请的入口 | 授予的关系 |
| --- | --- | --- | --- |
| 应用入口 | `base/app:<app>` | 宿主路由守卫弹框（`app`）；Facade 只允许 `access` | `accessor`（`access`）、`reader`、`admin` |
| 宿主页面 | `base/view:<view>` | 宿主路由守卫弹框（`view`） | `reader` / `updater` / `manager` |
| 业务子资源（项目、数据集、实验） | `base/permission_resource:<app>/<path>` | 只有应用后端经 Facade 提交 | `reader` / `updater` / `manager` |
| 工厂范围子资源 | `base/tenant_permission_resource:<app>/factory/<id>/...` | 只有应用后端经 Facade 提交，带 `applicantScopeKey` | 同上，另需租户成员资格 |

怎样选类型：

- 资源属于某个工厂（租户）范围、申请时要带 `applicantScopeKey`（Python 为 `applicant_scope_key`）的，用 `base/tenant_permission_resource`，按上表最后一行处理，本页不展开其 Schema。
- 其余业务子资源（项目、数据集、实验等，包括第 3 节的 MLflow 项目）用 `base/permission_resource`。下面各条只适用于 `base/permission_resource`：

- Schema 为 `read = app->manage + (app->access & (reader + updater + manager))`，`update`、`manage` 同理（`spicedb/schemas/admin-manager.zed:74-85`，与运行时 `server/src/main/resources/admin-manager.zed` 相同）。
  - 应用管理员通过 `#app` 继承全部子资源。
  - 普通用户必须**同时**有 `base/app:<app>` 的 `access` 和该资源的直接关系。只批资源、不批应用 access，check 仍为 DENY。
- 资源 ID 用稳定 slug，如 `mlflow/project/<projectId>`。平台写关系前会做两步清理（`PermissionRelationshipMapper.java:130-141`）：
  - 取最后一个 `:` 之后的部分；
  - 删除 `a-zA-Z0-9/_|-=+` 以外的字符。

  因此不要用显示名、`.`、空格或 `:` 作 ID，否则写入的 ID 与业务 check 的 ID 不一致。
- 不要用自定义类型（如 `mlflow_project`）承接申请：
  - 申请映射只认 `base/*` 与少数短名，其他类型一律落成 `base/view`（`PermissionRelationshipMapper.java:104-127`）；
  - Facade 申请只收 `base/app`、`base/permission_resource`、`base/tenant_permission_resource` 三类（`InternalAuthzPermissionRequestService.java:277-285`）。

## 1. 申请侧

### 1.1 谁能提交什么

| 入口 | 调用方 | 接受的资源类型 | 审批 |
| --- | --- | --- | --- |
| `POST /v1/permissions/requests`（浏览器、宿主弹框） | 已登录用户 | 仅 `view` / `app` / `micro` / `system`，其他返回「Unsupported browser resource type」（`PermissionRequestService.java:96-97`） | 飞书审批实例，失败时回落本地（`PermissionRequestService.java:1394`） |
| `POST /internal/authz/permission-requests`（Facade，scope `authz:request`，`InternalAuthConfig.java:127`） | 应用后端，caller 的 `applications` 含该应用（`InternalAuthzPermissionRequestService.java:210-227`） | `base/app`（只能 `<app>` + `access`）、`base/permission_resource`、`base/tenant_permission_resource`；ID 必须以 `<app>/` 开头（`InternalAuthzPermissionRequestService.java:240-285`） | 平台本地审批（`LOCAL`），飞书只发通知（`InternalAuthzPermissionRequestService.java:103-106`） |

结论：

- 宿主对内嵌子应用暴露的 `props.utils.requestPermission(objectType, objectId, permission)`（`frontend/packages/main/src/micro/index.ts:372-380`）只是打开宿主申请弹框。
- 弹框把 `objectType` 去掉 `base/` 前缀后提交给浏览器入口（`frontend/packages/main/src/utils/httpInterceptor.ts:322`）。
- 因此它**不能**申请 `base/permission_resource`。业务子资源的申请必须由应用后端经 Facade 提交。

### 1.2 SDK 入口

只用目标 SHA 的 `docs/api/sdk-support-v1.json` 声明了 `requestPermission` 的组合。7ff11ae3 中所有条目都是 `candidate`。

| SDK（catalog id） | 申请能力 | 入口 |
| --- | --- | --- |
| python-core | 有 | `PermissionRequestClient(facade).submit(identity, resources, reason=, idempotency_key=, applicant_scope_key=)`（`packages/sdk/auth_python_core/a4x_auth_core/permission_request.py:64-128`）。资源类型白名单在 `:17`；`base/app` 只允许本应用 `access`（`:86-88`）；一次 1–200 项（`:94-100`）；传输结果未知时抛 `OutcomeUnknown`，不自动重试（`:111-114`） |
| node-core | 有 | `createFacadeClient(config).requestPermission(applicant, {reason, idempotencyKey, requestedResources})`（`packages/sdk/auth_node_core/index.d.ts:31-54`） |
| python / nextjs / express | catalog 声明有 | 实现分别在 `packages/sdk/auth_python`、`packages/sdk/auth_nextjs/src/facade/unified.ts`、`packages/sdk/auth_express/src/facade.ts`；**签名未在本页核对** |
| go | 有（仅 `staging` 分支 `3d41bf9a` 起，catalog `docs/api/sdk-support-v1.json:81`；entry 仍是 `candidate`，只能用于 `staging-*`） | `facade.NewClient(cfg).RequestPermission(ctx, facade.Applicant{Subject: <可信映射的 Subject>, …}, facade.PermissionApplication{Reason, IdempotencyKey, RequestedResources})`（`packages/sdk/auth_go/facade/request.go:58`）。提交 DTO 与 node-core 相同；资源只允许本应用 `base/app` + `access` 与 `base/permission_resource` 的 read/update/manage（`:126`）；一次 1–200 项（`:102`）；不重试，传输失败返回 `UNAVAILABLE`，此时结果未知；400/409 不单独区分。caller 需要 `authz:request`。SDK 不提供「本人申请列表」，caller 应设 `permission-request-list: false`。依赖方要 pin 含该提交的 `auth_go` 版本 |
| java-facade / java-boot2 / java-boot3 / mcp-node | 无 | 不得自写 HTTP 调用补位。先换支持的组合，或由 SDK 维护者补齐并更新 catalog |

申请人身份只能来自 SDK 的可信认证上下文（Python 默认 `PlatformIdentityAdapter`，`permission_request.py:57-61`），不读请求体里的 userId。

### 1.3 用户怎样申请

1. 业务后端提供「申请某资源」API，例如 `POST /projects/{id}/access-requests`，body 只含 `permission` 与 `reason`。
2. 后端按路由参数构造资源，用 SDK 提交。用户没有应用 access 时，把应用 access 一并带上：
   ```python
   requests.submit(identity, [
       {"resourceType": "base/app", "resourceId": "mlflow", "permission": "access",
        "permissionKey": "mlflow.access", "displayName": "MLflow"},
       {"resourceType": "base/permission_resource", "resourceId": f"mlflow/project/{project_id}",
        "permission": "read", "permissionKey": "mlflow.project.read", "displayName": f"项目 {project_name}"},
   ], reason=reason, idempotency_key=key)
   ```
3. 前端拒绝页和空状态页调用这个 API。拒绝页预填被拒资源；空状态页让用户选择或输入具体项目。
4. 返回 `requestId`、`status=PENDING`、`duplicate`：
   - 同一组资源已有待审批申请时，返回已有的 `requestId` 和 `duplicate=true`（`InternalAuthzPermissionRequestService.java:110-138`）；
   - 部分资源已待审批、部分是新申请时返回 409（`:139-141`、`InternalAuthzController.java:395-400`）。
5. 「我的申请」用 `GET /internal/authz/permission-requests?application=&subject=`（`InternalAuthzController.java:408-426`）。

### 1.4 审批后发生什么

1. 提交事务提交后，平台异步给该应用的审批人发飞书文本消息（`LocalPermissionRequestNotificationDispatcher.java:32-60`）：
   - 审批人是 `base/app:<app>` 有 `manage` 的人（`FeishuApprovalParticipantResolver.java:90`）；
   - 消息含平台审批页链接 `?requestId=`（`NotificationService.java:84-120`）。
   - 通知是 best effort，发送失败不影响申请。
2. 审批人可以：
   - 在平台审批页（`/system/permission-requests`，`frontend/packages/main/src/routes/index.tsx:167`）批准；
   - 或由带 `authz:approve` 的应用后端代办（`InternalAuthzController.java:439-489`）。

   操作者需有 `base/app:<app>` 的 `manage`，工厂范围申请则需该租户的 `manage`（`InternalAuthzPermissionApprovalCommandService.java:155-173`）。
3. 批准后 `PermissionGrantService.grantPermission` 在一次 SpiceDB 原子写中完成：
   - TOUCH `base/permission_resource:<id>#app@base/app:<app>`（`PermissionGrantService.java:367-388`）；
   - 写入用户关系（`:212-220`），并补齐同一申请的全部明细（`:304-350`）；
   - 写 `PERMISSION_GRANT` 审计（`:224-238`）；
   - 事务提交后发缓存失效事件（`:247-250`、`:900-919`）。
   - 写入失败时补偿删除，不留部分授权（`:254-261`、`:703-728`）。
4. 自审批：在 7ff11ae3 源码中未找到阻止申请人批准自己申请的校验（检索 applicant/approver 比较无结果）。独立审批靠流程保证，验收时必须用不同身份的审批人。

### 1.5 撤权与有效期

- **取消已批准的申请不会删除关系。** `cancelRequest` 把状态改为 CANCELLED，但 SpiceDB 删除调用仍是注释掉的 TODO（`PermissionRequestService.java:476-504`、`:590-601`）。不能把「取消申请」当撤权。
- 可执行的撤权入口：
  - Facade `direct-relationships:revoke`：scope `authz:mutate`，caller 需在 `administratorApplications` 中，操作者对 `base/app:<app>` 有 `manage`（`InternalAuthzDirectRelationshipService.java:436-458`、`:480-493`）。这只给单独准入的治理服务，普通应用不登记。
  - 平台关系管理 `DELETE /v1/spicedb/relations`（`ResourceRelationController.java:154`、`:188`）：该入口的调用方鉴权**未在本页核对**。
- 有效期：
  - 只有 `base/app#accessor` 与 `base/permission_resource#reader|updater|manager` 支持原生有效期（`PermissionGrantService.java:810-814`）。
  - 开关 `app.native-relationship-expiry.enabled` 默认 `false`（`server/src/main/resources/application.yml:164-165`）。
  - 运行时 Schema 的 `relation reader` 没有 `user with expiration`（`admin-manager.zed:77`）。
  - 默认部署下，带期限的申请在管理员批准时按永久授权，并在审批意见中注明（`PermissionRequestService.java:1456-1461`）。
  - 需要到期回收时，先读回目标环境的开关与 Schema，否则按「永久授权 + 人工撤权」设计。

## 2. 消费侧

### 2.1 单资源 check / require

- 后端在副作用前调用：Python `facade.require(subject, "base/permission_resource", "mlflow/project/<id>", "read")`（`facade_v1.py:175-177`），Node `client.require(subject, {resourceType, resourceId, permission})`（`index.d.ts:46`）。scope 为 `authz:check`。
- 资源 ID 必须等于 `<app>` 或以 `<app>/` 开头，否则 Facade 返回 403（`InternalAuthzFacadeService.java:479-502`），这属于集成错误，不是用户无权限。
- Facade 在 SpiceDB 故障时仍返回 HTTP 200，内容为 `allowed=false`、`reason=AUTHZ_UNAVAILABLE`（`InternalAuthzFacadeService.java:173-177`）。SDK 把它转为 `AuthzUnavailable`，即 503（`facade_v1.py:171-172`、`errors.py:4-5`）。业务代码不得自行把 `allowed=false` 当 DENY。
- 应用级判断用 `base/app:<app>` 的 `access`。

### 2.2 列表页（「我的项目」）

- 调用 Python `facade.lookup_page(subject, "base/permission_resource", "read", limit=100, cursor=...)`（`facade_v1.py:218-237`），Node 调用 `lookupPage`。scope 为 `authz:lookup`。
- 分页规则：
  - `limit` 为 1–200，默认 100（`InternalAuthzFacadeService.java:50-51`、`:375-383`）；
  - 平台单次最多扫描 10 页，因此**空页但有 cursor 不代表结束**，要继续翻页（`:310-316`、`:349-364`）；
  - cursor 为 null 才是枚举结束。
- 结果包含该应用全部可读的 `permission_resource`（菜单、按钮等也在内），按 `mlflow/project/` 前缀过滤后再取业务数据。
- 应用管理员的结果依赖资源已有 `#app` 关系：
  - 审批会写这条关系；
  - 新建、尚未被申请过的项目，要由应用在创建时 TOUCH `#app`，即唯一允许的 mutate 例外（见 [platform-registration.md](platform-registration.md)）。否则管理员在列表中看不到它。
- lookup 出错时会抛异常，不返回空集合（`InternalAuthzFacadeService.java:366-371`），SDK 将其映射为 503。

### 2.3 缓存与失效

- strict Facade 接入不加正向 allow 缓存。审批后用户刷新即可看到新权限。
- 业务确需缓存时：
  - 平台在授权提交后向 `app.authz-invalidation.targets.<app>` 配置的 `baseUrl` + `/internal/authz/cache-invalidations` 推送事件（`HttpAuthzInvalidationDeliveryClient.java:14`、`:30-44`），字段为 `eventId/application/subject/authzRevision/occurredAt`（`AuthzCacheInvalidationEvent.java:20-29`）。
  - 该推送总开关默认关闭（`application.yml:267-268`），目标由平台维护者登记。
  - 推送是 best effort，应用仍须短 TTL 兜底。
  - 当前撤权路径不经过审批，不能假定撤权时会收到推送。

### 2.4 状态码到界面

| 后端结果 | HTTP | 界面 |
| --- | --- | --- |
| 未登录、凭据无效 | 401 | 走登录 |
| 应用 `access` DENY | 403 | 无权限页，提供「申请应用访问」（同时申请 `base/app` access） |
| 应用 ALLOW、lookup 正常结束且无项目 | 200 | 空状态：创建入口（允许自助创建时）和「申请某个项目」入口；不显示无权限 |
| 具体项目 DENY | 403 | 无权限页，预填该项目的申请入口 |
| `AuthzUnavailable`、caller 401/403、lookup 异常 | 503 | 「暂时不可用」，不显示无权限，不让用户登出 |

## 3. 端到端示例：MLflow 项目

前置：

- caller 已按门禁登记 `authz:check`、`authz:lookup`、`authz:request`，`applications: [mlflow]`；
- ExternalSecret 已读回 Ready；
- 应用管理员 A、普通用户 U 是两个不同的人。

| 步 | 动作 | 读回证据 |
| --- | --- | --- |
| 1 | A 创建项目 `p42`，后端 TOUCH `base/permission_resource:mlflow/project/p42#app@base/app:mlflow` | 关系存在；A 的 lookup 含 `mlflow/project/p42` |
| 2 | U 打开 MLflow：应用 access 为 DENY，或为 ALLOW 但 lookup 为空 | 分别得到 403 页或空状态页，二者都带申请入口；截图 + 响应体 |
| 3 | U 打开 `p42` 链接 | `require(... "mlflow/project/p42", "read")` 返回 403，拒绝页预填 `p42` |
| 4 | U 提交申请（应用 access + `p42` read） | 响应 `requestId`、`PENDING`、`approvalChannel=LOCAL`；`GET permission-requests` 可见 |
| 5 | A 收到飞书通知，在平台审批页批准 | 申请 APPROVED；审计含 `PERMISSION_GRANT` 与 `requestId`；关系 `p42#reader@user:<U>` 存在 |
| 6 | U 刷新 | `check` 为 ALLOW；lookup 含 `p42`；页面可打开 |
| 7 | 撤权：经已准入的治理入口删除 `p42#reader@user:<U>` | 关系不存在；`check` 为 DENY；页面回到拒绝页 |
| 8 | 依赖故障演练（受控环境） | 页面显示不可用（503），不显示无权限 |

验收时分别记录申请 ID、审批人、审计行、关系读回、check/lookup 响应和部署 SHA。不能用 A 的 ALLOW 代替 U 的闭环。步骤 7 的入口没有准入时，记为「撤权未验收」，不能写成完成。
