---
name: k8s-ops
description: Manage A4x Kubernetes resources via kubectl. SRE/ops may view, troubleshoot, configure kubeconfig/context access, or carefully modify workloads across the managed AWS/GCP/Tencent fleet, including GitOps-managed live-change safety checks. Developers may only use staging via addx-cluster-login; prod kubectl is not supported for developers and is routed to argocd, cmdb, prometheus/Grafana or troubleshooting.
---

# k8s-ops

通过 `kubectl` 协助 SRE 查看、排障和谨慎变更 A4x Kubernetes 集群资源；开发者只能用 staging 接入（`get/list/watch` 加合同允许的 debug 动作，见下表）。

## 角色分流（先判断）

| 角色 | 范围 | 路径 |
|------|------|------|
| SRE / 运维 | 全量集群 | 本文全部流程，含 prod kubectl、云账号 kubeconfig 和变更 |
| 开发者 | 仅 staging | 只用 `addx-cluster-login`（见 Step 1）。限 `staging-*` namespace：业务资源 `get/list/watch` 只读，另可按 [staging kubectl 接入合同](../../delivery/cicd-developer/references/cluster-access/staging-kubectl.md) 用 `logs` / `exec` / `attach` / `port-forward` 调试。debug 不是只读：`exec` 会改变运行状态，每条命令须先说明目标并取得本次任务授权，不能借此修改部署或提取 Secret；不读 Secret，不进 `argo-cd` 等平台 namespace，不用 `-A`，不访问 `nodes` 等 cluster-scoped 资源 |
| 开发者 | prod | **明确不支持 kubectl**。不要索要 prod kubeconfig，也不要引导配置云账号。按下表路由 |

开发者确认 prod 部署和排障的路径，按顺序走：

| 想知道什么 | 走哪里 |
|------|------|
| 部署了吗、Sync / Health、发布历史 | [argocd](../../delivery/argocd/SKILL.md)（SSO 只读） |
| 运行中的镜像、资源归属 | [cmdb](../cmdb/SKILL.md)（`raw /k8s/images`，数据最多落后约 4.5 小时） |
| 指标 | [prometheus](../../observability/prometheus/SKILL.md) / Grafana |
| 日志、故障定位 | [troubleshooting](../../observability/troubleshooting/SKILL.md) |
| 构建和发布流水线 | GitLab pipeline |
| 确实需要运维介入 | [ops-escalation](../../delivery/cicd-developer/references/ops-escalation.md)（Ops Todo + 轮转名单） |

下文标注“仅 SRE”的命令和步骤，不要给开发者。

**适用场景：**

- 查看 Pod / Deployment / Service / Ingress / Node / Event 状态
- 获取日志、describe、rollout status、资源占用等排障信息
- 执行明确授权的变更，如 scale、rollout restart、apply、delete 单个资源
- 临时端口转发、exec 进入容器等交互式排障

**不适用场景：**

- 新增或长期修改 GitOps 管理资源：优先改应用仓、`k8s`、`argocd-apps`、`crossplane-infra` 并走 MR
- 新增公共 DNS、公开 Ingress、放开安全组、修改数据存储公网访问
- 直接跳过 ArgoCD / Crossplane / External Secrets 的持久化来源做长期 live patch

## 集群信息

当前受管 fleet 以 `argocd-apps` 当前引用、`k8s/clusters/`、live root Application 和已核验的 scanner inventory 交叉确认。旧目录、旧 kubeconfig 和旧 scanner 配置都可能残留，不能只按目录数量推断活跃集群。584 账号（`584949097249`）的 EKS 集群已于 2026-11-26 删除（DEV/k8s#460），旧 kubeconfig 里的 `us-tech-legacy-584` 已失效；US Tech Service 现行目标是 `002497567426`。集群事实以 [clusters.yaml](../../delivery/cicd-developer/references/data/clusters.yaml) 为唯一来源，本节表格只做 context 速查。

开发者自助接 staging kubectl 的 kubeconfig 渲染以 `DEV/addx-cluster-login` 的 `clusters/*.yaml` 为准；本 skill 只记录稳定入口和操作契约。

使用 context 时优先选择本表的 **首选 Context**。如果本机没有首选 context，但有同一行的别名或 ARN context，可以使用别名；不要执行 `kubectl config use-context` 修改用户全局默认 context。

### SG 区域

| Fleet 名称 | 平台 / 账号 / Region | 首选 Context | k8s 仓库目录 | ArgoCD |
|------|------|------|------|------|
| SG DevOps | AWS `125710977284` / `ap-southeast-1` | `sg-devops` | `clusters/aws-125710977284-sg-devops/` | `argocd-sg-devops.addx.live` |

常见别名：

- SG DevOps: `sg-eks-audit`（审计/只读语义时优先考虑）

### CN 区域

AWS CN 集群已弃用；当前 CN 全部使用腾讯云 TKE。CN prod 有两个集群：老账号的 cn-main 和新账号的 cn-prod，不能互相代替。账号分工和证据见 [CN 腾讯云环境事实与核验入口](references/cn-tencent-inventory.md)。

| Fleet 名称 | 平台 / 账号 / Region | Context 选择 | k8s 仓库目录 | ArgoCD |
|------|------|------|------|------|
| CN Prod / cn-main | Tencent `100014919455` / `ap-beijing` | `tke-cn-k8s`（仍需核验实际集群） | `clusters/tencent-100014919455-cn-main/` | `argocd-cn-k8s.addx.live` |
| CN Prod / cn-prod | Tencent `100052802231` / `ap-beijing` / `cls-302bzai9` | 本机核验后设 `CN_PROD_2231_CONTEXT` | `clusters/tencent-100052802231-cn-prod/` | `argocd-cn-prod-tke.addx.live` |
| CN Staging | Tencent `100052802231` / `ap-beijing` | 本机核验后设 `CN_STAGING_CONTEXT` | `clusters/tencent-100052802231-cn-staging/` | `argocd-cn-staging.addx.live` |
| CN Tech Service | Tencent `100052802231` / `ap-beijing` | 本机核验后设 `CN_TECH_CONTEXT` | `clusters/tencent-100052802231-cn-tech-service/` | `argocd-cn-tech-service-tke.addx.live`（2026-10-19 已核验入口） |

CN tech-service 已于 2026-10-19 核验平台入口、实例 Runner 和 ResourceSpace AppProject，
context `cn-tencent-tech-service` 对应 `100052802231 / ap-beijing / cls-o0gwzdpz`。
按 [入口与验收边界](references/cn-tencent-inventory.md#cn-tech-service-入口已核验2026-10-19)
核对实际服务和逐应用权限；目录准入不代表全部能力、指定镜像或应用上线验收通过。
`argocd-cn-tech-service-tke.addx.live` 与 `argocd-cn-tech-service.addx.live` 是该 TKE
集群同一 ArgoCD 实例的两个入口；旧 `cn-eks-tech-service` 已下线，不能按 `-tke` 后缀
将两个域名解释为新旧集群或两个实例。

不再默认连接 `cn-eks-*` / `arn:aws-cn:eks:*`，也不把旧 CN Dev 视作仍在使用的集群。新 TKE 的本机别名须由 `kubectl config get-contexts` 和云端身份/集群信息核验，不凭目录名生成。遗留应用的实际归属按 Application 的当前 source/destination 查证，不能仅按 overlay 后缀迁移。

### EU 区域

| Fleet 名称 | 平台 / 账号 / Region | 首选 Context | k8s 仓库目录 | ArgoCD |
|------|------|------|------|------|
| EU Tech Service | AWS `010840394398` / `eu-central-1` | `eu-eks-tech-010-admin` | `clusters/aws-010840394398-eu-tech-service/` | `argocd-eu-tech-service.addx.live` |
| EU Prod | AWS `740315635167` / `eu-central-1` | `eu-eks-prod-admin` | `clusters/aws-740315635167-eu-prod/` | `argocd-eu.addx.live` |
| EU Staging | AWS `390709477306` / `eu-central-1` | `eu-eks-staging` | `clusters/aws-390709477306-eu-staging/` | `argocd-eu-staging.addx.live` |

常见别名：

- EU Tech Service: `eu-eks-tech-service`, `arn:aws:eks:eu-central-1:010840394398:cluster/eu-eks-tech-service`
- EU Prod: `arn:aws:eks:eu-central-1:740315635167:cluster/eu-eks`
- EU Staging: `eu-eks-staging-admin`, `eu-eks-staging-audit`

### US 区域

| Fleet 名称 | 平台 / 账号 / Region | 首选 Context | k8s 仓库目录 | ArgoCD |
|------|------|------|------|------|
| US Tech Service | AWS `002497567426` / `us-east-1` | `us-eks-tech-002-admin` | `clusters/aws-002497567426-us-tech-service/` | `argocd-us-tech-service.addx.live` |
| US Prod | AWS `302571458622` / `us-east-1` | `us-eks-prod` | `clusters/aws-302571458622-us-prod/` | `argocd-us.addx.live` |
| US Data | AWS `769494896000` / `us-east-1` | `us-eks-data-admin` | `clusters/aws-769494896000-us-data/` | `argocd-us-data.addx.live` |
| US Staging | AWS `390709477306` / `us-east-1` | `us-eks-staging` | `clusters/aws-390709477306-us-staging/` | `argocd-us-staging.addx.live` |
| US Tech Service GKE | GCP `a4xcloud-tech-service-us` / `us-east4` | `gke_a4xcloud-tech-service-us_us-east4_us-tech-service-east4-gke` | `clusters/gcp-a4xcloud-tech-service-us-us-tech-service/` | `argocd-us-tech-service-gke.addx.live` |
| US Prod GKE | GCP `a4xcloud-p-us` / `us-east4` | `gke_a4xcloud-p-us_us-east4_us-prod-east4-gke` | `clusters/gcp-a4xcloud-p-us-us-prod/` | `argocd-us-prod-gke.addx.live` |

常见别名：

- US Tech Service: `us-eks-tech-service`, `us-eks-tech-service-admin`, `arn:aws:eks:us-east-1:002497567426:cluster/us-eks`
- US Prod: `us-eks-prod-admin`, `arn:aws:eks:us-east-1:302571458622:cluster/us-eks`
- US Data: `arn:aws:eks:us-east-1:769494896000:cluster/us-prod-data`
- US Staging: `us-staging`, `us-eks-staging-admin`, `us-eks-staging-iam`

### 未受管集群

以下集群不属于当前受管 fleet（无 k8s 仓库目录、不被 ArgoCD 管理），可能出现在个人 kubeconfig 中，注意与受管集群区分：

| 集群 | 平台 / 位置 | 说明 |
|------|------|------|
| US Prod GKE（旧项目） | GCP `a4xcloud-p` / `us-east4` | 仍在运行，工作负载逐步迁往 `a4xcloud-p-us` 的 US Prod GKE |
| US Tech Service GKE（旧项目） | GCP `a4xcloud-tech-service` / `us-east4` | 仍在运行，工作负载逐步迁往 `a4xcloud-tech-service-us` 的 US Tech Service GKE |

EU Data（`769494896000` / `eu-central-1`）已于 2026-10-26 删除，不要再找。584 账号集群（`584949097249` / `us-east-1`）已于 2026-11-26 删除（DEV/k8s#460），不要再找。

## 执行流程

### Step 1: 环境检查

首次操作时自动检查：

```bash
kubectl version --client
kubectl config get-contexts -o name
```

如果目标 context 未配置，开发者只走下方 `addx-cluster-login`（prod 见“角色分流”），不走以下云账号步骤。

以下仅 SRE / 运维执行：

- AWS EKS: 执行 `aws eks update-kubeconfig --name <eks-cluster-name> --region <region> --alias <preferred-context>`。当前 CN 应改走 TKE；只有用户明确查询历史 AWS China 资源时才使用相应凭据。不要从 fleet 名称猜 EKS cluster name，使用下表。
- GCP GKE: 使用本机 `gcloud`（需已装 `gke-gcloud-auth-plugin`）：
  - `gcloud container clusters get-credentials us-tech-service-east4-gke --region us-east4 --project a4xcloud-tech-service-us`
  - `gcloud container clusters get-credentials us-prod-east4-gke --region us-east4 --project a4xcloud-p-us`
  - WSL 且 `gcloud` 只装在 Windows host 时：不要在 WSL 里运行 `gcloud auth login`，改用 `cmd.exe /c "gcloud container clusters get-credentials ..."`。
- Tencent TKE: 先按上表确定账号和集群，再使用已核验的本机 context。cn-main、cn-prod、staging 和 tech-service 是四个不同目标，不能全部使用 `tke-cn-k8s`。缺失时使用对应账号已有登录态及支持的 kubeconfig 获取流程；不要猜测凭据或退回 AWS CN。

AWS EKS cluster name 速查：

| Fleet 名称 | EKS cluster name | Region | Alias 建议 |
|------|------|------|------|
| US Tech Service | `us-eks` | `us-east-1` | `us-eks-tech-002-admin` |
| US Prod | `us-eks` | `us-east-1` | `us-eks-prod` |
| US Data | `us-prod-data` | `us-east-1` | `us-eks-data-admin` |
| US Staging | `us-eks-staging` | `us-east-1` | `us-eks-staging` |
| EU Tech Service | `eu-eks-tech-service` | `eu-central-1` | `eu-eks-tech-010-admin` |
| EU Prod | `eu-eks` | `eu-central-1` | `eu-eks-prod-admin` |
| EU Staging | `eu-eks-staging` | `eu-central-1` | `eu-eks-staging` |
| SG DevOps | `sg-eks` | `ap-southeast-1` | `sg-devops` |

开发者 staging 访问优先走 `addx-cluster-login`，不是云厂商 admin kubeconfig：

```bash
addx-cluster-login --list
addx-cluster-login us-staging
addx-cluster-login eu-staging
# CN wrapper 当前为 pending-verification；未通过下方完整接入合同前，不运行 cn-staging
```

`addx-cluster-login` 只覆盖 staging。CN 接入必须遵循 [staging kubectl 接入合同](../../delivery/cicd-developer/references/cluster-access/staging-kubectl.md)：目标在其 `clusters.yaml` 中为 `status: enabled`，且新账号 wrapper、OIDC issuer、RBAC 和 kubeconfig 均已核验后，才能使用获准的 alias。当前 CN 仍为 `pending-verification`，应停止该 wrapper 登录流程；仅 `--list` 或配置文件指向 `100052802231` 不代表接入已完成，旧 AWS endpoint/kubeconfig 不得复用。已核验配置的默认 namespace 分别是 `staging-us`、`staging-eu`、`staging-cn`，权限契约是业务 namespace 内只读 + `logs` / `exec` / `attach` / `port-forward` 调试。不要建议开发者用它读取 Secret、写资源、删 Pod、访问 `kube-system` / `argo-cd` / cluster-scoped 资源。

### Step 2: 确认操作目标

从用户描述中解析：

1. 目标集群：匹配区域、环境、账号、ArgoCD host 或 k8s 目录。
2. 目标 namespace：未提供时，SRE 的查看类操作可用 `-A` 搜索；开发者用默认的 `staging-us` / `staging-eu` / `staging-cn` 或询问具体 `staging-*` namespace，不用 `-A`；变更类操作不能默认写到 `default`。
3. 目标资源：明确 kind/name/container，避免对模糊匹配的多个资源直接变更。
4. 操作类型：只读、交互式排障、变更、网络/公开暴露相关变更。

### Step 3: 指定 Context

始终使用 `--context`，不要修改全局 context：

```bash
kubectl --context <context-name> -n <namespace> <command>
kubectl --context <context-name> get <resource> -A   # 仅 SRE
```

### Step 4: 执行操作

#### 查看类操作

只读查看可直接执行，并在输出很长时做摘要：

```bash
kubectl --context <ctx> -n <ns> get pods
kubectl --context <ctx> -n <ns> get deploy,sts,svc,ingress
kubectl --context <ctx> -n <ns> logs <pod-name> --tail=100
kubectl --context <ctx> -n <ns> logs <pod-name> -c <container> --previous --tail=100
kubectl --context <ctx> -n <ns> describe pod <pod-name>
kubectl --context <ctx> -n <ns> get events --sort-by='.lastTimestamp'
kubectl --context <ctx> top nodes   # 仅 SRE（cluster-scoped）
kubectl --context <ctx> -n <ns> top pods
```

以下 Crossplane 扫描仅 SRE。Crossplane v2 的 `*.m.upbound.io` managed resources 是 namespaced 资源。做 fleet、迁移或全应用验收前，先检查 `NAMESPACED` 列；全量只读扫描必须使用 `-A`，否则只会查询当前 namespace，空结果不能证明集群里没有该资源：

```bash
kubectl --context <ctx> api-resources --api-group=s3.aws.m.upbound.io
kubectl --context <ctx> get buckets.s3.aws.m.upbound.io -A -o json
```

如果集群仍安装 legacy cluster-scoped API，迁移验收需要同时查询新旧 API。核对 `Ready` / `Synced` conditions、`metadata.deletionTimestamp`，以及 `managementPolicies` 等删除保护配置：

```bash
kubectl --context <ctx> get buckets.s3.aws.m.upbound.io -A -o json
kubectl --context <ctx> get buckets.s3.aws.upbound.io -o json
```

`-A` 只用于只读扫描，不能直接套用到 patch、apply、delete 等写操作。

#### 交互式排障

`exec`、`port-forward`、临时 debug pod 都需要先说明目标和命令。`port-forward` 只绑定本地调试端口，不替代正式暴露方案。

```bash
kubectl --context <ctx> -n <ns> exec -it <pod-name> -c <container> -- /bin/sh
kubectl --context <ctx> -n <ns> port-forward <pod-name> <local>:<remote>
kubectl --context <ctx> -n <ns> get pod <pod-name> -o jsonpath='{.spec.containers[*].name}'
```

#### 变更类操作

仅 SRE / 运维执行；开发者的 staging 权限是只读，需要变更走 GitOps MR 或 [ops-escalation](../../delivery/cicd-developer/references/ops-escalation.md)。

所有变更必须先展示完整命令、影响范围、回滚方式，等待用户明确确认后执行。优先使用 server-side dry run / diff。

在 live 变更前先判断资源是否被 ArgoCD / Helm / GitOps 管理：

```bash
kubectl --context <ctx> -n <ns> get <kind> <name> \
  -o jsonpath='{.metadata.labels.app\.kubernetes\.io/instance}{" "}{.metadata.labels.argocd\.argoproj\.io/instance}{" "}{.metadata.annotations.argocd\.argoproj\.io/tracking-id}{"\n"}'
kubectl --context <ctx> -n argo-cd get applications.argoproj.io | rg '<app-or-release-name>'
```

如果资源由 ArgoCD selfHeal 管理，live patch / `rollout undo` / 手工改 ConfigMap 可能在下一轮 sync 被覆盖。默认改 GitOps 来源；紧急 live patch 必须同时说明“可能被 selfHeal 回滚”，并补回 GitOps MR。

```bash
kubectl --context <ctx> -n <ns> rollout restart deployment <name>
kubectl --context <ctx> -n <ns> scale deployment <name> --replicas=<N>
kubectl --context <ctx> diff -f <file>
kubectl --context <ctx> apply --dry-run=server -f <file>
kubectl --context <ctx> apply -f <file>
kubectl --context <ctx> -n <ns> delete <resource> <name>
```

持久化配置变更应落到 GitOps 来源：

- 集群平台组件：`k8s/clusters/<cluster>/...`
- ArgoCD Application 入口：`argocd-apps/<cluster>/...`
- 集中审批云资源 / IAM / IRSA / SG 入站规则：`crossplane-infra/<cluster>/...`
- 业务应用资源：对应应用仓 `k8s/overlays/<env>/...`

### Step 5: 结果确认

- 查看类：总结关键状态、异常、下一步建议。
- 变更类：执行后验证结果，如 `rollout status`、期望 replica、事件和 Pod 状态。
- 失败时：保留原始错误关键行，解释最可能原因，给出下一条低风险诊断命令。

## 安全规则

1. 禁止在 prod 集群执行 `delete namespace`。
2. 禁止执行 `kubectl drain`，除非用户明确点名节点、窗口和影响范围。
3. 生产集群变更必须确认具体集群、namespace、资源、命令和回滚方式。
4. 批量变更必须逐项列出，不能把 `-A`、label selector 或通配匹配直接用于写操作。
5. 不要把内部服务公开到公网。公共 Ingress / ALB 仅限 end-user-facing 服务，且必须有 WAF 或安全组来源限制。
6. 不要为内部数据存储添加 `0.0.0.0/0` 入站，不要设置 `PubliclyAccessible: true`。
7. 需要外部 allowlist 的出栈访问必须走 NAT Gateway 稳定 NAT IP；不要把动态 node public IP 加到安全组白名单。
8. 添加公共 DNS 指向 ALB / CLB / 公网 IP 前，先检查后端 Ingress/Service 暴露方式、WAF、security-groups、inbound-cidrs、认证机制，并向用户报告风险。
9. 读取日志或 Secret 周边信息时要避免回显敏感值；发现 token/password/key 只报告字段名和风险，不原样贴出。
10. 不要把 `kubectl rollout undo` 当成 GitOps 回滚方案；ArgoCD selfHeal / Image Updater 可能覆盖它。优先走 ArgoCD/Git revert 或对应应用 runbook。
11. 优先使用 `--context`，避免 `kubectl config use-context` 改变用户全局状态。
12. 全量只读审计自定义资源前先检查 `kubectl api-resources` 的 `NAMESPACED` 列；namespaced 资源必须使用 `-A`，不能把当前 namespace 的空结果当作 fleet 无资源。

## 示例

### ❌ Bad

#### 1. 不确认就执行生产变更

```
用户：帮我重启 US Prod 的 payment-service
AI：已执行 rollout restart。
```

问题：生产变更未经确认，且没有说明 namespace、命令和回滚方式。

#### 2. 修改全局 context

```bash
kubectl config use-context us-eks-prod
kubectl -n prod get pods
```

问题：污染用户其他终端会话。应使用 `--context us-eks-prod`。

#### 3. 模糊批量删除

```bash
kubectl --context eu-eks-prod-admin delete pod -A -l app=worker
```

问题：跨 namespace 写操作，影响范围不清楚。

#### 4. 公开内部工具

```bash
kubectl --context us-eks-tech-002-admin -n sourcebot apply -f public-ingress.yaml
```

问题：内部工具公开暴露前没有检查 WAF、source IP restriction 或应用层认证。

#### 5. 漏掉 Crossplane v2 的其他 namespace

```bash
kubectl --context us-eks-prod get buckets.s3.aws.m.upbound.io
```

问题：`buckets.s3.aws.m.upbound.io` 是 namespaced 资源。命令只检查当前 namespace，不能根据空结果判断集群里没有 Bucket。

### ✅ Good

#### 1. 只读排查直接执行

```
用户（开发者）：看一下 EU Staging 的 personalization-engine 为什么不健康

AI：我会用 addx-cluster-login 的 eu-staging 在 staging-eu 内只读检查，不跨 namespace：
addx-cluster-login eu-staging
kubectl --context eu-staging -n staging-eu get pods | rg personalization-engine
kubectl --context eu-staging -n staging-eu get events --sort-by='.lastTimestamp'
```

#### 2. 变更前确认（仅 SRE）

```
用户：帮我重启 US Prod 的 payment-service

AI：我将执行生产变更：
- 集群：US Prod (`us-eks-prod`)
- Namespace：prod
- 命令：kubectl --context us-eks-prod -n prod rollout restart deployment payment-service
- 验证：kubectl --context us-eks-prod -n prod rollout status deployment payment-service

确认后我再执行。
```

#### 3. context 缺失时给出正确配置方式（仅 SRE）

```
用户：看 US Prod GKE 的 argocd

AI：本机没有目标 GKE context。先获取凭据（WSL 且 gcloud 只装在 Windows host 时，用 cmd.exe /c 包一层）：
gcloud container clusters get-credentials us-prod-east4-gke --region us-east4 --project a4xcloud-p-us
```

#### 4. GitOps 持久化（仅 SRE）

```
用户：把 CN Staging 的 ArgoCD 配置永久改掉

AI：这是 GitOps 管理的集群组件，我会改 `k8s/clusters/tencent-100052802231-cn-staging/...` 并走 MR；只有紧急恢复才做 live patch，并在恢复后补回 GitOps。
```

#### 5. Crossplane v2 全量验收（仅 SRE）

```
用户：确认 US Prod 所有 Crossplane S3 Bucket 都正常

AI：我会先确认 CRD 作用域，再跨 namespace 检查 v2 资源，并同时排查 legacy API：
kubectl --context us-eks-prod api-resources --api-group=s3.aws.m.upbound.io
kubectl --context us-eks-prod get buckets.s3.aws.m.upbound.io -A -o json
kubectl --context us-eks-prod get buckets.s3.aws.upbound.io -o json
```

#### 6. 开发者问 prod

```
用户（开发者）：prod 上我的应用部署了吗？

AI：prod 不支持开发者 kubectl。我先用 argocd skill 查 Application 的 Sync / Health 和发布历史，再用 cmdb 核对运行镜像；不够时看 Grafana 指标、日志平台和 GitLab pipeline。
```

## 豁免

| 场景 | 条件 |
|------|------|
| 紧急故障恢复 | 用户明确说明紧急情况、目标和允许跳过常规确认；仍需在结果中报告实际命令 |
| 非公司集群 | 用户提供的 context 不在上述当前活跃集群表中；按普通 kubectl 操作处理，但仍遵守安全规则 |

豁免方式：`/override skill=k8s-ops reason="紧急故障恢复"`

## 平台服务协作

- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。
- Buzz **sre-agent** · `@sre-investigator`。AWS fleet 只读排查；其他云或写操作需走已核验适用入口。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
