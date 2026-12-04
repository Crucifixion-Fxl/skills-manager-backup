---
name: argocd
description: 查 Argo CD 应用的同步/健康状态、资源树和 Hook 是否真的执行；按已批准的交接执行 sync、回滚等线上操作。开发用 SSO 只读查看；sync / rollback 只由运维按批准执行。上新应用、准备回滚或 pin 的 Git MR 用 cicd-developer。
---

# argocd

Argo CD GitOps 持续部署平台，管理 Kubernetes 应用的声明式部署。

**面向谁**：开发和运维都用。开发用飞书 SSO 只读查看应用、资源树、日志、history 和 diff；sync、rollback 等写操作只由运维按已批准的交接执行。上新应用、准备回滚或镜像 pin 的 Git MR、具体症状的排障 playbook 都在 [cicd-developer](../cicd-developer/SKILL.md)，本 skill 只负责查看、取证和执行。

> API 用法可查阅 Swagger (`https://argocd-us-tech-service.addx.live/swagger/index.html`) 或 [官方文档](https://argo-cd.readthedocs.io/en/stable/developer-guide/api-docs/)，此处只记录公司特有的规则。

## 统一 CLI 原凭据入口

需要复用本人/Agent公司 CLI 访问本产品时，先读 [CLI 原登录及凭据合同](references/cli-sso.md)。AI 处理目录选择、原 Cookie/JWT 获取、本人和资源核验；保留原认证、命令和业务门禁。适用实例及不支持的认证方式见该引用，失败不换身份绕过。

## Description

首次接入/变更扫描与日常认证入口见 [SaaS 接入](references/saas-access.md)；已有平台业务契约与授权门禁仍在本 Skill 维护。

适用场景：查看应用部署状态与资源树、取证排查部署问题、按批准的交接执行 sync / 回滚。

## Rules

### 多集群连接信息

每个受管集群都有独立 ArgoCD 实例，namespace 统一为 `argo-cd`。集群清单、ArgoCD 地址（`argocd_url`）和 argocd-apps 目录（`argocd_apps_dir`）只以 [clusters.yaml](../cicd-developer/references/data/clusters.yaml) 中 `deployment_status: allowed` 的条目为准，本 skill 不另外维护集群表；执行前再交叉核对 `argocd-apps` 当前目录、`k8s/clusters/` 配置和 live root Application，目录残留不代表仍在运行。

几个容易搞错的地方：

- **CN**：已迁至腾讯云。prod 有两个集群——老账号 `100014919455` 的 cn-main（`argocd-cn-k8s.addx.live`）和新账号 `100052802231` 的 cn-prod（`cls-302bzai9`，`argocd-cn-prod-tke.addx.live`）；staging / tech-service 在 `100052802231`。clusters.yaml 里新 cn-prod 的条目名是 `cn-tke-prod`，名为 `cn-prod` 的条目是已退役的 AWS 集群，不要按名字取错。核验入口见 [CN 腾讯云环境事实与核验入口](../../infrastructure/k8s-ops/references/cn-tencent-inventory.md)。
- **Linode**：argocd-apps 有 `linode-us-staging`、`linode-jijia-tech-service-us-prod`、`linode-jijia-tech-service-eu-prod` 三个目录，clusters.yaml 目前只登记了 `linode-us-staging`；另外两个的入口未核实，不要猜地址。
- **kubectl context（仅运维）**：是各人本机的别名，不写死在 skill 里。CN 用环境变量传入，设置前先核验账号、集群 ID 和 API server：`CN_PROD_CONTEXT`（cn-main）、`CN_PROD_2231_CONTEXT`（新 cn-prod）、`CN_STAGING_CONTEXT`、`CN_TECH_CONTEXT`。

CN tech-service 有两个域名 `argocd-cn-tech-service-tke.addx.live` 和 `argocd-cn-tech-service.addx.live`，用户于 2026-10-19 确认二者指向同一个 ArgoCD，均属于
`cn-tke-tech-service`（`100052802231 / ap-beijing / cls-o0gwzdpz`）；旧
`cn-eks-tech-service` 已下线。域名是否带 `-tke` 不区分新旧集群，不代表仍有两个实例或待切换。
当前配置的 primary URL 为带 `-tke` 域名，无 `-tke` 域名为 additionalUrls；这是同一实例的
入口配置差异。实际 Casdoor issuer 为 `https://casdoor-cn-tech-service.addx.live`，不能按
ArgoCD 域名后缀推算。执行前按 [已核验入口与边界](../../infrastructure/k8s-ops/references/cn-tencent-inventory.md#cn-tech-service-入口已核验2026-10-19)
核对 live 集群身份、入口和 OIDC 配置；Casdoor issuer 不替代 Vault 的 Kubernetes JWT issuer。

CN 的 context 名称是本地别名；核验账号、集群 ID 和 API server 后使用。不得把旧 `cn-eks-*`、AWS ARN 或同名旧 context 作为回退。

**认证方式（按受众）：**
- 开发者 / 非 SRE：Web UI 按实例实际 issuer 使用 Casdoor、Authentik 等原 SSO（员工仍按原公司身份认证）；不能把所有实例都当 Casdoor。原生 CLI 用
  `argocd login <host> --sso --grpc-web`（回调本机 `localhost:8085`，需要本机浏览器；无浏览器的远端主机未实测）。
  入口限办公网 / VPN。各集群 `argocd-rbac-cm` 的 `policy.default` 为 `role:readonly`（2026-11-07 线上核实）：
  可查看应用、资源树（含 Logs / Events）、history 和 diff，不能 sync / rollback / delete；需要写操作时经
  [Ops escalation](../cicd-developer/references/ops-escalation.md) 交给运维。
- `ARGOCD_AUTH_TOKEN`（API `Authorization: Bearer $ARGOCD_AUTH_TOKEN`，自签证书加 `-k`）**仅服务账号**：
  Git values 中只有 `admin`、`fleet-scanner` 本地账号带 apiKey，开发者无法签发 token。不要向开发者索要 token。
- 凭据来源：使用本机已有的 `argocd` CLI 登录态、上文公司CLI支持实例的原Cookie，或经批准机制注入的服务账号环境变量；不请求用户在聊天中粘贴
  token。Codex 不读取 `~/.claude/password`。需要本地持久化时使用 Codex 专用 `~/.codex/password` 或用户指定的凭据文件。

### App of Apps 模式

所有集群均启用了 App of Apps 模式，通过 Root Application 自动管理子应用。

**核心架构：**
- 每个集群有一个 `root-apps` Application，监听 `DEV/argocd-apps` 仓库的对应目录
- 仓库地址：`https://gitlab.addx.ai/DEV/argocd-apps.git`（main 分支）
- Git 凭据：Deploy Token `Argocd-deploy`（Reporter，只读），通过 ExternalSecret 从 Vault 同步

**目录映射（argocd-apps 仓库 → 集群）：** 使用 clusters.yaml `argocd_apps_dir` 给出的 `{cloud}-{accountId}-{cluster}/` 目录。`argocd-apps` 根目录中可能残留历史目录，变更前以 `k8s/clusters/` 和当前 root Application 为准，不要按旧短目录名创建新应用。

**Application / Project 划分：** 一个业务仓库可有多个独立渲染的 Application，每个
Application（含全部 sources）只绑定一个 AppProject。按权限职责划分 runtime/infra，
批准的平台 claim 可留 runtime；不能在同一 Application 内按 kind 自动分流。
每个资源只有一个 Application 管理，父 overlay 不得重复渲染已交给 infra 的对象。
存量拆分须独立评审 prune/finalizer、tracking 与反向交接；只改 Project 不完成资源拆分。
runtime 使用共享 `app-runtime`，获批 raw RDS/ElastiCache/S3 等使用共享 `app-data-plane`；
不按业务 owner 新建 Project，也不把混合 Application 整体迁入数据面。平台 IAM/ProviderConfig
边界和审批保持不变。完整规则见
[部署权限事实表](../cicd-developer/references/data/permission-boundaries.yaml)。

**应用上线**：新应用通过往 `argocd-apps` 对应集群目录提 MR 添加 Application，合并后由 Root Application 自动创建，无需手动 `kubectl apply`。具体步骤（AppProject 选择、boundary lint、密钥、云资源）只在 cicd-developer 的 `workflows/new-service.md` 维护，按它做，不在这里另写一份。

**基础设施 YAML 位置（k8s 仓库）：**
- 集群级 CICD 配置：`clusters/<cluster-dir>/cicd/`
- ArgoCD values：以对应 `argocd-apps/<cluster-dir>/argocd.yaml` 的 `valueFiles` 为准；新 CN staging / tech-service 使用 `values-self-managed.yaml`，不要固定假定 `values-override.yaml`
- Self-manage Applications：`clusters/<cluster-dir>/cicd/self-manage/`
- Git 凭据 / ESO / Kyverno 等：先查同集群 `cicd/` 下现有文件，不要使用旧 `eks/` 或 `tke/` 路径
- Vault KV 路径：从本集群 Git 凭据 ExternalSecret 的 `remoteRef` 和 SecretStore 查证；不要假定所有 Vault 实例拥有相同路径

### 状态矩阵

| Sync Status | Health Status | 含义 | 处理方式 |
|-------------|---------------|------|---------|
| `Synced` | `Healthy` | 正常 | 无需操作 |
| `OutOfSync` | `Healthy` | 有未部署变更 | 安全，可同步 |
| `Synced` | `Degraded` | 已部署但运行异常 | 资源树 → Pod → **Logs** / **Events**（SSO 只读可用） |
| `OutOfSync` | `Degraded` | 未部署且运行异常 | 先修 Degraded 再同步 |
| `Synced` | `Progressing` | 正在部署中 | 等待完成 |

### Argo CD 3.x 逐资源健康证据

Argo CD 3.x 默认 `controller.resource.health.persist=false`，逐资源 health 存在
appTree 外部缓存，不写入 `Application.status.resources[].health`，所以 `status.resources[].health`
为空是正常行为，不能据此断言 custom health 未生效。先通过已认证的 Argo UI（资源树）/ CLI / API
查询 resource tree，开发者用本人 SSO 会话即可：

```bash
argocd app resources "$APP" --argocd-context "$ARGOCD_CONTEXT" \
  --app-namespace argo-cd --output tree=detailed
```

这里使用 `app resources` 查询 controller 缓存的资源树。`app get --output tree=detailed`
在部分 3.x CLI 中仍从 Application 状态绘制资源表，Health 可能为空，不能把它当作
appTree 证据。本次在 CLI `v3.5.1+109ca7c.dirty` 验证：前者返回子资源的 Health/Reason，
后者逐资源 Health 为空。

API 等价入口是
`GET /api/v1/applications/{app}/resource-tree?appNamespace=argo-cd`。

以下 kubectl / core 模式需要 `argo-cd` namespace 读取权限，**仅运维**；开发者 Argo 会话不可用时报告证据缺口，
或经 [Ops escalation](../cicd-developer/references/ops-escalation.md) 请运维取证。确认 health 来源：

```bash
kubectl --context "$KUBE_CONTEXT" -n argo-cd get application "$APP" \
  -o jsonpath='{.status.resourceHealthSource}{"\n"}'
```

结果为 `appTree` 即上述外部缓存模式。已授权且具备目标集群 Kubernetes/Argo 读取权限时，可用 core
模式读取同一资源树；显式选择目标上下文，不切换全局 context：

```bash
argocd app resources "$APP" --core --kube-context "$KUBE_CONTEXT" \
  --app-namespace argo-cd --output tree=detailed
```

同一工作环境的 core 调用按顺序执行，避免本地临时服务端口冲突。core 的权限或缓存
读取失败时仍报告证据缺口，不能用 Lua 本地计算冒充 controller 的已缓存结果。

认证不可用时必须
报告缺少 appTree 证据，不得把 Application CR 的空 health 当作失败或成功。对于
custom health，可用 live resource 与 live `argocd-cm` 执行
`argocd admin settings resource-overrides health`，它能证明 Lua 对当前对象的计算
结果，但不能单独证明 controller 已把结果写入 appTree。

不要为了方便 `kubectl` 查询而开启
`controller.resource.health.persist=true`；官方说明该设置会增加 Application CR
更新频率和 application-controller/Kubernetes API 负载。整体 Application health
仍是直接子资源 health 的聚合值，排障时还要核对目标资源自身的 conditions/events。

参考：[argocd app resources 命令](https://argo-cd.readthedocs.io/en/stable/user-guide/commands/argocd_app_resources/)、
[Argo CD 3.0 health 存储变更](https://argo-cd.readthedocs.io/en/release-3.3/operator-manual/upgrading/2.14-3.0/#health-status-in-the-application-cr)、
[Argo CD 3.3 参数说明](https://argo-cd.readthedocs.io/en/release-3.3/operator-manual/argocd-cmd-params-cm-yaml/)。

### 操作红线

- 任何具体部署、sync、rollback 或生产状态修复必须先按 [`gitlab-issue-sop` 生命周期契约](../../collaboration/gitlab-issue-sop/references/lifecycle-binding.md) 验证 Root Issue 与环境级 Deployment Task；纯只读查询可先返回事实，但不得给出可用于关闭 Issue 的完成结论。
- **按变更类型选择回滚**：业务纯镜像回退复用已验证的旧制品，走下方精确 pin 与执行交接，不以 revert 后重新构建作为必经步骤；配置变更通过源仓库 revert / fix MR 收敛，数据与不可逆副作用另行评估。
- **生产执行必须有具体授权**：先展示目标集群、Application、镜像与 digest、操作范围和影响。已有用户明确审阅并批准的精确方案仍匹配当前证据时，直接按该授权执行，不重复确认；授权不覆盖的目标、动作或后续 release 不得顺带执行。
- Application 原生 `rollback` 要求 auto-sync 已关闭；App of Apps 的 root 可能恢复 child 的自动同步配置，必须核对实际管理关系。直接 Rollout `undo` 修改期望模板，可能被 Argo CD selfHeal 覆盖；`abort` 仅适用于尚未完成且有可用 stable 版本的发布，不能当作已完成发布的历史回退。
- 回滚候选以实际保留的 Application history、Rollout/ReplicaSet 历史与 Harbor 制品证据为准。Application 默认历史上限为 10，可由 `revisionHistoryLimit` 调整；这不是统一回滚授权范围，也不保证有 10 个可用旧版本。历史缺失不得伪造，上一条部署记录不等于最后健康版本。
- **禁止通过 API 删除生产环境应用**
- **禁止直接修改 argocd-apps 仓库 main 分支**，必须通过 MR
- 父 Application 管理 child Application CR 时，先读取 child 的 live
  `argocd.argoproj.io/sync-options`：desired 删除 `Replace=true` 的同一次 sync 仍可能
  执行 replace。必须从 root `status.operationState.syncResult.resources[].message` 验证实际
  verb；root `Succeeded` 不能证明 child status/history 被保留
- 任何 Application history/status live 修复都必须先确认 CRD 是否暴露 status
  subresource。若只能 patch 主资源，会增加 generation 并触发 reconcile；未经用户对
  最终对象清单和 patch 方案的明确批准不得执行，且不得恢复旧 `operationState`

### 常见工作流

**部署健康巡检：** 列出所有应用 → 筛选非 Synced/Healthy → 查看 resource-tree 定位异常资源 → 检查日志

**业务纯镜像快速回滚执行交接：** 分工和每一步都以 [business-image-rollback 合同](../cicd-developer/references/business-image-rollback.md) 为准（查候选版本与历史见 [playbook](../cicd-developer/troubleshooting/business-image-rollback-history.md)）：cicd-developer 查证据、准备 pin MR；本 skill 只接收其明确的执行交接，按合同「Pin and execution handoff」第 2–5 步执行。合同或兄弟 skill 不可用时，停在只读证据与方案，不猜测写入步骤。执行时额外记住：

- 具体授权必须先覆盖 pin MR 合并/生效、必要的 live override 及验收，不能先合并再申请；pin 生效本身可能触发自动回退。
- 改 live image override 前重新取证（目标 UID、source SHA、当前镜像、pin、operation 状态），保留完整 alias 集合和无关字段；任一不符即停，不改走 Rollout `undo` 或其他写路径。
- `Synced/Healthy` 或 API 成功不足以宣称回滚完成；以本次 operation/history、Pod 实际镜像 digest 和业务观察窗口闭环，保留 pin，解除 pin 另走 release 交接。

### Hook-only 变更的同步判定

只修改 `PreSync`、`Sync` 或 `PostSync` Hook template 的 commit 可能被 Argo CD
compare 到最新 revision，但不一定创建新的 sync operation。禁止仅凭
`status.sync.revision` 已更新就断言 Hook 已执行。

执行或验证 Hook-only 变更时：

1. 合并前记录 `status.operationState.startedAt`、
   `status.operationState.syncResult.revision` 和最新 `status.history` ID/revision。
2. 合并后先观察 automated sync。只有出现新的 operation/history，且 operation
   revision 对应目标 commit，才能把本次执行归因给该 commit。
3. 同时捕获 Hook Job/Pod 的 UID、selector、实际节点、退出码和日志。带
   `HookSucceeded` 删除策略的对象可能很快被清理，不能等到事后只看 Application
   状态。
4. 若 compare revision 已更新但 operation/history 没变化，结论必须是“已比较，
   未证明执行”。需要手工 sync 时，生产环境仍必须说明影响和回滚并等待明确确认。
5. Image Updater 或其他参数更新可能随后触发真正的 automated sync。通过
   operation 时间、revision 和参数差异区分触发源，不要把后续 sync 错算成最初的
   Hook-only commit。

CLI/API 返回成功也不是最终证据；必须以 Application operation state、history 和
Hook runtime 证据闭环。如果认证失败或 token 过期，应明确报告没有发生 operation，
不得静默改用另一条生产写路径。

具体执行完成后，把 exact revision/image digest、environment、approval、operation/history、
workload runtime、业务探针、观察窗口与未验证边界幂等写回 Deployment Task 并回读。
部署回执只推进生命周期；除非 final closure contract 的全部条件满足，不关闭 Root Issue。

## Examples

### Bad

```
把 Rollout undo 当成不会被覆盖的一键回滚，或 pin 未生效就修改 live image override
→ desired state / Image Updater 仍可能将坏版本推回；必须遵守具体授权与 pin 执行交接
```

```
直接在 argocd-apps main 分支 push Application YAML
→ 违反红线：必须通过 MR 流程
```

### Good

```
业务纯镜像回退：
1. 查询 prod-payment 的部署历史、ReplicaSet 与 Harbor，核实候选旧镜像和业务健康证据
2. cicd-developer 准备精确 pin MR 与 live 计划；用户审阅并授权合并、生效、必要切换与验收
3. 本 skill 按合同执行：新取证一致后合并并确认 pin 生效；已自动切回则直接验收，否则按合同修改 image override
4. 以本次 operation/history、Pod digest 和业务观察窗口证明恢复；保持 pin，修复版本就绪后另走 release
```

```
验证 Hook-only 变更：
1. 记录当前 operation startedAt、syncResult revision 和 history ID
2. 合并后发现 sync revision 已更新，但 operation/history 不变
3. 报告“已比较，未证明 Hook 执行”，不宣称部署完成
4. 获得生产手工 sync 批准后触发同步
5. 以新 history、Hook Pod UID、exit 0、日志和实际节点完成验证
```

### SSO 会话的原生只读验收

已有官方 CLI 登录优先；CLI 或已注入凭据缺失时，沿用实际目标平台的正常 SSO。可以从本次登录回调的 Response Set-Cookie 私下接收平台签发的会话，在进程内通过加密通道交给两端原生 API 消费；不读取旧浏览器缓存，不创建本地账号 API Key 来代替 SSO。先读取 `/api/v1/session/userinfo`，以目标平台返回的 username、issuer 和 loggedIn 核验身份；用户名可能是完整邮箱，不能直接把个人短别名当作平台 subject。

应用读取用明确的 `fields` 限制响应，不取完整 spec、Secret 或资源清单。字段过滤以当前实例实际响应为准；缺失的 health 字段不能解释为 Healthy，也不能只凭请求 200 宣称与网页一致。分别对照两端应用数、同步状态、健康状态及正常化结果。纯只读验收不调用 refresh、sync、部署或资源修改。验收后按平台正常登出并关闭本任务标签；关闭标签不等于服务端撤销会话。

## 平台服务协作

- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
