# ArgoCD Fleet Scanner 实例与认证

唯一 owner：`argocd-fleet-scan`（2026-11-20 原 `argocd-fleet-scanner` skill 并入）。事实来源：`https://gitlab.addx.ai/DEV/argocd-fleet-scanner` commit `30d540a23f250cb773e2205cbf187b14e286f726`（2026-11-07 只读），扫描目标按 2026-11-20 的 main `832ecc4` 更新；同日 `/healthz` 返回 `ok`。未登录、未读凭据、未调用业务接口；部署版本由 ArgoCD Image Updater 跟踪 Harbor 最新构建，实际运行版本未核实。

## 入口与网络

- UI：`https://argocd-fleet.addx.live`（`CASDOOR_REDIRECT_URL`、`DASHBOARD_PUBLIC_URL` 都用它）。旧域名 `fleet-scanner.addx.live` 仍在 `k8s/base/ingress.yaml`，会话 Cookie 只在主域名上设置，统一用主域名。
- 部署：sg-devops 集群（`aws-125710977284-sg-devops`），namespace `argocd-fleet-scanner`。ALB 为 internet-facing，但挂办公网安全组 `sg-0db0926ae86d282d3`，只能从办公网 / VPN 访问。
- scanner 访问各集群 ArgoCD 时走 NAT EIP `54.254.176.41`，各 ArgoCD 入口白名单需包含它。

## 登录方式

- 由 Go 服务自己做 OAuth 2.0 Authorization Code 流程（`internal/auth`），IdP 是 Casdoor，Casdoor 上游是飞书。不是 ALB OIDC。
- 未登录访问受保护路径会跳到 `/oauth2/login`，Casdoor 登录后回到 `/oauth2/callback`，服务从 Casdoor `/api/userinfo` 取邮箱，写入 HMAC 签名的会话 Cookie `fleet-scanner-session`，有效期 7 天。
- 只拿得到邮箱、拿不到用户组，所以只读页面不按组授权；改设置按邮箱名单 `RSI_ADMIN_EMAILS`（当前 `qlv@a4x.io`）授权。
- 没有个人 API token。AI 不要提取浏览器 Cookie 来调接口；需要结构化结果用本 skill 的[本地兜底扫描](../SKILL.md)。

## 路径（`cmd/scanner/main.go`）

| 路径 | 方法 | 鉴权 | 用途 |
|------|------|------|------|
| `/healthz` | GET | 无 | 健康检查（最近一次扫描是否超过 3 倍间隔） |
| `/` | GET | SSO 会话 | HTML 报告，按 `Accept-Language` 选语言 |
| `/api/scan-meta.json` | GET | SSO 会话 | 最近一次扫描开始和渲染时间 |
| `/api/history.json` | GET | SSO 会话 | 趋势数据，参数 `range`（转发给 RSI） |
| `/api/events.json` | GET | SSO 会话 | 异常事件，参数 `from,to,type,cluster,sev,q,page,size`（转发给 RSI） |
| `/api/settings.json` | GET | SSO 会话 | 读 RSI 每天开 MR 上限 |
| `/api/settings.json` | POST | SSO 会话 + 邮箱在 `RSI_ADMIN_EMAILS` + 同源 JSON | **写**：改上限（0–20，0 表示暂停） |
| `/oauth2/login`、`/oauth2/callback` | GET | 无 | 登录流程 |

RSI（根因诊断）是同 namespace 的独立进程，没有 Ingress；它以 `RSI_FIX_MODE=on` 在 `infra/a4x-dify`、`DEV/k8s` 里用 bot `argocd-fleet-rsi-bot` 开 Draft MR，这是服务自身行为，合并由人完成。

## 扫描目标（`k8s/overlays/sg-devops/configmap.yaml`）

14 个集群（main `832ecc4`，2026-11-20 核对），扫描间隔 5 分钟，长 Progressing 阈值 15 分钟、drift 噪音阈值 30 分钟：us-staging、eu-staging、`tencent-100052802231-cn-staging`、us-tech-service、eu-tech-service、`tencent-100052802231-cn-tech-service`、sg-devops、us-tech-service-gke、us-data、us-prod、eu-prod、us-prod-gke、cn-main、`tencent-100052802231-cn-prod`。

eu-data 已于 2026-10-30 从清单移除。Linode 的三个集群（`linode-us-staging`、`linode-jijia-tech-service-{us,eu}-prod`）不在清单内，也不在本地兜底扫描范围内。

## 凭据与生命周期

- 各集群 ArgoCD 只读 local account token：Vault → ExternalSecret `argocd-fleet-scanner-tokens` → 环境变量 `ARGOCD_TOKEN_<CLUSTER>`；缺 token 的集群显示为 unreachable，不影响其他集群。
- Casdoor client、会话签名 key：ExternalSecret `argocd-fleet-scanner-app`。
- 申请、轮换、撤销都通过服务仓库 MR 和 Vault 操作完成，需要明确授权；本 skill 不读这些值。

访问恢复只调用 `web-access`（人工浏览器登录）；源码或部署变化时由 `platform-onboarding` 更新本 owner。
