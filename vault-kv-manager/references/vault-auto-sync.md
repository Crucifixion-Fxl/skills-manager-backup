# 写新服务的应用密钥：走 vault-auto-sync

权限自动给的新服务（[新服务：权限自动给](../../../delivery/cicd-developer/references/vault-paths/auto-reader.md)，
US、EU、CN staging 和 CN、US、EU prod），业务密钥一律用这个入口写进 `<staging|prod>/app/<仓库名>/`。
服务是 `DEV/vault-auto-sync`，地址 `https://vault-auto-sync.addx.live`，只对办公网开放，不在公司网络时连接超时。

| `--instance` | 登录哪个 Vault | 写到哪里（KV v2） | 审批 |
|---|---|---|---|
| `staging-us` | `https://vault-us.builder.addx.live` | 同一个 Vault 的 `secret/staging/app/<仓库名>/<密钥名>` | 不审批，立刻写入 |
| `staging-eu` | `https://vault-eu.builder.addx.live` | 同上 | 不审批，立刻写入 |
| `staging-cn` | `https://vault-cn.builder.addx.live` | 同上 | 不审批，立刻写入 |
| `prod-us` | `https://vault-us.builder.addx.live` | `https://vault-us-new.addx.live` 的 `secret/prod/app/<仓库名>/<密钥名>` | 飞书两级 |
| `prod-eu` | `https://vault-eu.builder.addx.live` | `https://vault-eu.addx.live` 的同一路径 | 飞书两级 |
| `prod-cn` | `https://vault-cn.builder.addx.live` | `https://vault-cn.addx.live` 的同一路径 | 飞书两级 |

prod 的审批：提交后飞书先发给仓库 Maintainer，再发给 SRE（rji、qlv、zding 之一），两级不能是同一个人。
两级都批准后不到 1 分钟写入。

pre、其他集群（US GKE、Linode 等）和老服务不走这里，仍按 [SKILL.md](../SKILL.md) 的请求分流
（登记 MR、授权 MR、交运维写生产密钥）。

## 谁能用

仓库里 Developer 及以上、用公司邮箱的成员；prod 还要求提交人在飞书里能找到（审批要发给他）。
服务只用你的登录令牌确认「你是谁、是不是这个仓库的成员」（令牌的身份策略里有 `auto-<仓库名>-developer`，
由 GitLab 成员关系自动同步），写入用服务自己的身份。刚加入仓库的成员等同步（一两分钟，最慢 30 分钟）后重新登录。

人能做的只有这些：

| | staging | prod |
|---|---|---|
| 写（经本入口） | 立刻写入 | 两级审批后写入 |
| 自己登录 Vault 读、写 | 能（`staging/app/<仓库名>/`，不能删） | 不能，403 是预期；只有服务的读取身份能读 |

## 怎么用

脚本在本 skill 的 `scripts/vault_auto_sync.py`，只用 Python 标准库。下面的 `<脚本>` 换成它的绝对路径。

1. 用户自己把要写的键和值放进一个 JSON 文件，值都是字符串，例如 `{"DB_PASSWORD": "…", "API_KEY": "…"}`。
   AI 不把值写进命令行、聊天或日志；也可以用 `--values-file -` 从 stdin 读。
2. 提交：

   ```bash
   python3 <脚本> submit --instance staging-cn --repository order-sync \
       --reason "接入支付回调" --values-file /绝对路径/values.json
   ```

   staging 返回 `written` 即已写入。prod 返回 `pending`（退出码 2），等两级审批；
   加 `--wait 600` 会一直等到有结果，或之后用 `python3 <脚本> status --instance prod-cn --id <单号> --wait 600` 查。
3. 提交后删掉那个 JSON 文件。

- `--repository` 是仓库名（转小写、非字母数字换 `-`，和 namespace `<staging|prod>-<仓库名>`、Vault 目录同名），不是完整路径。
- `--secret` 是目录下的哪一份，默认 `config`：cicd-developer 的 new-service 生成的 ExternalSecret 读 `<staging|prod>/app/<仓库名>/config`。
  ExternalSecret 的 `remoteRef.key` 末段和这里不一致时，服务读不到。
- 合并写：只改文件里列出的键，其他键保留；不能删键，也不会读出已有的值。要删键到 Buzz `devops` 频道。
- 网络失败重试时带上第一次打印的 `--request-id`，同一个 request_id 不会重复写。

## 写入之后多久生效

新服务的 ExternalSecret 每 5 分钟（`refreshInterval: 5m`）读一次 Vault。

- **首次部署**：Pod 一直在等这个 Secret（`CreateContainerConfigError`），Secret 出现后自己起来，不用找人。
  CN prod 实测：写入后约 1 分钟 Pod Ready。
- **改已有的密钥**：密钥以环境变量注入，Secret 更新了，跑着的 Pod 还是旧值，要重启才生效（staging、prod、
  老服务都一样）。两种办法：往部署分支推一个新提交重新部署；或到 Buzz `devops` 频道请运维重启。
  开发用 SSO 只能看 Argo CD，没有重启权限。

## 登录

不用手工登录。脚本第一次运行时打开浏览器，用户用公司账号点一次登录（Vault 人员登录 2026-12 起走 Authentik，`authentik.addx.live`）；令牌缓存在本机
`~/.config/vault-auto-sync/`（仅本人可读），快到期自动续期，令牌有效期 8 小时，过期才需要再点一次。
每个区域的 Builder Vault 各登录一次；同一区域的 staging 和 prod 登录的是同一个 Builder Vault。

- 机器上没有浏览器（远程开发机），或本机 8250 端口被占用：加 `--paste`（端口被占时脚本也会自动改用这种方式）。
  脚本打印登录地址，用户在自己电脑的浏览器里用飞书登录，浏览器最后会跳到
  `http://localhost:8250/oidc/callback?code=...&state=...`，页面打不开是正常的，把地址栏里的完整地址粘贴回终端。
- 粘贴模式要在登录完成后 **1 分钟内** 把地址粘贴回来（Authentik 的登录码只有 1 分钟有效），过期了重新运行命令即可。
- 粘贴模式要在用户自己的终端里运行：在 AI 工具里代跑（例如 Claude Code 的 `!` 命令）读不到粘贴的内容，会直接报
  `that address has no code and state`。可以先在自己的终端里跑 `login`，之后 AI 再跑 `submit` 就不用再登录（令牌已缓存）。
- 只想先登录：`python3 <脚本> login --instance staging-cn`。

## 返回和报错

脚本退出码：0 已写入（返回里 `state` 是 `written`）；2 没写入（prod 等审批时是 `pending`），按返回里的 `state` 和 `note` 处理，到 `devops` 频道时带上；1 出错（原因在标准错误里，常见的见下表）。

| HTTP | 含义 | 怎么办 |
|---|---|---|
| 401 | 登录失效 | 重新 `login` |
| 403 | 不是这个仓库的成员，或仓库没被自动收录 | 确认 GitLab 角色是 Developer 及以上、用公司邮箱；刚加入等同步后重新登录。仍 403 时按 [auto-reader「用不了的情况」](../../../delivery/cicd-developer/references/vault-paths/auto-reader.md#用不了的情况) 到 `devops` 频道 |
| 409 | 这个 request_id 已用于另一份内容 | 去掉 `--request-id` 重新提交 |
| 502 | 服务暂时不可用 | 用同一个 `--request-id` 重试 |

## 不走这里的

- 读 staging 密钥：用自己的 staging Vault 登录直接读（见 SKILL.md 场景 B）。prod 的人读不了。
- 直接登录 staging Vault 写 `staging/app/<仓库名>/`：原权限保留，能用；但新的说明和自动化一律引导走本入口。
- 平台目录（`<staging|prod>/<rds|redis|sentry|kafka|aurora>/application/...`）：人读写不了，由平台申请生成。
