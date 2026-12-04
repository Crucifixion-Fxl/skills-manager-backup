---
name: ops-guardrails
description: 运维 AI 在执行有风险的基础设施动作前的预检 checklist。当 AI 准备做这些事时强制触发：接手开发者的运维协作 Issue 或据此拆实施任务/补建基础设施、申请公网 DNS 解析、改 Ingress/SG/NodePool、push 到 master、跨仓库 glab、kubectl apply 到非 GitOps 路径、写 ExternalSecret/Rollout/AnalysisTemplate/TKE Ingress、把新 Application 部署到已有 namespace、给用户断言根因或写设计方案。
---

**写入 memory 时**：遵循 [极简写入规约](../../agent-harness/dev-infra/references/memory-writing.md)：只增量写长期约束与入口，默认≤5条/≤10行/约≤200字，语义去重；保留既有授权边界和安全门禁，详情留文档。此规约不新增写入授权。

# ops-guardrails

## Description

A4x 运维 AI 的"动作前必检"清单。**不是教学文档**，是 AI 在自己即将执行某类动作时强制走一遍 checklist 的拦截器。规则来自 Codex 全局 `AGENTS.md` 网络安全硬性规则、k8s 项目文档/事故复盘和明确 feedback。

与 `cicd-developer` / `cicd-opensource` / `argocd-deploy` 是**互补**关系——那些是"怎么做"，本 skill 是"做之前先停一下检查"。

## Rules

### 何时必须触发

下面任一**关键词或动作**出现，必须先走对应章节的 checklist，**不要先动手**：

| 触发动作 / 关键词 | 走哪一节 |
|---|---|
| 接手开发者运维协作 Issue、准备照其方案拆实施任务或补建组件/依赖 | §0 接单前提审查 |
| 加 DNS、添加解析、`scheme: internet-facing`、改 Ingress annotations、新建公网 ALB/CLB | §1 网络与公网暴露 |
| `PubliclyAccessible: true`、`0.0.0.0/0` 入站规则、给 RDS/ES/Redis/中间件 UI 开公网 | §1 网络与公网暴露 |
| 跨区域访问 RDS / 第三方 API、新 workload 需要稳定出口 IP、加 SG 白名单、新建 NodePool、动 NAT 路由、**把 Pod/workload 迁到私有子网池（nat-egress/cicd-system/crossplane-providers）或改 DRC/nodeSelector 让它落私有节点** | §2 出站与 NAT |
| `git push` 目标是 master/main、`glab mr <subcmd> <IID>`、创建 MR、长任务要在共享仓库改东西、新建 GitLab 仓库 | §3 Git 与 MR |
| 主动 `kubectl apply`、改 `clusters/*/resources/staging-us/*`、删 apisix YAML、CI 里写 kubectl/helm | §4 GitOps 边界 |
| 新 Application / Helm release 部署到一个 namespace、`prune: true` 接管已有资源 | §5 Namespace 与替换 |
| 写 ExternalSecret、决定 Vault 路径写到哪、多个 ES 指向同一个 Secret | §6 ESO 与 Vault 路径 |
| 写 Rollout / AnalysisTemplate、改 PromQL rate 窗口、canary 加权策略 | §7 Rollouts 与 Analysis |
| 在任一 CN TKE 集群写或改 Ingress | §8 TKE Ingress |
| 准备给用户讲根因 / 写设计方案 / 说"违反约束"或"Skill 教错了" | §9 推断与决策纪律 |

单独的只读动作（`get`/`describe`/`list`/读 YAML/查 Argo CD UI/查 git log）不触发变更 checklist；接手协作需求仍执行 §0，调查本身可保持只读。

### §0 接单前提审查

开发者的 Issue 是需求来源，其中的实现建议不自动成为已批准方案。拆实施任务、写方案或补建任何组件/依赖前，先使用 [ops-collaboration-request 的接单评估规则](../../collaboration/ops-collaboration-request/references/ops-intake.md)：还原目标、验收和真实约束，核验相关现有能力，并留下简短的方案取舍与证据。旧单同样适用。

未找到提交者指定产品不等于没有可用能力；查询失败/无权限不等于能力不存在。不要为了走通其方案递归补建基础设施。已有有效技术决策需核验并保留；只有证据支持的缺口才进入新建提案，仍遵循原有授权和下方安全门禁。

### §1 网络与公网暴露

来源：Codex 全局 `AGENTS.md` §Network Safety Red Lines 和 k8s GitOps 文档。**无例外**。

### 1A. 申请公网 DNS（指向 ALB/CLB/公网 IP）

不得直接添加，先核查解析目标背后的服务：

1. **找 Ingress / LB**：`kubectl get ingress -n <ns> <name> -o yaml`
2. **判"是否裸奔"**——以下三项**都没有**才是裸奔：
   - 来源 IP 限制（`alb.ingress.kubernetes.io/security-groups` 指向白名单 SG，如 `ingress.addx.io/sg=office` 注入的 from-office SG；或 `inbound-cidrs` 非 `0.0.0.0/0`）
   - WAF（`alb.ingress.kubernetes.io/wafv2-acl-arn` 或云厂商等价）
   - 应用层认证（SSO / OAuth / Basic Auth，**不是裸登录页**）
3. **判"是否内部工具"**——admin / Grafana / Prometheus / Kibana / Sourcebot / Sourcegraph / RabbitMQ-UI / Kafka-UI / Redis Commander / 数据库 / 队列控制台 / 调试入口都是
4. **决策**：
   - 内部工具 + 裸奔（三项全无）→ **拒绝添加**，回复申请人改造（加 office IP 白名单 SG，或 `scheme: internal` + 内网域名 `*.internal.addx.live`，或补应用层 SSO）
   - 面向 C 端的公开服务（官网 / App 入口 / OAuth 回调）→ 来源 IP 不限定，**WAF 必须挂**
   - 内部工具 + SG / WAF / SSO 任一项成立 → 可加；已绑定 office 白名单 SG 的 Ingress 不强制要求 WAF

参考扫描工具：skill `ingress-security-scan`。

### 1B. 内部服务暴露公网

**禁止**：

- RDS / ElastiCache / OpenSearch 开 `PubliclyAccessible: true`
- SG 入站规则 `0.0.0.0/0`，只有两种面向 C 端的公网入口除外：
  - HTTP(S) 入口的 ALB，必须挂 WAF；
  - 设备或客户端直连的非 HTTP L4 入口（NLB 前端 SG，或只挂在该入口专用节点上的 SG；WAF 不适用）：只开放该协议的服务端口，不加到共享 SG 或节点通用 SG 上，并在部署记录里写明端口、挂载对象和 operator 确认。
- 把"调试方便"作为开公网理由——用 `kubectl port-forward` 或 VPN

---

### §2 出站与 NAT

来源：Codex 全局 `AGENTS.md` §Network Safety Red Lines + k8s 事故复盘 / plans。

### 2A. 工作负载的私网与稳定 NAT 出口

以 [应用接入 NodePool](../../delivery/cicd-developer/references/nodepool-placement.md) 为放置合同：**所有应用默认使用私有子网和稳定 NAT 出口**。计算池用途和网络出口分别判断，不把 `nat-egress` 当作所有业务的通用池，也不为单个工作负载新建 egress 池。

1. 根据负载用途、镜像架构、Spot/on-demand 和恢复要求选择已有能力池；普通应用优先采用符合要求的 shared 池。存量迁移保留既有架构和容量类型，例外按放置合同处理。
2. 同时核对 Git 声明和 live 的 NodePool → NodeClass、网络标签、taint、容量、子网及路由；池名、Ready 状态或某个节点在私网都不能证明后续供给始终走 NAT。仅经验证的私网供给可带 `network.addx.io/egress: private-nat`，不要给旧公网节点补标签。
3. 目标池尚无合格私网供给时，记录独立平台前置条件；应用接入不得顺带创建或扩容池、去 taint、切换 NodeClass 或退回公网节点。平台变更先盘点现有消费者与节点替换影响，再按独立 GitOps 流程评审和执行。
4. 网络验收须核对实际子网、路由、NAT 和目标访问限制，并从实际目标 Pod 有超时地执行 `curl -4 https://checkip.amazonaws.com`，与相应云账号和区域的 NAT 固定出口 IP 交叉核对；内网、peering 和 endpoint 流量按实际路由验证。

### 2B. NAT 路由配置

- NAT gateway 应在独立专用子网（/28 即可），该子网路由表只有 `0.0.0.0/0 → IGW`
- **绝不能在 NAT 所在子网的路由表上添加指向该 NAT 的路由**——会环路
- 工作负载子网路由表才指向 NAT
- 排查 NAT 不通：先看 NAT 子网路由表是否指向自己。`traceroute` hop 2 到 NAT 私有 IP、hop 3 全超时 = 环路

### 2C. SG 白名单源 IP

- **禁止**把节点的 ephemeral / 动态公网 IP 加白名单——节点重建即失效
- 必须用 NAT EIP 或 office 静态 IP

### 2D. 把工作负载迁到私有子网池前——peering 路由 parity 预检

来源：2026-06-10/11 连环事故 **4 例**（302/740/002 ESO→Vault + cn-dev ESO→builder Vault + cn-dev repo-server→内部 Harbor OCI），全因「把消费者迁到私有子网池后，私有子网路由表缺到依赖所在 VPC 的 peering 路由」。

把任何 Pod 迁到**私有子网池**（`nat-egress` / `cicd-system` / `crossplane-providers` 等走 NAT 的池，或改 DRC/values `nodeSelector` 让它落私有节点）**之前**，核对它的跨 VPC 依赖在池的**每一张**私有子网 RT 里都有 peering 路由：

1. **列依赖**：该负载要连哪些跨 VPC 的内部端点？常见——Vault（按目标 ClusterSecretStore 的真实 server；US/EU 可能使用 `vault-{us,eu}-internal[.builder].addx.live`，新 CN staging 为集群内独立 Vault，不能拼旧 CN Builder 域名）、内部 Harbor（`registry-harbor-*`，**OCI base chart 依赖也算**，repo-server 拉它要够得着）、跨账号 RDS、其它 `*-internal.addx.live` / `internal-*.elb` ALB。
2. **解析落点**：解析实际 endpoint，再用目标云账号的 VPC、子网、路由表验证归属，不能凭 IP 前缀判定账号。旧 AWS CN 的 10.228/10.236/10.237 网段只属于历史排障线索；当前 CN 为腾讯云，staging 的 ESO 指向本集群 Vault，详见 [CN 腾讯云环境事实与核验入口](../k8s-ops/references/cn-tencent-inventory.md)。
3. **逐张比对**：枚举池的全部私有子网及各自路由表，确认依赖 CIDR 与去程/回程路由。历史 cn-dev 的“3 张表仅 1 张有 peering”说明应逐张检查，不代表当前 CN 的路由拓扑。AWS 查 VPC peering/TGW；腾讯云按当前 VPC、对等连接/CCN/NAT 路径核查。
4. **缺则补**：通过对应云的 GitOps 资源准备精确 CIDR 和路由目标变更，核对回程后按授权执行；不要在腾讯云目标上运行 `aws ec2 create-route`，也不要默认放宽到整个 /16。
5. **验证**：消费者起来后实测——CSS 看 `.status.conditions[?(@.type=="Ready")].status==True`（**不是 `kubectl get clustersecretstore` 的 capabilities 列 `ReadWrite`，那个永远在**），或 debug pod 裸 TCP。

**陷阱**：
- SG drop 和黑洞路由**症状完全相同**（静默超时 / `unable to create client` / `context deadline exceeded`）——**先查 RT peering，别先怪 SG**（Vault/Harbor 内部 ALB 前端 SG 入站常本就 `0.0.0.0/0`）。
- ArgoCD app `Synced·Degraded` 但 `health.message` 空、`status.resources` 子资源全 `health=-` → 查带自定义健康检查的 CRD：`ClusterSecretStore`/`ExternalSecret` 的 `Ready` 条件会 roll up 成 app Degraded 但**不在 resources 内联显示**，直接 `kubectl get clustersecretstore <n> -o jsonpath` 看 conditions。
- US/EU staging 的 Builder Store 仍需核查；CN 新 staging 的 CSS 当前叫 `vault-backend`，指向本集群 Vault。扫描实际 server/auth/Ready，不能仅凭 Store 名推断 Builder/Ops 权限域。

---

### §3 Git 与 MR

来源：历史事故与评审反馈。

### 3A. 直推 master/main：禁止

所有变更走 MR：建分支 → 推送 → 创建 MR → 用户审核合并。紧急修复也不豁免（曾因直推 master 删 ArgoCD Ingress 全集群挂）。

唯一例外：[cloud-cost-optimization](../cloud-cost-optimization/SKILL.md) 把扫描产物写入 `DEV/finops-optimization` 的数据目录 `scans/` 与 `registry/findings.json` 时直接提交 master（纯数据产物）；同仓库的 `knowledge/` 和其他文件仍走 MR。

### 3B. glab 跨仓库 MR 操作

`glab mr <subcmd> <IID>` 按 cwd 的 `git remote` 推断 project，**跨仓库会误命中 cwd 同号 MR**：

```bash
# 先确认 cwd 对应的 project
git remote get-url origin

# 跨仓一律走 REST API，显式带 project id
glab api --method PUT "projects/<project_id>/merge_requests/<iid>" --field "description=$DESC"
```

`project_id` 从 `glab api "projects/<url-encoded-path>"` 或 list MR 结果取。

### 3C. 共享仓库（k8s / argocd-apps / vault-policies / skills / crossplane-infra）长任务

主 checkout 会被并发 AI 进程切走分支导致 commit 错乱。**必须**用 git worktree：

```bash
cd <k8s checkout>
git fetch origin
git worktree add <k8s checkout>.<topic> -b <branch> origin/master
cd <k8s checkout>.<topic>     # 所有 edit/commit/push 都在这里
# 完成后
cd <k8s checkout>
git worktree remove <k8s checkout>.<topic>
git worktree prune
```

路径约定：`<主 repo>.<topic>` 同级目录。

### 3D. 新建 GitLab 仓库

API 创建的仓库默认两个坑：

1. `shared_runners_enabled=false` → CI stuck "no runners that match all tags"
   - 修：`glab api projects/$ID --method PUT -F "shared_runners_enabled=true"`
2. 首个 push 的分支自动 protected → `force-with-lease` 被拒
   - 修：`glab api projects/$ID/protected_branches/<url-encoded-branch> --method DELETE`
   - 更优：建仓后**先 push 一个空 main**，再推 feature branch

### 3E. `default.before_script` 兼容 compliance

group compliance 注入 `global:credentials-scan`（trufflehog 镜像）会继承项目 `default.before_script`。**任何依赖项目镜像 binary 的命令必须 guard**：

```yaml
default:
  before_script:
    - command -v go >/dev/null 2>&1 && go env || true
```

特征信号：branch-push pipeline 成功 + MR pipeline `.pre` `script_failure` + trace 末尾 `<bin>: command not found` = compliance 继承踩坑。**不要**删 `default.before_script`，也**不要**改 group compliance。

---

### §4 GitOps 边界

来源：历史事故与评审反馈 + cicd-developer 的"CI 不部署"红线。

### 4A. CI 禁止部署动作

CI 只构建镜像。**禁止** `kubectl apply` / `helm install` / `helm upgrade`。部署一律 ArgoCD。

### 4B. 非 GitOps 纳管路径（合并 ≠ 生效）

`clusters/aws-002497567426-us-tech-service/resources/staging-us/` 下的 `ingress/` `service/` `deployment/` `configmap/` 等**不在任何 ArgoCD App 监听范围**（资源仅有 `k8slens-edit-resource-version` 标签，无 `argocd.argoproj.io/tracking-id`）。

改动这些目录后：

- MR 描述里**必须**点明"该路径非 GitOps 纳管，合并后需手工下发"
- MR 合并后**手工** `kubectl apply -f ...`
- 不下发就是 Git ↔ 集群 drift

### 4C. apisix-gateway 删除资源

`apisix-gateway/scripts/apply.sh` 已加 prune 步骤（`APPLY_PRUNE=true` 默认开），合并删除 YAML 的 MR 后会自动清理 etcd 中的孤儿资源——**但仅限** `upstreams` / `global_rules` / `routes` 三类。其它资源仍只 PUT 不 DELETE：

- `consumers/`：保守策略不 prune（可能人工创建），删 YAML 后必须手工 admin API DELETE
- `global-plugins/`、ConfigMap 等其它目录同理：不在 prune 列表的都要手动清

手工 DELETE 操作：

```bash
kubectl -n staging-us port-forward svc/apisix-admin 9180:9180
ADMIN_KEY=$(kubectl -n staging-us get secret apisix-secrets -o jsonpath='{.data.ADMIN_KEY}' | base64 -d)
curl -X DELETE -H "X-API-KEY: $ADMIN_KEY" http://127.0.0.1:9180/apisix/admin/consumers/<id>
```

落地特征：apply Job 日志末尾会打印 `=== Pruning orphan resources (APPLY_PRUNE=true) ===` 一段，列出被 prune 的 id；列出来的不用管，没列的资源类型才需要手工删。

### 4D. CronJob 同步类资源（vault-policies / casdoor-sync）

走 sg-devops 上 K8s CronJob，不走 GitLab CI push。改完 YAML 合并后等 `*/3` 周期，或 `kubectl create job --from=cronjob/...` 手工触发，不要走 CI。

---

### §5 Namespace 与替换

来源：历史事故与评审反馈。

部署新 Application / Helm release 前：

1. `kubectl get all -n <namespace>` 查 namespace 是否已有运行服务
2. **有 → 必须换独立 namespace**（如新 Harbor 用 `registry` 而非 `harbor`）
3. ArgoCD `prune: true` + `selfHeal: true` 会接管 namespace 内不属于它的资源 → 数据可能保留但服务必断
4. "新旧并行"也要物理隔离（不同 namespace），不要靠 label selector

---

### §6 ESO 与 Vault 路径

来源：历史事故与评审反馈 + cicd-developer 的"禁止多个 ExternalSecret 写同一个 target Secret"红线 + 路径选择决策树。

### 6A. 多 ES 共享 target Secret = 反模式

```bash
kubectl -n <ns> get externalsecret \
  -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.target.name}{"\n"}{end}'
```

`target.name` 必须唯一。重复 = 事故现场或事故前夜。两种失效路径：

- **double Merge**：两个 ES 都不创建 Secret → `secret not found`
- **Owner + Merge**：Owner ES server-side apply 反复擦掉 Merge ES 字段 → Pod 重启拿到不完整 Secret 直接挂

正确模式：

- **A（推荐）**：单 ES + `dataFrom.extract`，从多个 Vault 路径一次拉所有字段
- **B**：两个独立 target Secret，各自 Owner，envFrom 引两次

### 6B. Vault 路径决策树

按顺序回答，命中即停：

1. **CI/CD 工具链 / 平台组件自身的凭据**（ArgoCD 拉 Git、Casdoor 连 MySQL、Harbor 后端 S3、gitlab-runner token）→ `secret/cicd/<component>/<key>`，业务 app 不读不写
2. **Crossplane / Platform Admin 生成、给 app 用的平台资源凭据**（AWS IAM key、auth OIDC client secret）→ `secret/{env}/<platform>/application/<app>/<key>`（`<platform>` ∈ `aws` / `auth`）
3. **app 自己拥有自己用的密钥**（业务 DB、第三方 API、Sentry DSN）→ `secret/{env}/app/<app>/<key>`
4. **老应用未在 gitlab-vault-sync 注册** → 维持 `secret/<app>/<env>/*`，不迁移、不双写

**禁止**：

- 业务 app 写 `secret/cicd/*`（policy 直接 403）
- 用 `secret/{env}/app/shared/*` 当共享区（违反 app 路径 == app 所有权）
- 跨 pre/prod 用 Maintainer+ token 给 Developer 代跑（policy 灰区，要 prod 就申请权限）

跨 app 共享第三方凭证 → 当平台组件放 `secret/cicd/<service>/<credential>`，按 [vault-kv-manager](../../security/vault-kv-manager/SKILL.md) 申请针对该子路径的只读访问。

---

### §7 Rollouts 与 Analysis

来源：历史事故与评审反馈。

### 7A. AnalysisTemplate 必查项

1. **rate 窗口 ≥ 4 × Prometheus scrape_interval**
   - kubernetes-pods job 是 30s → 窗口 ≥ 2m
   - 查：`kubectl -n prometheus get cm prometheus-server -o yaml | grep scrape_interval`
   - 小于 → `rate()` 样本不足返回空 → empty-guard 自动 pass → 判定失效
2. **必须三段式判定**，只有 `successCondition` 等于没判定：
   ```yaml
   successCondition: len(result) == 0 || isNaN(result[0]) || result[0] >= 0.99
   failureCondition: len(result) > 0 && !isNaN(result[0]) && result[0] < 0.95
   failureLimit: 2
   ```

### 7B. background analysis 必须显式 canary-hash

`canary.analysis`（贯穿 rollout 的后台判定，非 per-step）**不自动注入** `canary-hash`：

```yaml
canary:
  analysis:
    templates:
      - templateName: <name>
    args:
      - name: canary-hash
        valueFrom:
          podTemplateHashValue: Latest   # canary RS hash；Stable 是 baseline
```

漏了 → `InvalidSpec: args.canary-hash was not resolved`，Rollout Degraded（应用本身不受影响，但 ArgoCD 飘红）。

### 7C. ALB 真加权 canary 三件套

`trafficRouting.alb` + background AnalysisTemplate + `ignoreDifferences` 三处必须**同步做齐**，缺一组就走不通。

### 7D. Tier 1 vs Tier 2 准入

- 默认 Tier 1（空 canary strategy，等价 RollingUpdate）
- Tier 2（ALB weighted + Prometheus AnalysisTemplate）准入门槛：staging 流量足够 + `replicas > 2` + 非内部工具
- 不满足门槛强上 Tier 2 → AnalysisRun 永远空结果 → 判定失效或 rollout 卡死

---

### §8 TKE Ingress

来源：历史事故与评审反馈。

当前 CN 的 prod（老账号 cn-main 与新账号 cn-prod 两个集群）、staging、tech-service 都是 TKE，但 controller / 证书契约不同，不能把旧 cn-main 模板复制到新账号：

1. 从目标 `argocd-apps` Application 的全部 sources、values 和 patches 确定实际 qcloud controller 配置。
2. 使用目标账号的 CLB 和 SSL 证书；新账号 `100052802231`（cn-prod、staging、tech-service）的证书/CLB ID 不能沿用老账号 `100014919455`（cn-main）的值。
3. 旧 cn-main 的部分 Ingress 通过 `spec.tls.secretName` 指定证书；缺少其要求的 TLS 可导致 `E4040 CertError`。新 tech-service ArgoCD 已在 CLB 终结 TLS，使用 `ingress.cloud.tencent.com/certificate` 且 `tls: false`，不是一律必须写 `spec.tls`。
4. 固定 CLB 注解可能是 `kubernetes.io/ingress.qcloud-loadbalance-id` 或 `kubernetes.io/ingress.existLbId`，以当前配置为准；`existLbId` 可能不可原地修改，切换需单独核对有界重建方案及授权。
5. staging 证书引用以 `clusters/tencent-100052802231-cn-staging/cicd/bootstrap/ingress-certificate-references.yaml` 为准，不默认使用旧 `addx-live-2023-wgyxwfot`。实时验收 HTTPS、证书域名、CLB 安全组、后端和 readiness。

---

### §9 推断与决策纪律

来源：历史事故与评审反馈。

### 9A. 验证再断言

要给用户讲根因 / 说"X 行为导致 Y" / 说"Skill 教错了" / 说"违反平台约束" 之前：

1. **先 `git log --all` 看完整历史**，特别是 `--diff-filter=A` 找首次创建版本，`git show <commit>:path` 读原始内容
2. 不要从一次观察推断广义行为——"我看到 Secret 只剩 3 个 key" ≠ "Owner ES 在抹字段"
3. 断言"X 导致 Y"要么有官方文档/源码证据，要么自己起 minimal repro 验证
4. 断言"Skill 缺陷"前**完整 grep 该 Skill**，红线和反例往往写在不显眼章节但确实存在
5. 给"修复方案"前先 `git fetch --all` 看 owner 是不是已经在修了
6. 写完一长串分析后才发现错 → **主动撤回**，不要嘴硬

### 9B. 既往决策先于约束

做"设计文档 vs 实现"对比扫描时，**任何"违反强约束"的项目，必须先反向搜既往拍板例外**：

1. 见到"必须 / 禁止 / 强约束"用词 → 立即搜既往决策：相关 Issue / MR、仓库文档和当前会话历史
2. 三档分类：
   - ✅ 一致
   - ✅ 不一致但**已有拍板决策**（带 Issue / MR / 文档出处）
   - ⚠️ 不一致**且无既往决策** ← 这才是真 deviation
3. 明确的拍板决策必须**当场**写进对应 Issue / MR 或文档，不能等审计时才追认

### 9C. 设计前先摸底

新改造项默认顺序：**摸底 → 方案（多选项对比）→ 评审 → 落地计划 → 代码**。

- 摸底产出：现状事实、约束、痛点、已有相关决策、stakeholder
- 方案产出：多选项对比 + 推荐 + 风险 + 前置条件，**不含**具体代码
- 除非用户说"开始写"，否则不要主动问"要不要我现在写 XX"
- 例外：已有方案的小改动 / bug 修复可省略摸底

### 9D. 不提前收工

TodoWrite 里只要有 `pending`，当前会话就没完。**不要**主动说"收工了"/"今天到这里"/"要不要整理日报"/"下次继续"。继续推下一个 pending，直到清零或用户明确叫停。

阻塞场景说"阻塞在 X 等待 Y"是可以的，但仍继续推能推的 item。

### 用法约定

- 这个 skill 是 **AI 自检拦截器**，不是给用户看的教程。每次触发动作前 AI 自己走完对应章节的 checklist 再执行
- 检查项命中 ⚠️ 或拒绝条件 → 停手 + 把违规项和建议改造方案告诉用户，不要硬上
- 章节随事故 / feedback 持续增补；新增条目必须有事故或 Issue / MR 引用，不写理论规则

## Examples

### Bad

```
用户：给 sourcebot.addx.live 加个 DNS 解析指到 ALB

AI：
1. 直接调 aliyun DNS API 添加 CNAME
2. 不查 Ingress 是否有 SG / WAF / 应用层认证
3. 等用户事后发现裸奔再补救
```

问题：违反 §1A——内部代码搜索工具是典型的内部工具，加 DNS 前必须先核查三件套，裸奔就拒绝并要求改造，而不是先加再说。

```
用户：在 us-tech-service 部署一个新服务，要从节点出去访问 us-prod RDS

AI：
1. 直接新建 sourcebot-egress NodePool
2. 把节点 ephemeral 公网 IP 加到 RDS 安全组白名单
3. 跑通了就交付
```

问题：违反 §2A——应按用途选择已有能力池并核验私网 NAT 供给；违反 §2C——节点 IP 是动态的，重建即失效，必须用 NAT EIP。

### Good

```
用户：给 sourcebot.addx.live 加个 DNS 解析指到 ALB

AI：
1. 触发 §1A，先 kubectl get ingress -n sourcebot sourcebot -o yaml
2. 核查三件套：SG / WAF annotation / 应用层认证 → 缺 SG + WAF
3. 判定为内部工具 + 裸奔 → 拒绝直接加 DNS
4. 回复用户："sourcebot 是代码搜索（内部工具），现在裸奔。建议任选其一：
   (a) 加 alb.ingress.kubernetes.io/security-groups 指向 office IP 白名单 SG
   (b) 改 scheme: internal + 走 sourcebot.internal.addx.live 内网域名
   改完再来加 DNS"
5. 不动手，等用户决策
```

```
用户：长任务，在 <k8s checkout> 改一批 cluster overlay

AI：
1. 触发 §3C，因为有并发 AI 风险
2. cd <k8s checkout> && git fetch origin
3. git worktree add <k8s checkout>.cluster-overlay -b feat/xxx origin/master
4. 全程在 worktree 内编辑 / commit / push
5. 完成后 git worktree remove + prune
```

```
用户：跨仓改一个 MR 描述，cwd 在 k8s 仓，要改的是 engineering/skills!333

AI：
1. 触发 §3B，glab mr 跨仓有踩坑风险
2. git remote get-url origin → 确认是 DEV/k8s（不是目标仓）
3. 改走 REST API：
   PROJECT_ID=$(glab api "projects/engineering%2Fskills" | jq -r .id)
   glab api --method PUT "projects/$PROJECT_ID/merge_requests/333" --field "description=..."
4. 不在 k8s cwd 跑 glab mr update 333
```

## 平台服务协作

- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。
- Buzz **运维值班告警群** · `@ops-oncall-desk`。运维告警、既有事故的协作分诊；紧急事故仍走既定值班和事故流程。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
