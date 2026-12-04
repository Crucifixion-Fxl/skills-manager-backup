---
name: vault-kv-manager
description: Route HashiCorp Vault KV and access requests across Ops and Builder Vault. Use for questions about who can read or write a credential, local development configuration, KV CRUD and 403 troubleshooting, app owner registration, workload read access, machine identity, and production approvals. Start with user intent, then verify the current actor, execution host, and required target role for live or access-related work.
---

# vault-kv-manager

通过 Vault HTTP API 管理公司 Vault 实例上的 KV 密钥。覆盖 **Ops 域** 和 **Builder 域** 两套 Vault 体系。

**适用场景：**

- 在 Ops 或 Builder Vault 上增删改查 KV 密钥
- 给开发者开通应用的 Vault 权限：权限自动给的新服务（US、EU、CN staging，CN、US、EU prod）随部署自动给，写密钥用 vault-auto-sync（prod 要飞书两级审批）；其他集群和存量应用通过 gitlab-vault-sync apps-registry 注册
- 排查开发者 `permission denied` 问题
- 列出路径下的 key / 查看历史版本

## 请求分流与执行身份

1. **先判意图**。路径、权限制度、接入方案等文档咨询，以及只审查清单的请求，用现有文档和声明回答，无需登录。用户问当前账号能否操作、请求排障、实际读取或改动时，才按任务范围核验相关身份；权限核验可从只读证据开始，无需先尝试写入或等待 403。
2. **逐操作落到具体执行端**。记下环境、凭据实际可访问的最高环境、Vault 实例/域与精确路径、归属应用或平台、操作和消费方。核验当前主体、执行主机、目标操作要求的角色：个人账号查应用仓的有效 GitLab 角色和对应 registry；Workload 查目标 Store 的认证合同与路径授权；机器查该机器绑定的身份。需要访问当下 Vault 时，再用已授权会话验证实例、身份和 data/metadata 路径能力，按下方最小核验方法执行。发起用户、AI 进程和真实消费者分别核对。
3. **核对授权口径**。跨机交接记录实际采用的来源仓与 commit，或技能正文 hash。旧会话、缓存和执行主机上的规则有差异时，以维护方指定的权威仓库分支版本核对后再执行受控操作。以分级、当次授权和实际 ACL 同时成立为执行条件；旧 ACL 的 create/update、已有 registry 条目或上一次审批均不能授权本次 L1 操作。

按下面的[密钥分级与操作主体](#密钥分级与操作主体)决定谁能执行，再按本表准备具体交付，分别跟踪每个环节。

| 当前事项 | 下一步 |
|---|---|
| 权限自动给的新服务：US、EU、CN staging 和 CN、US、EU prod 上用「服务自己的项目」`app-runtime-<仓库名>` 部署的 | 不提登记 MR 和授权 MR。写业务密钥一律用 [vault-auto-sync](references/vault-auto-sync.md)（`scripts/vault_auto_sync.py submit`）：staging 不审批、立刻写入；prod 飞书两级审批（仓库 Maintainer，再 SRE）后写入。staging 仓库 Developer 及以上、用公司邮箱的成员还能自己登录读、建、改 `staging/app/<仓库名>/`（不能删）；prod 人读不了。服务自动只读自己的目录。见 [新服务：权限自动给](../../delivery/cicd-developer/references/vault-paths/auto-reader.md)。本表下面几行和场景 C 说的是登记文件里的老应用、其他集群和 pre。 |
| 本地开发、真实接口联调 | 先区分验收的是业务接口还是真实 Vault 身份。仅验业务接口时，使用项目支持的开发凭据注入（如本机私有、Git 忽略的 `.env.local`）；远程 Dev 机可交付代码和清单。生产凭据由已授权的生产入口消费。 |
| dev/staging app-owned 人员写入（存量登记应用、其他集群；权限自动给的新服务见第一行） | 应用仓 Maintainer+ 在已核验的工作站以 owner 身份操作；用户当次授权覆盖的操作可由该工作站 AI 代做，SSO/MFA 由用户在工作站完成。已有授权覆盖的动作直接继续。普通 Developer 只读。 |
| owner 自助写未经验证或被拒 | 核对 GitLab 角色、目标 registry、同步和 token。Maintainer+ 且缺登记时，开发 AI 提 `DEV/gitlab-vault-sync` MR，请运维审核合并；同步并刷新登录后，再核验精确路径。仅缺 GitLab 角色时走仓库授权流程。 |
| 工作负载读取 / 路径授权 | 按[目标集群的 Store 选择与独立读取授权](../../delivery/cicd-developer/references/new-service-overview.md#第-8-步服务的独立读取授权devvault-policies)确定实际消费身份。需要 `DEV/vault-policies` 变更时，开发 AI 提 MR，运维审核批准；应用 owner 写入结果与 workload 读取结果分别验收。 |
| 集群外机器身份或私密交付 | 按[集群外机器接入流程](../../delivery/cicd-developer/references/new-service-overview.md#集群外的机器读-vault)，开发 AI 准备消费端、最小权限和绑定变更；运维负责平台侧签发、审批与私密交付。按实际机器和消费方式核验回执。 |
| 平台 provision 或 L1 密钥 | 平台目录交由控制器或平台管理员写入；对于 L1，开发 AI 可准备清单与审批材料，取得对应审批后由运维在核验过的执行端操作。 |

每项仅记录非敏感回执，如 registry/reader MR、审批单、同步状态、写入版本或字段名、ESO 就绪状态、机器交付回执。按[等待、回报与恢复](../../delivery/cicd-developer/references/ops-escalation.md#等待回报与恢复)去重用户待办及运维通知；一个环节待办时继续其他已授权的环节。

## Vault 实例全景

A4x 按 **Ops / Builder** 分域管理 Vault。实例和服务集群会随迁移变化，不以固定实例数量或地区名推断密钥去向；先查目标集群实际采用的 Store 与应用 registry。

### Ops 域 Vault（线上 prod 密钥）

| 区域 | 地址 | 服务集群 | 用途 |
|------|------|---------|------|
| US | `vault-us-new.addx.live` | us-prod, us-prod-gke, us-data | C 端 prod 密钥 |
| EU | `vault-eu.addx.live` | eu-prod | C 端 prod 密钥 |
| CN | `vault-cn.addx.live` | 腾讯云 prod `100014919455` / cn-main；新 tech-service `100052802231` 的 `vault-backend` 也指向此地址 | 按实际路径和 registry 判定密钥域 |

> **生产密钥（L1）不给开发者自助读写**——先走密钥使用审批流，审批通过后由运维写入 Ops Vault。新应用在 gitlab-vault-sync 登记时 `ownerEnvironments` 只写 dev、staging，不写 prod；平台目录 `secret/<env>/<platform>/application/<app>/*` 只有平台管理员能读写。应用通过 K8s ExternalSecret 读取，按[目标集群的 Store 选择规则](../../delivery/cicd-developer/references/new-service-overview.md#第-8-步服务的独立读取授权devvault-policies)确定读取身份。

### Builder 域 Vault（开发者自助）—— 以 registry 和实际实例为准

| 区域 | 公网地址 | 集群内访问（同集群 Pod） | 服务集群 |
|------|---------|---------|---------|
| US | `vault-us.builder.addx.live` | 同集群优先 `http://vault-builder-active.vault-builder.svc.cluster.local:8200` | us-staging 等 Builder 域集群 |
| EU | `vault-eu.builder.addx.live` | 同集群优先 `http://vault-builder-active.vault-builder.svc.cluster.local:8200` | eu-staging 等 Builder 域集群 |
| CN staging | `vault-cn.builder.addx.live`（Builder 中国区实例，开发者登录入口） | 新 staging 的 `vault-backend` 指向 `https://vault-cn-internal.builder.addx.live`；集群内的 `vault-active.vault.svc` 不是应用读写实例 | 腾讯云 `100052802231` / cn-staging；应用 registry 见 `k8s/builder/cn` |
| CN tech-service | `vault-cn.builder.addx.live`（2026-10-19 health / Ingress 已核验） | Builder Store、集群内地址和认证消费链路仍待核验 | 腾讯云 `100052802231` / cn-tech-service 有对应 Ingress；健康检查不证明身份、权限或数据迁移已验收 |

> Builder 域已覆盖 CN/US/EU。`gitlab-vault-sync` 的应用 registry 按域和区域分六个文件 `k8s/<builder|ops>/<us|eu|cn>/apps-registry.yaml`；CN staging 的应用登记在 `k8s/builder/cn`，写入 `vault-cn.builder.addx.live`（`k8s/builder/cn-staging` 目录里没有 registry）。不要自行复制旧 registry 或密钥。

**CN 迁移核对（2026-09-28）**：AWS CN 已弃用；prod = `tencent-100014919455-cn-main`（老账号存量服务）和 `tencent-100052802231-cn-prod`（全新服务、从 AWS 迁入的服务），staging = `tencent-100052802231-cn-staging`，tech-service = `tencent-100052802231-cn-tech-service`。详见 [CN 集群清单](../../infrastructure/k8s-ops/references/cn-tencent-inventory.md)。

| 当前集群 | `vault-backend` Git 声明 | 认证挂载 |
|----------|--------------------------|----------|
| cn-main | `https://vault-cn-internal.addx.live` | 读取本集群 ClusterSecretStore 验证 |
| 新 cn-staging | `https://vault-cn-internal.builder.addx.live` | JWT `jwt-tke-cn-staging-2231`；读取本集群 ClusterSecretStore 验证 |
| 新 cn-tech-service | `https://vault-cn.addx.live` | JWT `jwt-tke-cn-tech-service-2231`，role `external-secrets` |
| 新 cn-prod | `https://vault-cn.addx.live` | JWT `jwt-tke-cn-prod-2231`，role `external-secrets` |

Store 声明来源为 `k8s/clusters/<完整集群名>/cicd/external-secrets-config/cluster-secret-store.yaml`。
CN staging 当前由 sg-devops 上的 gitlab-vault-sync 写入；旧 CN staging ArgoCD 声明作为历史证据保留。
Git 声明不等于认证已可用，写入前核实实际 Store、registry、挂载和路径。

cn-tech-service Builder 入口 `vault-cn.builder.addx.live` 已于 2026-10-19 核验 health HTTP 200、initialized=true、sealed=false，目标 TKE 存在对应 Ingress，见 [准入说明](../../delivery/cicd-developer/references/cn-tencent-migration.md)。
它与上述 Ops `vault-backend` 是两个身份/权限域，不能把 Ops server 改为 Builder。
旧 Builder URL 的存在不证明实例已迁入 TKE，旧 `vault-cn-internal.builder.addx.live` 也不是新集群默认入口。
[已核验入口与能力边界](../../infrastructure/k8s-ops/references/cn-tencent-inventory.md#cn-tech-service-入口已核验2026-10-19)
保留 AWS Builder 历史回执及新 tech-service Ops 的真实声明；执行前须核验 Builder 部署归属、
registry、登录方式和 Store 的完整 auth 合同，未核实就暂停，不自动连接旧 AWS 或切到 Ops。
域名更新不改 Ops 的 `jwt-tke-cn-tech-service-2231`、KV 前缀、role/SA/audience；
Builder mount/issuer/role/audience/SA 尚无新 TKE 证据。SG 同步器的 `jwt-eks-sg-devops`、
旧人员 CLI 的 `jwt-casdoor`（人员登录已改为 OIDC/Authentik）分属其他调用身份，也不能据域名改名统一替换。

KV engine 统一：`secret/` (KV v2)。

> **默认 Vault = 目标应用 registry + 目标集群 SecretStore + 密钥实际权限**。不要仅按 prod/staging/tech 环境名拼接域名；新 CN staging 和 tech-service 的路由见上表。历史应用可保留 Ops Vault 老路径；新应用和自助权限以 `gitlab-vault-sync` registry 为准。

## 密钥分级与操作主体

| 级别 | 定义 | 路径范例 | 所在 Vault | 可操作主体 | 审批 |
|------|------|---------|-----------|-----------|------|
| **L1 生产密钥** | 直接关联 pre、prod 环境的凭证 | `secret/<app>/prod/*`（历史）、业务 prod 路径 | Ops Vault | **仅运维**；开发者无读写。权限自动给的新服务的 `secret/prod/app/<仓库名>/*` 例外：开发经 [vault-auto-sync](references/vault-auto-sync.md) 提交，两级审批后由服务写入，开发仍读不了 | [密钥使用审批流](https://applink.feishu.cn/T95dQpjJsTtK)；vault-auto-sync 的飞书两级审批 |
| **L2a app-owned** | 应用自管的非生产凭证 | `secret/{dev,staging}/app/<app>/*`（`secret/prod/app/<app>/*` 属 L1，按上一行处理；registry 里已有的 prod 登记是存量，不作为新登记的做法） | Ops 或 Builder Vault（看 registry 域） | **应用 owner 自助**（GitLab Maintainer+ → Vault owner group），仅限 dev、staging；权限自动给的新服务是仓库 Developer+ 自动可写 staging | 存量和其他集群首次接入走 `gitlab-vault-sync` registry MR，`ownerEnvironments` 只写 dev、staging；权限自动给的新服务不登记 |
| **L2b platform-provisioned** | 平台批量 provision 的凭证（如 Crossplane RDS、Stripe test key、Sentry DSN） | `secret/{dev,staging,pre,prod}/<platform>/application/<app>/*` | Ops 或 Builder Vault（看 registry 域） | 平台管理员/控制器写入；应用 owner 和 developer 都无读写，服务运行时经 ESO 读取 | 平台管理员（aws-admin、stripe-admin、sentry-admin 等） |
| **L2c 历史应用 staging/dev** | 历史应用的 dev/staging 凭证（仍在 Ops Vault 的老路径） | `secret/<app>/staging-<region>/*`、`secret/<app>/dev/*` | Ops Vault（老路径） | 仅运维直接操作；应用通过 ExternalSecret 间接读 | 无需审批（非 prod） |
| **L3 个人凭证** | 个人账号凭证 | — | — | 禁止入任何 Vault（Git Token、SSH Key、个人 API Token） | — |

**密钥级别判定原则：以密钥实际能访问的最高环境为准。** 不确定时按 L1 处理。

**硬规则：**

- L1 密钥创建/修改须走审批流，由运维操作
- L1 密钥至少每 90 天轮换
- 禁止通过飞书/邮件/口头传输密钥明文
- 开发者不得以"调试"/"临时使用"为由要求 L1 明文

## 认证方式（按使用场景选）

| 场景 | 认证方式 | 备注 |
|------|---------|------|
| 运维操作 Ops Vault | userpass | 用运维个人账号在本机安全页面登录，已授权任务经私密通道注入 Token（见下方说明） |
| 运维操作 Builder Vault | userpass 或 OIDC | 同上；Builder Vault 也可用 OIDC admin role |
| 开发者操作 Builder/Ops app-owned Vault | OIDC（Authentik 公司账号，`vault login -method=oidc`） | 权限来自 gitlab-vault-sync 同步的 Identity Group；登录后按本次授权和精确路径能力核验 |
| CI/CD 同步 | AppRole | role_id/secret_id 在 GitLab CI Variables |
| K8s ESO 读取 | JWT | 以目标 Store 中声明的 ServiceAccount、角色和挂载为准 |

### AI 辅助操作 Vault 的标准方式：本机登录与私密注入

用户在已核验目标实例的本机安全页面完成登录。已明确授权的任务允许 AI 辅助正常 OIDC/OAuth 导航和登录检测，并将浏览器私有会话凭据或 credential provider 的 Token 经私密 stdin／进程内存、加密 SSH stdin 注入 native 消费者；仅当目标主机、接收进程和角色均获准承接该凭据时才跨机注入；远程 Dev 机缺相应生产身份时，把生产动作交给已授权入口。不得要求用户把 Token 发到聊天，不把凭据放入 argv、文件、日志或输出。已有授权涵盖的正常登录步骤不重复申请批准；密码、MFA、验证码仍由用户直接在本机页面输入。未获授权不主动代持个人凭据，不改变用户选择的身份或认证方式。保留官方 Vault CLI/API 与 `X-Vault-Token`，网页辅助与原生访问并存。

**本机登录步骤**：

1. 浏览器打开目标 Vault UI：
   - Ops Vault 示例: `https://vault-us-new.addx.live/ui`、`https://vault-eu.addx.live/ui`、`https://vault-cn.addx.live/ui`
   - US/EU Builder Vault 示例: `https://vault-{us,eu}.builder.addx.live/ui`
   - CN staging：`https://vault-cn.builder.addx.live/ui`（Builder 中国区实例）。
   - CN tech-service Builder：UI 入口为 `https://vault-cn.builder.addx.live/ui`；health / Ingress 已核验，但不代表交互登录已通过。先核实新 TKE 实例、登录方式/回调和权限域；未核实前不发起登录，不将它替换为 Ops `vault-cn.addx.live`。
2. 选认证方式登录：
   - 运维用 userpass（Method → Username）
   - 开发者用 OIDC（Method → OIDC，跳转 `authentik.addx.live` 用公司账号登录，2026-12 起由 Casdoor 切换；CLI 是 `vault login -method=oidc`；如实例要求 Role，使用平台提供的通用 OIDC role，不再手建每 app role）
3. 登录成功后核验目标实例及预期身份；已授权任务由安全浏览器会话或 credential provider 私密注入 native Token。
4. 按下方最小身份与权限检查继续；用户无需在聊天复制任何 Token。缺安全注入能力时保留网页登录结果并说明 native 未覆盖，不要求发送凭据。

**安全规则**：

- Token TTL 取实际认证配置与 lookup 响应，不按认证方式假定固定期限；过期时走正常登录或已有安全凭据刷新流程。
- Token 只经已授权私密注入，**不得在任何输出中回显 Token 明文**；stdin 不回显，消费者只输出允许的字段和脱敏错误类别。
- **UI 的 "Log out" 只退出浏览器 session，不自动 revoke native 认证 Token**。准确记录实际退出响应、临时进程／SSH资源和任务独立 profile 的清理；任务结束清理自己的临时资源，不影响既有会话。Token 撤销仅在对应用户授权或明确生命周期约定下使用官方 `POST /v1/auth/token/revoke-self`，不追加“撤销后请求必须拒绝”的验证。
- **严禁让用户在聊天发送账号密码、MFA、验证码或 Token**；需要用户操作时将安全登录页置前提醒，完成后检测登录继续已授权任务。

### CN staging 登录入口

开发者登录 `https://vault-cn.builder.addx.live/ui`。集群内 ESO 读取同一实例的内网入口
`https://vault-cn-internal.builder.addx.live`。集群里的 `vault-active.vault.svc` 不是应用读写
实例，不需要也不要为登录建立本机转发。登录后没有预期权限时按下文「权限模型」排查 registry。

## Builder Vault 路径规范（开发者必读）

**环境在前，应用在后**——写反最常见的错误。

```
secret/
├── dev/
├── staging/
├── pre/
└── prod/
    ├── app/<app-name>/<key>                     ← dev、staging：app-owner 读写；prod：L1，审批后运维写
    └── <platform>/application/<app-name>/<key>  ← 平台管理员/控制器写，开发者无读写
        例：rds/application/my-app/database、sentry/application/my-app/project
```

**常见错误**：

| ❌ 错误路径 | ✅ 正确路径 |
|-----------|-----------|
| `scm/dev` | `dev/app/scm/<key>` |
| `staging/app/my-app`（没有 key 末段） | `staging/app/my-app/<key>` |
| `secret/my-app-staging-cn` | `staging/app/my-app/<key>` |

**UI 注意**：Vault UI 的 "Path for this secret" 字段**不要带 `secret/data/` 前缀**，UI 内部会自动加。直接从 env 开始写，如 `dev/app/scm/config`。

**新应用 vs 历史应用路径规范不一样**：

| 类型 | 路径规范 | 示例 |
|------|---------|------|
| **新应用**（2026-04+ 规范） | `secret/{env}/app/<app>/<key>` | `secret/dev/app/scm/config` |
| **历史应用**（老路径） | `secret/<app>/<env>/<key>` | `secret/nacos/discovery/staging-us` |

历史应用**不强制迁移**——保持现有路径即可。新建应用必须用新规范，否则 policy 匹配不上。

## 权限模型（开发者问"我为什么 permission denied"时看这里）

先分清是哪一种应用。权限自动给的新服务（US、EU、CN staging，CN、US、EU prod 上用「服务自己的项目」部署的），权限不看登记文件：
Vault 里是组 `auto-<仓库名>-developer`，仓库 Developer 及以上（公司邮箱）可以读、建、改
`secret/data/staging/app/<仓库名>/*`，不能删，平台目录读不了；prod 人自己读写都是 403（预期），只能经 vault-auto-sync 审批后写。被拒时依次核对：部署登记是否已合并
（没合并就没有权限）、是不是仓库的直接或继承成员且角色够、GitLab 邮箱是不是公司邮箱、有没有重新登录、
读写的是不是自己仓库名的目录。写密钥走 [vault-auto-sync](references/vault-auto-sync.md)，它返回 403 时按同样几项核对。都对仍被拒，到 Buzz `devops` 频道。规则见
[新服务：权限自动给](../../delivery/cicd-developer/references/vault-paths/auto-reader.md)。下面说的是登记文件里的应用。

gitlab-vault-sync 自动把 GitLab repo 权限同步成 Vault Identity Group 和 policy：Maintainer+ 是 owner，Developer+ 是 developer。普通 developer 只读 dev/staging；owner 可写登记环境内的 app-owned 路径（新登记只含 dev、staging；prod 属 L1，走审批流由运维写）。

| Policy | 能读 | 能写 |
|--------|------|------|
| `app-{app}-developer` | `secret/data/{dev,staging}/app/{app}/*` | — |
| `app-{app}-owner` | `secret/data/<登记的环境>/app/{app}/*`（registry 的 `ownerEnvironments`；新登记只写 dev、staging，prod 属 L1 不登记给开发者） | 同左 |
| `{platform}-admin` | 该平台所有路径 | 该平台 provision 用 |
| `admin` | 所有 | 所有（含 auth/sys） |

**关键机制**：OIDC 登录时 Vault 依据 Identity Group 绑定的 policy 给权限；group membership 由 gitlab-vault-sync 从 GitLab 权限同步。确认权限时先看是不是权限自动给的新服务（是就按「权限模型」开头那段核对，不查 registry）；不是再查 app 是否已注册到正确的 registry，以及用户是否在 repo 里是 Maintainer+/Developer+。

## 常见踩坑（排障 checklist）

| 症状 | 根因 | 解决 |
|------|------|------|
| 权限自动给的新服务写 `<staging|prod>/app/<仓库名>/` 被拒 | 部署 MR 未合并、角色不够、非公司邮箱或没重新登录 | 按「权限模型」开头那段核对；写密钥用 [vault-auto-sync](references/vault-auto-sync.md) |
| UI 写 KV 报 permission denied，路径看起来对（存量登记应用） | app 未注册、用户不是 repo Maintainer+、或 token 缓存的是旧 policy | 查 registry + GitLab 权限；必要时登出后重新 OIDC 登录 |
| registry 和 GitLab 权限都对但仍 denied | gitlab-vault-sync 尚未 reconcile 或上次失败 | 等待 30 分钟，查对应区域 Job/日志 |
| 路径写成 `{app}/dev/*` 或 `{app}-staging/*` | 层级反了 | 改成 `dev/app/{app}/*` / `staging/app/{app}/*` |
| 路径层级对，但还是 denied | app 未注册到对应域/区域 registry，或用户不是 repo Maintainer+ | 按「场景 C：新应用 owner 接入」走 gitlab-vault-sync MR；或先调整 GitLab 权限 |
| registry MR 合并后 policy/group 没生效 | gitlab-vault-sync 尚未 reconcile 或目标区域 Job 异常 | 等待 30 分钟后查 Job/日志；必要时 dry-run/重跑对应区域同步 |
| 整条 POST 覆盖了已有 key（KV v2 陷阱） | KV v2 每次 POST 创建新版本，整体替换 | 先读取有效版本，按下文使用 CAS 写入 |
| `vault-us-nonprod.addx.live` 连不上 | 2026-04-11 重命名为 `vault-us.builder.addx.live` | 用新域名 |
| 大 payload 传输失败 | argv 长度限制或 shell 转义影响请求体 | 按下文用客户端在进程内存构造 JSON 并发送 |

## 执行流程

### 场景 A：AI 代运维做 Vault CRUD

#### Step A1：安全登录、私密注入与最小核验

按上方本机登录与私密注入方法获得已授权会话。先用官方 `GET /v1/auth/token/lookup-self` 私有处理响应，最小投影仅保留 `display_name`、`policies`、`ttl`、`renewable` 等本任务确需字段，省略 `id`、`accessor`、`entity_id` 及原始 metadata。`display_name` 匹配不等于已证明 OIDC claim 绑定或业务资源权限；结合目标实例的服务端身份契约和确切路径 capabilities/policy 核验，未覆盖处明确标注。身份／权限验收不读取 KV value，也不通过写入测试权限。

用[认证探针](references/saas-access.md#身份权限与生命周期)查询当前 token 在确切路径上的 ACL。通过
`POST /v1/sys/capabilities-self` 提交 `paths`，按本次动作分别检查 `secret/data/<path>` 和涉及的
`secret/metadata/<path>`；列目录检查 metadata 的实际目录路径。查询仅验证能力，不读取值、不写入。
以对应路径返回的能力判定，不以 policy 名推断：读取要求 `read`，新建要求 `create`，更新要求
`update`，列目录要求 `list`，删除要求对应 API 路径的 `delete`。当前身份、授权或 ACL 不满足时，按请求分流处理。

#### Step A2：KV v2 安全读写

以下流程也用于场景 B 中获准由工作站 AI 执行的操作。使用进程内客户端，在内存中构造
`X-Vault-Token` 和 JSON 请求体；输入经已授权私密通道传入，不将 token、KV value 或完整请求体
放在 argv、文件或日志中，不输出原始响应。读取用于本次已批准的消费或变更，报告只保留状态、版本和获准披露的键名等最小回执。例外：[vault-auto-sync](references/vault-auto-sync.md) 的脚本把登录令牌缓存在本机仅本人可读的文件里；值由用户自己放进文件或从 stdin 传入，提交后删掉文件，AI 不读取、不经手。

1. 写前请求 `GET /v1/secret/data/<path>`，验证状态和响应结构。正常读到值和当前版本时，在内存中合并本次指定的字段，保留其余字段。
2. 只有本次获准新建且已确认目标路径从未创建时，才使用空映射合并并令 `cas=0`；通过正确实例、挂载、精确路径和具备 `read` 的 metadata 查询判断缺失。仅 data 404、metadata 已存在（如软删）、拒绝、网络错误或响应无法解析时停止，不能用空映射继续。
3. 用 `POST /v1/secret/data/<path>` 发送 `{"options":{"cas":版本号},"data":合并后的映射}`。更新使用刚读取的版本号。CAS 冲突先重读并检查本次涉及字段是否已被别人改动；发生冲突或执行结果不明时先核对当前状态，不能去掉 CAS 或盲目重放。
4. 写入成功后按返回版本在内存中回读核对，只报告核对结果。列 key 用 metadata 的 LIST；软删和永久删除仅在各自范围已获授权、精确路径能力已核验时执行。

API 路径、响应和版本语义见 [HashiCorp KV v2 API](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2)。

### 场景 B：开发者自助操作 Ops 或 Builder app-owned Vault

权限自动给的新服务，写 `<staging|prod>/app/<仓库名>/` 用 [vault-auto-sync](references/vault-auto-sync.md)；下面的步骤用于读取、排障，以及其他集群、dev 和登记文件里的应用。

1. 按「请求分流与执行身份」核对目标环境、凭据分级、应用仓角色、registry、实例及 OIDC 合同。适用范围是已登记的 dev/staging app-owned 路径；目标域取实际 registry，CN Builder 入口按上表。若 registry 缺失，进入场景 C；仓库权限不足则走仓库授权。无需先登录或试写才发现这些缺口。
2. 确需实际读写或验证当前 Vault 权限时，由用户在已核验的工作站 OIDC 页面完成 SSO/MFA。用户可在 UI 自助；当次授权覆盖的工作站 AI 可按私密注入流程操作。未配置目标实例 OIDC 或无法安全注入时，处理原目标的认证条件，保留可继续的授权准备。
3. 按 Step A1 检查登录主体和本次操作涉及的精确 data/metadata 路径能力。能力满足后再操作；执行 AI 写入用 Step A2。普通 Developer 只有 dev/staging 读取权限。即使当前 ACL 较宽，仍按本次批准和密钥分级执行。
4. 有 registry 且角色正确但 ACL DENY 时，核对目标挂载、路径、同步回执及 token 是否在同步后刷新；按证据定位，不重复登记。平台凭据、L1、workload 或机器身份按请求分流交给对应角色处理。

### 场景 C：为新应用开通 Vault 自助权限

权限自动给的新服务（US、EU、CN staging，CN、US、EU prod）不走本场景，不提登记 MR，见
[新服务：权限自动给](../../delivery/cicd-developer/references/vault-paths/auto-reader.md)。本场景用于其他集群、dev，以及已经在登记文件里的应用。

适用：开发者想自助管理 `{app}` 的 app-owned 密钥，且只读核对发现缺目标 registry 登记；也适用于登录后缺相应 policy 且确认登记缺失的情况。开发 AI 按实际 GitLab 角色和目标域/区域准备登记 MR，运维真人审核合并。

**当前正确入口：`DEV/gitlab-vault-sync` registry，不是 `vault-policies`。** gitlab-vault-sync 每 30 分钟读取 registry，自动：

- 从 GitLab repo 拉 Maintainer+ / Developer+ 用户
- 生成/更新 `app-<name>-owner` 和 `app-<name>-developer` policy
- 生成/更新 Vault Identity Group，并把成员绑定到 policy

**所需输入**：
- 应用名（DNS-safe：小写字母/数字/连字符）
- GitLab repo path（如 `services/user-center`）
- 目标域：`builder` 或 `ops`
- 目标区域：`us` / `eu` / `cn`，多区域就改多个 registry

**registry 路径**：

| 域 | 区域 | 文件 |
|----|------|------|
| Builder | US/EU/CN | `k8s/builder/{us,eu,cn}/apps-registry.yaml` |
| Ops | US/EU/CN | `k8s/ops/{us,eu,cn}/apps-registry.yaml` |

以上为 registry 文件，不等同于 ArgoCD 部署目录。CN staging 当前由 sg-devops 的
gitlab-vault-sync 从 `k8s/builder/cn/apps-registry.yaml` 同步到 `vault-cn.builder.addx.live`，
见[域绑定](../../delivery/cicd-developer/references/vault-paths/domain-binding.md)。
旧 `argocd-apps/tencent-100052802231-cn-staging/gitlab-vault-sync-builder-cn-staging.yaml` 对应的
`gitlab-vault-sync/k8s/builder/cn-staging/kustomization.yaml` 曾通过 `resources: [../cn]` 引用该
registry；这一停用目录用于清理已退役的集群内同步任务。修改前沿当前同步器的 Application/Kustomize
核实 registry 与消费实例，不创建 `cn-staging/apps-registry.yaml`。

**流程**：

```bash
cd ~/Project/A4x/gitlab-vault-sync
git fetch origin main
git checkout -b "feat/register-${APP}-vault"

# 编辑对应 registry，例如 k8s/builder/us/apps-registry.yaml：
# apps:
#   - name: my-new-app
#     repo: services/my-new-app
#     regions: [us]
#     ownerEnvironments: [staging]   # 必须写，只写 dev、staging；不写等于含 prod 的四个环境

# USER_STORY_FILE 是本分支的新文档，覆盖应用、域/区域、授权环境、目标角色和验收。
git add -- "$REGISTRY_FILE" "$USER_STORY_FILE"
git commit -m "feat: register ${APP} vault access"
git push origin "feat/register-${APP}-vault"
```

按 [gitlab-mr](../../delivery/gitlab-mr/SKILL.md) 提 MR，提交前把真实分支和文档路径构造成
可打开的 blob 链接，并写入 MR 描述的「相关文档」：

```markdown
## 相关文档
- User Story文档（必填）：https://gitlab.addx.ai/DEV/gitlab-vault-sync/-/blob/<当前分支>/<已推送的User Story路径>
```

将占位符替换成真实值，核对该文档覆盖本次登记内容。运维审核合并后等待对应区域
gitlab-vault-sync reconcile（约 30 分钟），再刷新用户会话，按 Step A1 重验精确路径能力。

### 场景 C-extra：添加/移除 owner 或 developer

不要改 Vault OIDC role。owner/developer 来自 GitLab repo 权限：

- 写权限 owner：把用户加为 repo Maintainer 或更高
- 读权限 developer：把用户加为 repo Developer 或更高
- 移除权限：从 repo 权限移除或降级，等待下一轮 sync

如果一个应用有多个 repo 共同维护，先确认 `apps-registry.yaml` 是否支持该 app 的期望 repo 模型；不支持时优先扩展 gitlab-vault-sync，而不是手工改 Vault。

### 场景 C-cleanup：废弃应用清理

1. 从对应 `apps-registry.yaml` 删除 app 条目，提 MR。
2. MR 合并后等待 gitlab-vault-sync 清理 orphan group/policy。
3. 密钥删除是独立高风险动作：仅在应用下线确认后，由运维用场景 A 的 token 流程删除 `secret/metadata/{env}/app/{app}`。不要把 registry 清理和密钥永久删除混在一个无确认操作里。

### 场景 D：批量操作

用户可能一次提出多区域、多路径操作。Agent 应：
1. 先按操作、目标和主体拆分，核对请求的授权范围；对已获明确授权的操作直接继续
2. 逐一执行，每个操作报告结果
3. 最后给汇总

## 安全规则

- **本机安全登录与授权私密注入**——可辅助正常 OAuth/OIDC；密码／MFA由用户页面输入，未授权不主动代持个人凭据，禁止聊天发送 Token。
- **禁止回显 token/密码明文**——日志、总结、确认消息都不行
- **禁止打印 KV value**——向用户展示结果只说"写入了哪些 key"
- **禁止把任何凭据写入 skill 文档 / Git 仓库**——包括测试用的密码、token、AppRole id
- **KV v2 写前必读**——按 Step A2 读取并合并，使用 CAS 防止覆盖并发变更
- **路径错误导致 404 ≠ permission denied**——KV v2 必须带 `/data/` 段
- **L1 密钥必须走审批流**——无审批单据拒绝操作

## Examples

### ❌ Bad

**1. 要求用户发送账号密码明文**
```
用户：我想在 Vault 上加个 KV
AI：请提供你的 Vault 用户名和密码。
```
**问题**：个人账号密码不应离开用户的本地环境。正确做法是用户在本机安全页面登录，已授权任务使用私密会话／credential provider 注入，禁止把 Token 发到聊天。

**2. 代替开发者登录 Builder Vault OIDC**
```
开发者：我 Vault 写不进去
AI：把你的飞书账号密码给我，我帮你登录...
```
**问题**：密码应由用户在本机页面输入；个人 Token 仅能在明确授权的任务中经私密通道使用。指导正常 OIDC 登录并检查 registry、GitLab 权限和 Token policies，不通过聊天收集凭据。

**3. 回显 token/密码明文**
```
AI：已收到 token hvs.ABCDEF12345...，开始执行
```
**问题**：token 出现在日志/总结中。应只确认"token 已收到，权限校验通过"，不回显内容。

**4. KV v2 POST 覆盖已有 key**

路径已有多个字段时，只提交单一新增字段且省略当前版本，整个旧映射会被覆盖。按 Step A2 先读取，再合并并附上 CAS。

**5. 新应用用老路径格式**

新应用误用 `secret/<app>/<env>/<key>` 会与 owner policy 的路径范围错位，应使用
`secret/<env>/app/<app>/<key>`。历史应用可沿用已有路径。

### ✅ Good

**1. 本机安全登录后私密注入 Token**
```
用户：帮我在 CN staging Builder Vault 上加个 KV 到 staging/app/my-app/config
AI：先看 my-app 是不是权限自动给的新服务（「服务自己的项目」部署）：是就请用户把键值
    放进 JSON 文件，用 scripts/vault_auto_sync.py submit --instance staging-cn 写入，立刻生效。
    不是，再核验应用 registry、100052802231/cn-staging 的 vault-backend 和目标实例权限。
    登录入口是 https://vault-cn.builder.addx.live/ui。
    需要时请在工作站完成 SSO/MFA。使用本次获准身份核对精确路径能力，
    再按场景 B 和 Step A2 安全写入，回报键名、版本及回读结果。
```

**2. 引导开发者自助排障（场景 B）**
```
开发者：我在 Vault 上创建 staging/app/scm/config 报 permission denied
AI：先看 scm 是不是权限自动给的新服务（「服务自己的项目」部署）：是就按「权限模型」
    开头那段核对部署 MR、角色、邮箱和重新登录，不提登记 MR。
    不是，再确认 Vault 实例、目标域与 GitLab 有效角色，核对 registry；
    Maintainer+ 且缺登记时由开发 AI 提登记 MR，请运维审核。
    已登记时查同步与 token，并重验实际 data/metadata 路径能力。
```

**3. KV v2 安全写入（Step A2）**
```
应用 owner 已授权更新 staging 配置。已回读当前版本 7，在内存合并本次字段并用 cas=7 写入。
记录版本 8 和字段校验结果。若收到 CAS 冲突，先重读判断字段是否已变，再决定下一步。
```

**4. 为新应用开通 owner（场景 C）**
```
用户：给 alice@a4x.io 开 my-app 应用的 Builder Vault 写权限
AI：先看 my-app 是不是权限自动给的新服务：是就不用开，把 alice 加为仓库 Developer
    及以上即可自动获得 staging/app/my-app/ 的读写。不是，按场景 C 流程走：
    1. 确认 my-app 的 GitLab repo 和目标域/区域
    2. 在 gitlab-vault-sync 的 k8s/<domain>/<region>/apps-registry.yaml 注册 app
    3. 提包含本分支 User Story 链接的 MR，由运维审核合并并等待 reconcile
    4. 确认 alice 的 Maintainer+ 角色，刷新登录后核验精确路径能力
```

## 豁免

| 场景 | 条件 |
|------|------|
| 非标准 Vault 实例 | 用户提供了不在上述列表中的 Vault 地址 |
| 非 userpass/OIDC 认证 | 用户要求使用 AppRole 或其他方式直接认证 |

豁免方式：`/override skill=vault-kv-manager reason="..."`

## 相关 Skill / 资源

- `cicd-developer`：应用部署侧的 Vault 路径规范、ExternalSecret 配置
- `gitlab-vault-sync` 仓库：app owner/developer 自助权限注册与自动同步（`gitlab.addx.ai/DEV/gitlab-vault-sync`）
- `vault-policies` 仓库：平台/系统级 Policy SSOT + CI sync 配置（`gitlab.addx.ai/DEV/vault-policies`）

## 平台服务协作

- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
