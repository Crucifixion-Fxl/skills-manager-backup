---
name: harbor
description: 通过 Harbor API 管理镜像仓库项目和 Robot Account。为指定项目创建专属推拉镜像的机器人账号，获取凭证用于 CI/CD Pipeline。
---

# harbor

通过 Harbor REST API 管理公司内部 Harbor 镜像仓库。核心场景：为**业务/CI 项目仓库**创建项目级 Robot Account，获取推拉镜像的凭证。开源/基础镜像同步到各集群 `base/` 项目时优先走 `base-images`，不要手工在每个 cluster Harbor 创建账号或推镜像。

**适用场景：**

- 为新服务申请 Harbor 项目路径的 Robot Account（CI/CD 推拉镜像）
- 查看项目下已有的 Robot Account
- 查看项目的镜像仓库和 Tag 列表
- 创建新的 Harbor 项目

## Harbor 实例

| 类型 | 示例域名 | 说明 |
|------|----------|------|
| SG 源 Harbor | `harbor-12571-sg-devops.addx.live` | base/internal image fanout 源头；provider/sentry-onboard 等平台镜像先推这里 |
| 每集群 Harbor | `harbor-00249-us-tech.addx.live`、`harbor-39070-us-staging.addx.live`、`harbor-02231-cn-staging.addx.live`、`harbor-a4xp-us-prod.addx.live` | 当前主路径。具体列表以 `DEV/base-images/.gitlab-ci.yml` 和 `k8s/clusters/*/harbor*/values*` 为准 |
| 历史共享 Harbor | `harbor-us-internal.addx.live`、`registry-harbor-cn.addx.live`、`registry-harbor-sg.addx.live` | 兼容旧镜像和旧 pull secret，不要作为新项目默认目标 |
| CN Prod TKE（老账号 cn-main） | `harbor-cn.addx.live` | `tencent-100014919455-cn-main` |
| CN Prod TKE（新账号 cn-prod，`cn-tke-prod`） | `harbor-02231-cn-prod.addx.live`；受限公网 `harbor-02231-cn-prod-pub.addx.live` | `tencent-100052802231-cn-prod`；入口事实以 [clusters.yaml](../cicd-developer/references/data/clusters.yaml) 为准 |
| CN Staging TKE 内网 | `harbor-02231-cn-staging.addx.live` | `tencent-100052802231-cn-staging`；集群内镜像引用的默认入口 |
| CN Staging TKE 受限公网 | `harbor-02231-cn-staging-pub.addx.live` | 同一 Harbor 的外部入口；SG 镜像同步、获准来源的外部 API / 推拉访问 |
| CN Tech Service TKE 内网（2026-10-19 已核验） | `harbor-02231-cn-tech-service.addx.live` | `tencent-100052802231-cn-tech-service`；已核验的集群默认入口 |
| CN Tech Service TKE 受限公网（2026-10-19 已核验） | `harbor-02231-cn-tech-service-pub.addx.live` | 同一 Harbor 的受限外部/API 入口 |

CN 当前全部在腾讯云；`harbor-74192-cn-prod` / `harbor-80144-cn-staging` / `harbor-80144-cn-dev` 属于已弃用 AWS CN 集群的历史地址，不能作为新增项目目标；旧腾讯 staging 集群 `cls-i860hdh9` 上的 Harbor 已无流量，同样不可使用。从 TKE runner 也无法推送到 `harbor-80144-cn-staging`。实际 registry 与 pull secret 从目标 Application、Image Updater 和 Harbor values 核对，见 [CN 腾讯云环境事实与核验入口](../../infrastructure/k8s-ops/references/cn-tencent-inventory.md)。

> **注意：** 部分域名为内网域名，需确保网络可达（VPN、集群内、或对应网络环境）。

### CN staging 内网与公网的选择

用户于 2026-09-28 确认上述双入口，账号为 `100052802231`；域名中的 `02231` 保留前导零。
它们访问同一 Harbor，不是两个独立镜像仓库。集群内默认使用内网域名；SG 等外部同步端使用
受限公网 `-pub` 域名。内网不可达时先核对调用方网络，不静默将部署镜像改成公网地址。

- 私网域名仅在目标 VPC 的 PrivateDNS 中解析；办公室/VPN 客户端也须实际具备对应 DNS、
  路由和访问权限，不能仅凭已连接 VPN 推断可达。公网入口仍受来源限制并要求认证。
- canonical token realm / Harbor `externalURL` 为
  `https://harbor-02231-cn-staging-pub.addx.live`，token 路径为 `/service/token`。
  该公网域名在目标 VPC 内也解析到内网 CLB，在 VPC 外使用受限公网入口。
  私网拉取须同时验证 registry 和认证请求的解析、TLS 与连通性，不能机械把 `externalURL` 改为内网域名。
- 新私网镜像引用需要 Docker / Kubernetes pull secret 中该**精确主机名**的 `auths` 条目；
  同一有效 robot 可以复用，但登录公网域名不等于已经为私网域名配置凭据。
  操作前核对实际 runner 的 `HARBOR_REGISTRY`、Image Updater、镜像引用与 secret 的主机名。
- `harbor-cn-staging.addx.live` 是**同一 Harbor 实例**的兼容入口（VPC 内同样解析到 `172.17.2.3`，token realm 同为 `-pub`），不作为新项目默认地址。截至 2026-10-05 它仍是 runner `HARBOR_REGISTRY`、Image Updater registry 和绝大多数运行中镜像的实际域名；现有应用镜像引用、runner 环境变量与 auth aliases 未因新增域名而自动迁移，不能批量替换或删除兼容项。

依据：[私网部署与认证验收回执](https://gitlab.addx.ai/DEV/k8s/-/blob/ce9e51334789c5accac3cb580e44cbb1685214c5/clusters/tencent-100052802231-cn-staging/harbor/private-entry/README.md)。
这是固定版本的运维回执；后续执行仍须核对当前声明与实际调用方，不把回执当成本轮在线复测。

### CN tech-service 双入口（2026-10-19 已核验）

账号 `100052802231`、北京 TKE `cls-o0gwzdpz`；完整
[准入说明](../cicd-developer/references/cn-tencent-migration.md)记录 live 来源与限制。

- 集群默认私网 registry 为 `harbor-02231-cn-tech-service.addx.live` → `10.2.0.6`；
  获准的外部 API / 推拉使用 `harbor-02231-cn-tech-service-pub.addx.live` → `62.234.5.152`。
  本轮在目标 TKE 中 `-pub` 也解析公网，不具有 staging 的 split DNS 合同。
- 两入口 HTTPS `/v2/` 均返回 401 Bearer challenge，TLS 校验通过；realm **随请求 host**
  返回同域 `/service/token`，core `EXT_ENDPOINT` 为私网域。不能强制改成 staging 的 token realm。
- Runner 4942 已使用私网 `HARBOR_REGISTRY`，manager/helper/实际作业镜像已运行；
  私网 hostname 的 auth key 存在，`-pub` auth key 尚未配置到该 Runner pull secret。
  对新增公网消费者、业务 push 路径和 Image Updater 仍逐项核验，不批量迁移既有消费者。
- 使用现有 Runner 凭据核验 token HTTP 200；ResourceSpace 原要求的 Ubuntu digest 在
  `base/ubuntu` 路径返回 404。该精确镜像尚未通过，不能以平台入口可达替代它的镜像门禁。
- 本机对私网 registry 超时不代表目标 TKE 不可用；不要因此将部署默认值切成公网。
  本回执没有重新验收全部 fanout/replication、业务 push 权限或最终应用拉取。

## 统一 CLI 登录

无已配置的合法凭据且需要本人/Agent 访问时，先读 [CLI 登录与原凭据消费](references/cli-sso.md)，调用已发行 `saas-access`；AI 处理安装、当前 profile、应用目录、SSO 和身份核验，员工只完成必要的本人授权。原有凭据/命令优先级和业务门禁保留，失败不静默换身份。

## 认证

按用途选身份，不默认要求管理员账号：

- **只读查项目 / 仓库 / tag / digest**：先用该项目已有的项目 robot（pull 权限，凭据由批准机制注入，如
  CI 变量或 Vault），或在 Harbor 网页登录后到项目 → 仓库 → Artifacts 查看。Harbor 网页的 SSO
  模式按实例核验：OIDC 可走上文 CLI Cookie 入口，LDAP 不套用；没有可用只读身份时，按下一条申请只读 robot，不向用户索要管理员密码。
- **创建 Robot / 项目、删除 Robot 等管理操作**：需要 Harbor 管理员，开发者不持有。经 cicd-developer 的
  [Ops escalation](../cicd-developer/references/ops-escalation.md) 建 Ops Todo，写明 Harbor 实例、项目、Robot 名、权限（pull / push+pull）、有效期和凭据写入位置
  （Vault 路径或 GitLab CI 变量名），由运维执行下面的 Step 3–4。

API 使用 Basic Auth，凭据通过环境变量私密注入（不在聊天、命令参数或日志里出现）：

```bash
# 只读：项目 robot；管理操作：已授权的管理员会话
export HARBOR_USERNAME="<robot-or-admin-name>"
export HARBOR_PASSWORD  # 由批准机制注入
```

## 执行流程

### Step 1: 确认目标 Harbor 实例

根据用户需求确认使用哪个 Harbor 实例：

| 用户描述 | 目标实例 |
|----------|----------|
| base 镜像 / provider / sentry-onboard 扇出 | 不手工创建 Robot，走 `DEV/base-images` |
| 某个集群内项目需要 Robot | 使用该集群 Harbor，如 `harbor-00249-us-tech.addx.live` |
| 历史 US/EU 项目仍在共享 Harbor | `harbor-us-internal.addx.live` |
| 历史 CN AWS 项目 | `registry-harbor-cn.addx.live`（只读追溯；CN dev/staging 新 Robot 一律建在 CN staging TKE） |
| CN prod TKE 项目（100014919455 / cn-main） | `harbor-cn.addx.live` |
| CN prod TKE 项目（100052802231 / cn-prod） | `harbor-02231-cn-prod.addx.live` |
| CN staging TKE 项目（100052802231，集群内） | `harbor-02231-cn-staging.addx.live` |
| CN staging TKE 外部 API / 推拉（获准来源） | `harbor-02231-cn-staging-pub.addx.live` |
| CN tech-service TKE 集群内项目 | `harbor-02231-cn-tech-service.addx.live` |
| CN tech-service TKE 外部 API / 推拉 | `harbor-02231-cn-tech-service-pub.addx.live` |

设置基础 URL：

```bash
HARBOR_HOST="harbor-00249-us-tech.addx.live"  # 根据实际情况替换
HARBOR_URL="https://${HARBOR_HOST}/api/v2.0"

# 所有 API 调用统一走 harbor_curl：认证经 stdin 传给 curl（printf 是 shell 内建命令），密码不进入任何进程的 argv；
# 不加 -k：证书校验失败时先用 --cacert 补受信 CA，不要关闭校验后发送凭据。
# 函数内先按 curl 配置文件规则转义 \ 和 "（bash 参数展开，不起子进程），拒绝含换行的凭据；其他字符原样传递。
harbor_curl() {
  local u="${HARBOR_USERNAME//\\/\\\\}" p="${HARBOR_PASSWORD//\\/\\\\}"
  u="${u//\"/\\\"}"; p="${p//\"/\\\"}"
  case "$u$p" in *$'\n'*|*$'\r'*) echo "harbor_curl: 用户名/密码含换行，拒绝发送" >&2; return 2;; esac
  printf 'user = "%s:%s"\n' "$u" "$p" | curl -sS --config - "$@"
}
```

### Step 2: 验证连接和权限

```bash
harbor_curl \
  "${HARBOR_URL}/systeminfo" | python3 -m json.tool
```

期望返回 Harbor 版本信息。如果失败，检查网络连通性和凭证。

### Step 3: 确认或创建项目

#### 查看项目是否存在

```bash
harbor_curl \
  "${HARBOR_URL}/projects?name=<project-name>" | python3 -m json.tool
```

#### 如果项目不存在，创建项目

```bash
harbor_curl \
  -X POST "${HARBOR_URL}/projects" \
  -H "Content-Type: application/json" \
  -d '{
    "project_name": "<project-name>",
    "metadata": {
      "public": "false"
    },
    "storage_limit": -1
  }'
```

- `public: false` — 私有项目，需认证才能拉取
- `storage_limit: -1` — 不限制存储

### Step 4: 创建 Robot Account

为项目创建专属 Robot Account，用于 CI/CD 推拉镜像。

响应体含一次性 `secret`：写入仅当前用户可读的临时文件，终端只打印不含密钥的字段，Step 5 写入后删除该文件。

```bash
ROBOT_RESP="$(umask 077 && mktemp)"
harbor_curl -o "$ROBOT_RESP" -w '%{http_code}\n' \
  -X POST "${HARBOR_URL}/robots" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "<robot-name>",
    "description": "<用途描述，如: CI/CD pipeline for service-xxx>",
    "duration": 90,
    "level": "project",
    "permissions": [
      {
        "kind": "project",
        "namespace": "<project-name>",
        "access": [
          {"resource": "repository", "action": "push"},
          {"resource": "repository", "action": "pull"},
          {"resource": "tag", "action": "create"}
        ]
      }
    ]
  }'
# 只打印非敏感字段；HTTP 非 201 时打印错误信息（错误响应不含 secret）
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); print({k: r.get(k) for k in ("id","name","expires_at","errors")})' "$ROBOT_RESP"
```

**参数说明：**

| 参数 | 说明 | 建议值 |
|------|------|--------|
| `name` | Robot 名称，最终账号为 `robot$<project-name>+<name>` | 用服务名，如 `ci-deployer` |
| `duration` | 有效期（天），`-1` 为永不过期 | 有限值，如 `90`；不要用 `-1`，到期前按同一流程续期 |
| `level` | 作用范围 | `project` |
| `permissions.access` | 权限列表 | push + pull + tag create（push 必须搭配 pull，因为推镜像时需要 HEAD 检查 manifest） |

**成功响应示例：**

```json
{
  "id": 42,
  "name": "robot$my-project+ci-deployer",
  "secret": "xxxxxxxxxxxxxxxxxxxx",
  "creation_time": "2026-03-05T10:00:00.000Z",
  "expires_at": 1780653600
}
```

> **重要：`secret` 只在创建时返回一次**，后续无法再次查看。创建响应直接写入 Vault 或 CI 变量（见 Step 5），不在终端、聊天或日志中回显。

### Step 5: 写入凭据并回报路径

把 Robot 密钥直接写入约定位置（应用 Vault 路径，按 [vault-kv-manager](../../security/vault-kv-manager/SKILL.md)；
或 GitLab 项目 CI 变量，设为 masked + protected），**不要把密钥打印到终端、聊天或日志**。
从 `$ROBOT_RESP` 读取 `secret` 后直接交给写入命令（经 stdin 或文件，不放进命令行参数），写入并回读确认后执行 `rm -f "$ROBOT_RESP"`。
写入后只回报以下信息，**必须包含 HARBOR_REGISTRY**。只有用户明确需要公网/hosts 兜底时，才额外确认并输出对应 IP；不要从旧文档猜 IP。

```
HARBOR_REGISTRY:  <HARBOR_HOST>
项目路径:         <HARBOR_HOST>/<project-name>/<image-name>:<tag>
Robot 账号:       robot$<project-name>+<robot-name>
凭据位置:         <Vault 路径 / CI 变量名>（不含值）
过期时间:         <expires_at>

Docker 登录命令（密钥从变量读入，不写进命令行）:
  printf '%s' "$HARBOR_ROBOT_SECRET" | docker login <HARBOR_HOST> -u 'robot$<project-name>+<robot-name>' --password-stdin

镜像推送示例:
  docker tag <local-image> <HARBOR_HOST>/<project-name>/<image-name>:<tag>
  docker push <HARBOR_HOST>/<project-name>/<image-name>:<tag>
```

> 不要为了“方便”把 Harbor 暴露面或 DNS 写法临时改公网；网络不可达时先确认 runner/集群网络和现有 Harbor ingress/DNS。

### Step 6 (可选): 验证凭证

```bash
# 复用 Step 1 的 harbor_curl（转义、stdin 传凭据、不加 -k），只在本次调用临时换成 Robot 身份
HARBOR_USERNAME='robot$<project-name>+<robot-name>' HARBOR_PASSWORD="$HARBOR_ROBOT_SECRET" \
  harbor_curl "${HARBOR_URL}/projects/<project-name>/repositories" | python3 -m json.tool
```

## 其他常用操作

### 查看项目下的 Robot Account 列表

```bash
harbor_curl \
  "${HARBOR_URL}/projects/<project-name>/robots" | python3 -c "
import sys,json
for r in json.load(sys.stdin):
    print(f'{r[\"name\"]:40s} expires={r.get(\"expires_at\",\"N/A\")}  disabled={r.get(\"disable\",False)}')
"
```

### 查看项目的镜像仓库

```bash
harbor_curl \
  "${HARBOR_URL}/projects/<project-name>/repositories?page_size=50" | python3 -c "
import sys,json
for r in json.load(sys.stdin):
    print(r['name'])
"
```

### 查看镜像 Tag 列表

```bash
harbor_curl \
  "${HARBOR_URL}/projects/<project-name>/repositories/<repo-name>/artifacts?page_size=20" | python3 -c "
import sys,json
for a in json.load(sys.stdin):
    tags = ','.join(t['name'] for t in a.get('tags') or [])
    print(f'{tags:40s} size={a[\"size\"]/(1024*1024):.1f}MB  push_time={a[\"push_time\"][:19]}')
"
```

### 删除 Robot Account

```bash
harbor_curl \
  -X DELETE "${HARBOR_URL}/robots/<robot-id>"
```

## 安全规则

1. **Robot Account 的 secret 只在创建时返回一次**，必须立即写入 Vault 或 CI 变量，只回报存放路径，不回显密钥
2. **使用 project 级别 Robot Account**，不要创建 system 级别（权限过大）
3. **凭证不能硬编码到代码中**，应存入 Vault 或 CI/CD 变量
4. **私有项目**：默认创建 private 项目，除非用户明确要求 public
5. **命名规范**：Robot 名称应体现用途，如 `ci-deployer`、`image-puller`
6. **CI/CD 用途的 Robot Account 必须同时给 push + pull 权限** — 推镜像时 Docker/Kaniko 需要先 HEAD 检查 manifest 是否已存在（属于 pull 操作），缺少 pull 权限会导致 401 Unauthorized。仅当用户明确只需要拉取时才只给 pull 权限

## 示例

### Bad

#### 1. 创建 system 级别 Robot Account

```
level: "system"  # 权限过大，可以访问所有项目
```

**问题**：system 级别 Robot 可以操作所有项目，违反最小权限原则。

#### 2. CI/CD 推镜像账号缺少 pull 权限

```json
"access": [
  {"resource": "repository", "action": "push"},
  {"resource": "tag", "action": "create"}
]
```

**问题**：推镜像时 Docker/Kaniko 需要先 HEAD 检查 manifest（属于 pull 操作），缺少 pull 权限会导致 `401 Unauthorized`。CI/CD push 账号必须同时具备 push + pull。

#### 3. 把 secret 打印到聊天，或忘记写入

```
创建完 Robot Account 后把 secret 贴进聊天 / 日志，或没写入 Vault / CI 变量就继续下一步
```

**问题**：贴出的密钥进入聊天和日志；secret 只返回一次，没写入就只能删除重建。

### Good

#### 1. 为新服务创建完整凭证

```
用户：帮我在 US Harbor 上为 payment-service 创建推镜像的账号

AI（有已授权管理员会话时；否则按“认证”一节建 Ops Todo）：
1. 确认目标是历史共享 Harbor 还是当前集群 Harbor（例如 harbor-00249-us-tech.addx.live）
2. 检查 payment-service 项目是否存在（不存在则创建）
3. 创建 Robot Account: robot$payment-service+ci-deployer
4. 立即把密钥写入约定的 Vault 路径或 CI 变量（有效期为有限值）
5. 回报账号、凭据位置、过期时间、`--password-stdin` 登录命令和推送示例，不回显密钥
```

#### 2. 为已有项目添加只读拉取账号

```
用户：我需要一个只能拉取 common-libs 镜像的账号

AI：
1. 创建 Robot Account，access 只配置 pull（不含 push）
2. 写入 Vault / CI 变量，回报位置并说明此账号只有拉取权限
```

## 平台服务协作

- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
