# 三步实施手册

## 1. 声明与登记

已有应用先执行 [迁移与切换门禁](migration-cutover.md)。固定平台/业务 SHA、环境/区域/namespace、已部署 revision、完整 user-info/AuthZ URL、SDK/profile/能力和 subject scheme。无 AuthZ 的组合记录不适用理由；有敏感 API 必须建立 `动作 → API → 副作用 → 资源 → permission` 清单。

按 [平台 admission](../../micro-app/references/sdk-admission.md) 读取支持清单和只读 planner。声明只保存 purpose/bindingRef；本地输出不能代替 application/caller 绑定、资源登记或 Secret 注入。metadata/ready 用于 schema 和端点探测；具体 permission/resource ID 由权威权限清单与注册契约确认，动态归属由业务验证。不存在的能力/资源先记录缺口，不生成兼容别名或假定注册 API。

独立 Web 必须登记 exact redirect/callback；内嵌应用按目标平台真实注册契约核对 code、entry、activeRule、defaultPath 和状态。独立 Web 不强制 qiankun/MICRO 注册字段。普通 caller 的 scope 最小化；治理模块另外准入 actor 管理权限与 mutation 白名单。

内嵌静态试点可以先登记为禁用，确认实际部署入口可加载后再启用并刷新读回。仅复用宿主会话不需要新增 caller secret；这不等于独立后端 caller 已登记或凭据已注入。应用管理员、申请人和审批人分别记录，不能把维护管理员当无权限申请人或由申请人给自己审批。

### Facade caller 登记（平台维护者执行）

caller、ExternalSecret、`secretKeyRef` 与 Schema 的登记由平台维护者提 MR、独立 reviewer 审阅；应用方提交声明、权限矩阵和业务仓 SHA。合入顺序、scope 默认值、自有 Schema 例外和反例 !245 见 [平台登记与合入门禁](platform-registration.md)，本节只列评审时要核对的机制。

默认不新增 `<app>/*` 专属 SpiceDB 定义：资源用 `base/permission_resource` 并归属 `base/app:<app>`。确需应用命名空间时，先有平台 ADR 与平台 owner 书面批准，再由平台维护者在合入前受控写入 Schema 并读回，不改 `base/*`。下列机制核对自平台 `staging` 提交 `53ebead11e838609067e06c8a7852dfcaf7525db` 的 `InternalAuthConfig`、`InternalServiceJwtVerifier`、`InternalAuthzFacadeService` 与配置测试（这些类与已回退的 !245 合并提交 `e51ea8ee` 相同；!245 是反例，不是参考实现）；其他版本以固定 SHA 源码重新核对，不沿用本段结论。

- 登记证据分层：caller 块合入前先读回 Vault 写入、SecretStore 可读和 ExternalSecret Ready（新建 ExternalSecret 先单独合入）；MR 首个 pipeline 通过只说明配置测试通过。分别记录 Work Item、MR 作者与 reviewer、合并 SHA、合并后 pipeline 结果、平台部署 revision、caller ExternalSecret Ready、（经批准时）Schema 受控写入（不开 force-update），再从目标环境读回 caller、allowed-scopes 与 Schema；无权核实的项标 pending 并写明责任方。
- scope 由实际调用的端点推出：该版本 check/batch-check 需 `authz:check`，lookup-resources 需 `authz:lookup`，permission-requests 需 `authz:request`，relationships:mutate 需 `authz:mutate`；这不是全集（direct-relationships 的查询 / 撤销、审批类端点各有自己的 scope，完整端点 → scope 映射以该 SHA 的 `InternalAuthConfig` 为准）。对照代码调用点读回登记的 allowed-scopes，不照抄设计文档；列表页依赖 LookupResources 时需要 lookup。缺 scope 在运行时表现为集成 503。普通应用不登记 `authz:mutate`，例外只有资源归属 TOUCH 或经单独准入的治理服务。
- 关系写入白名单（仅适用于经批准的 mutate）约束 Schema 形态：该版本 `parseSubject` 接受 `type:id#relation` 主体集合，`matches` 要求每条 mutation 命中 caller `allowed-mutations` 的一条策略（operation、resource type/ID 前缀、relation、subject type、subject ID/前缀、subject relation 逐项匹配），拒绝 `user:id#relation`；subject-relations 为空时不限制主体关系，subject ID 与前缀都为空时不限制主体。故主体集合按（资源类型, 主体形态）单列策略并显式写 subject-relations；人员策略以 subject-id-prefixes 限定（如 `oidc_`）。普通应用不得有 `user:*` 通配、admin 或 user 关系写入策略；应用自己的角色矩阵、文件夹 ACL、按类别/渠道权限由业务数据校验，不同步成 SpiceDB 关系（第二套关系事实）。治理服务确需写这类关系时，准入记录写明允许的类型、关系、主体与对账方式，不假定平台会放开。
- `OIDCSubject(issuer, sub)` 按 issuer 与 sub 散列编码；应用配置的 issuer 必须与 IdP 声明逐字节一致（含末尾斜杠），否则同一人得到另一个 subject，已写关系不再命中。
- 密钥键名一致：平台 ExternalSecret/Vault 条目的 property 名必须与应用配置加载器读取的键名一致（平台托管 `facade-signing` 条目用 `signing_secret`；KV mount 与路径前缀由环境变量配置，应用默认值可能不同于部署值）。HS256 caller 密钥两端共用：应用与平台读不同 Vault 实例（如 Ops 与 Builder）时，由 Vault/SRE 约定同值写入与同步轮换。错配只在运行时暴露，因此加配置测试：用假值断言加载器读取的键名，以及 mount/前缀（用 `<mount>`、`<prefix>` 占位）拼出的路径与平台清单声明一致。不读取真实值，存在性由有权限的路径负责人或 ExternalSecret 状态读回。

## 2. 安装并接入 SDK

按 [SDK 规则](sdk-integration.md) 独立构造安装命令，核验实际分发包和依赖闭包。下面是业务实施检查项，不是另一套 SDK API 或支持矩阵。

### 认证与权限

- 从目标环境 OpenAPI/配置取得权威完整 user-info/AuthZ URL。SDK 若拼 base URL/context path，测试其最终 resolved URL 完全相同，不靠增删 `/api` 试错。
- 只通过 SDK 获取可信认证上下文；清除/覆盖外部伪造 header。默认保护业务，最小化匿名 health/静态/login 入口；GraphQL 不能因共用 endpoint 豁免 resolver 权限。请求结束清理 ThreadLocal/context。
- canonicalEmail 与授权 subject 分开，显式 versioned adapter 选择 identity scheme，见 [架构契约](architecture.md)。平台已有 OIDC/code bridge 显式复用，不重新造完整登录。
- 新 strict Facade 不新增正向身份/allow 缓存，不透明 retry/redirect；上层剩余 deadline 逐跳传入，不能每跳刷新完整预算。旧缓存和 transport 的保留/迁移显式记录。
- Next platform-online 除 Facade 引用外，声明独立 `next-context-signing` 并向 middleware/API-route runtime 注入同一 `AUTH_NEXTJS_CONTEXT_SECRET`；运行配置显式 `enableCache=false` 才能验收严格在线，旧 middleware 默认 300 秒缓存保持兼容。planner 通过不证明这些 runtime 条件已满足。
- 敏感 handler 在副作用之前使用该 SDK 的 require/guard；动态资源同时查应用/租户归属。batch/lookup 错误不能变为空权限或静默丢行。caller401/403 属集成503，不能使已登录用户登出。
- 业务只调用被支持的申请入口。治理独立导入和准入，不暴露底层关系写入给普通应用。OUTCOME_UNKNOWN 冻结冲突域，已知终结/fencing 后受控恢复。

### 业务子资源的申请闭环与空状态

**检查什么 = 能申请什么。** 权限矩阵里每个被 check 的资源，都要回答「无权限用户怎样拿到它」：

- 能申请的粒度必须等于检查的粒度。应用检查项目、数据集、实验等子资源时，把它登记成平台可申请、可审批、可授予的资源：优先 `<appId>/<path>` 的 `base/permission_resource`，或使用目标 SHA 平台已支持的资源类型。宿主申请弹框只能申请 app/view，业务子资源的申请由应用后端经 Facade `permission-requests`（SDK `requestPermission`）提交。读回证据：申请记录中的资源正是被拒资源，审批后写入的关系正是业务 check 读取的关系。逐步接法、SDK 入口与平台源码依据见 [权限申请与消费](permission-request-and-consumption.md)。
- 只登记 check-only caller、检查自定义 definition 却没有任何申请路径的，属于接入缺陷，不能验收。确需自定义 definition（经平台 ADR 批准，见 [平台登记与合入门禁](platform-registration.md)）时，接入前在应用权限清单（`动作 → API → 副作用 → 资源 → permission` 矩阵）中写明每个 relation 由谁写入（平台审批写入、单独准入的治理服务，或业务创建时自动写入创建者）、走哪条审批、撤权路径和对账方式。没有写入方与审批路径的 relation 不进入 Schema。
- 子资源的创建权也要写清：普通用户能否自助创建（创建者自动获得 writer 等关系），还是只能由管理员创建；只能由管理员创建时，空状态页给出向谁申请的入口。

**空状态 ≠ 无权限。** 区分三种结果，分别处理：

| 情况 | 判定依据 | 页面 |
| --- | --- | --- |
| 无应用访问权 | 应用级 check 为 DENY | 无权限页，带应用申请入口 |
| 有应用访问权，可访问子资源为空 | 应用级 ALLOW，lookup 成功且结果为空（含尚无任何子资源） | 空状态，给出创建入口（允许自助创建时）和「申请某个具体资源」入口；不显示「无权限」 |
| 访问某个具体子资源被拒 | 该资源 check 为 DENY | 无权限页，带该资源的申请入口（预填资源 ID） |

lookup 或 check 依赖故障仍按 503/不可用处理，不能显示为空状态或无权限。

**反例：MLflow（prod-cn，[WEB/micro_app_platform#51](https://gitlab.addx.ai/WEB/micro_app_platform/-/issues/51)）。** MLflow 打开时检查项目级 `mlflow_project#read`（CN Schema `spicedb/schemas/mlflow-prod-cn.zed` 中为 `app->manage + reader + writer`），而平台审批只能授予 `mlflow` 的应用/视图权限。结果：

- 用户按提示申请并获批 `mlflow` 应用权限后仍打不开，因为项目级 reader/writer 没有任何申请路径（违反「检查什么 = 能申请什么」）；
- 该用户还没有任何项目，页面却显示「You have no accessible MLflow projects. Request project access…」，把空状态报成无权限（违反「空状态 ≠ 无权限」）；
- 只能私下请 MLflow 管理员建项目并授权，绕过了审批留痕。

正确做法：项目登记为可申请资源（如 `mlflow/<project>` 的 `base/permission_resource`，或平台支持的资源类型），MLflow 后端用 SDK 按具体项目提交申请（同时带上应用 access），由平台审批；批准后写入的关系就是 MLflow 检查的关系。无项目时显示空状态和创建/申请入口。完整步骤见 [权限申请与消费](permission-request-and-consumption.md) 第 3 节。

### 独立可信 Web

使用已部署且 profile 支持的流程：BFF 建 state → 平台 exact redirect → 短时单次 code → 服务端凭据交换 → HttpOnly/Secure/合适 SameSite 会话。具体路由/DTO、code 原子消费、在线复验与登出按固定实现核验。浏览器不持 client secret 或飞书 access/refresh token；会话/context、OIDC、Web bridge、caller signing 和失效回调凭据各自隔离。

Go Web bridge 使用已登记 ClientID 及其 ClientSecret 的 `web-bridge-client` 引用，不把业务 session key 或 caller signing key 当 client 凭据；业务 session key 由消费方自管并另行隔离。

### 内嵌微前端


### 定义能力接口

让子应用依赖稳定能力，而不是主应用内部实现：

```ts
export interface PlatformCapabilities {
  api: {
    get<T>(path: string, config?: unknown): Promise<T>;
    post<T>(path: string, body?: unknown, config?: unknown): Promise<T>;
    put<T>(path: string, body?: unknown, config?: unknown): Promise<T>;
    delete<T>(path: string, config?: unknown): Promise<T>;
  };
  getUserInfo?(): { id: string; email?: string; name?: string } | null;
  navigate(path: string): void;
  openPermissionRequest?(input: { permissionKey: string; reason?: string }): void;
}
```

这是子应用内部的归一化接口，不是对当前主应用 props 的断言。先对运行时 props 做版本探测并建立 adapter，可将已核验的 `navigateToMain` 映射为 `navigate`。优先通过 `utils.api` 访问目标环境已确认的完整 user-info URL；先核对 Axios 等返回 envelope 与相对路径拼接规则，不能把示例路径直接接在子应用 entry 后。仅消费通过会话状态校验的最小字段，不记录或渲染原始 profile、响应或错误。

`getUserInfo` 是可选能力，调用前审查目标实现。已核验平台提交 `0b36aebed4689f6791c836e634f1a02f8b48edde` 的 `frontend/packages/main/src/micro/index.ts` 会在该函数中输出原始用户；该实现不得作为接入默认路径，改用宿主 API。此项是固定版本事实，不代表未来版本均存在该行为。只有目标环境确实暴露申请能力，或已核验可通过平台 API/路由进入申请页时，才实现 `openPermissionRequest`；否则显式返回“能力不可用”，不得静默 mock。

不要把 `getAuthToken` 作为默认能力。若旧主应用只能提供 raw token，把它封装在 adapter 内，禁止子应用持久化、打印或向未登记 origin 转发。

### 实现生命周期

```ts
let root: Root | null = null;
let dispose: (() => void) | null = null;

export async function bootstrap() {}

export async function mount(props: {
  container?: Element;
  data?: { routerBase?: string };
  utils: PlatformCapabilities;
}) {
  const node = props.container?.querySelector('#root');
  if (!node) throw new Error('micro-app root container not found');
  root = createRoot(node);
  root.render(<App platform={props.utils} routerBase={props.data?.routerBase} />);
  dispose = subscribeToRequiredSharedState(props);
}

export async function unmount() {
  dispose?.();
  dispose = null;
  root?.unmount();
  root = null;
}
```

同时处理：

- router basename 与 `activeRule` 一致；
- dynamic/public path 从 qiankun 注入值计算；
- 容器内查找 DOM，禁止操作主应用全局 root；
- 清理 window 监听、定时器、WebSocket 和订阅；
- 独立开发模式使用显式 mock/本地 adapter，生产构建禁止 mock 身份；
- entry 服务允许主应用 origin 拉取 HTML/JS/CSS，但不要对凭证接口开放 `*` CORS。

### 分开验证宿主路由与应用访问

按目标部署 Schema 和路由解析器确定视图 ID 与关联方向，不自行转换分隔符。上述已核验版本的根路由 `/code` 检查 `base/view:code` 的 `read`，关联为 `base/view:code#app@base/app:code`；`view.read` 继承 `app.read`，而 `app.access` 还可由 accessor 获得，两者不能互证。该版本遇到视图拒绝会尝试确认或建立 view→app 关联并复查；不得另授个人 view.read 或修改守卫来掩盖登记问题。

宿主的 Re-check Permission 清除前端权限缓存并重新检查，不是权限申请或审批。首次拒绝后复检恢复，只能记录观察到的先后结果；没有请求时序或关系读回，不断言唯一原因是缺关联、缓存或一致性延迟。没有实际支持的关系登记入口时记录缺口，不从下拉框缺选项推导可手工调用任意写接口。

历史网页 `check-permission` 可能在依赖异常时返回 HTTP200/false，故 false 显示为 NOT_ALLOWED_OR_UNAVAILABLE；异常、超时或畸形响应保持未验证，不能把它当可信 DENY/503 证据。应用和宿主均可见、刷新、离开后卸载、重入及深链整页刷新分别验证；隐藏容器中的 ALLOW 不算用户可用。


## 3. 部署并验收

按业务仓既有 CI/GitOps 路径部署，核对主应用、子应用、后端、平台及配置的 exact SHA/digest。Secret 仅核对受控引用与注入状态，不读取值。每 SDK/profile 分别保留 fixture/真实 HTTP、旧 API、包构建、干净安装和运行测试证据。

获授权测试身份与 caller 在目标部署真实执行 allow/deny/503，按需要覆盖申请、关系写入、审计、撤权和跨应用/租户拒绝。先固定旧缓存清单和可测撤权时限；best effort 失效通知失败由现有短 TTL 兜底，不假称可靠投递或延长 allow。最终回执使用 [验证清单](validation-checklist.md)，没有真实入口或权限就保留具体阻塞，不将本地通过写成 staging 已验收。

浏览器桥接夹具的管理员 ALLOW 不覆盖非管理员 DENY→申请→独立审批→ALLOW→撤权→DENY，也不证明实际 SDK 包可安装或已被业务使用。按身份、部署版本、包 digest 和实际副作用计数留证，缺少测试申请人、专用 caller/SecretRef 或执行器时分别列为未验收；不据此修改 catalog 的 candidate 状态。
