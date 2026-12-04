# Prometheus / VictoriaMetrics 端点

老 Prometheus / Thanos 已下线：us-prod、us-tech-service、eu-prod、us-data、cn-main 的 prometheus-server、thanos-query 均已缩到 0（us-prod 已删除），`thanos-*`、`prometheus-*-data` 域名不再可查。指标查询一律用 VictoriaMetrics。GCP 集群的 prometheus-server 仍在运行（见下文拓扑），但 PromQL 查询仍优先用 VM。eu-data 集群已于 2026-10-26 删除，`eu-data-*` 只是历史告警。

各环境 VictoriaMetrics 查询入口（API base、账号、vmsingle 与 VMCluster 路径差异）只维护在 [prometheus skill 入口表](../../../../observability/prometheus/SKILL.md)，本文不再复制。下面只记录 sre-agent 排障需要的额外信息。

这些入口都限办公网 / VPN（ALB/CLB 白名单），认证方式按目标核验。

CN 账户/集群来源见 [CN 清单](../../../k8s-ops/references/cn-tencent-inventory.md)。监控声明来源：`argocd-apps/tencent-100052802231-cn-staging/victoria-metrics-k8s-stack-application.yaml` 与 `k8s/clusters/tencent-100014919455-cn-main/victoria-metrics-config/`；cn-tech-service 查询入口 `https://victoria-metrics-cn-tech-service-tke.addx.live/select/0/prometheus` 于 2026-10-19 核验，见 [2026-10-19 准入说明](../../../../delivery/cicd-developer/references/cn-tencent-migration.md)及 [入口与边界](../../../k8s-ops/references/cn-tencent-inventory.md#cn-tech-service-入口已核验2026-10-19)。实际查询前仍核对 Ingress/Service、租户、调用方权限与采集范围；回执不证明全部业务指标已被采集。

tech-service 使用 [query helper](../../../../quality/performance-preflight/references/query-helpers.py) 时，必须显式设置 `PROMETHEUS_CN_TECH_SERVICE_URL` 为现场核验的 API base（可以是经核验的现有入口或 port-forward）。缺失时 helper 不发请求，也不回退旧域名、新目标或 prod。

### CN tech-service VMAlert

入口 `https://vm-alert-cn-tech-service-tke.addx.live` 的 `/-/healthy` 已于 2026-10-19 通过 TLS / HTTP 200 核验。VMAlert 负责评估规则并向 Alertmanager 发送告警，不能替代 vmselect 的 PromQL 查询 base。健康检查不证明告警通知已送达；排查前仍核对访问权限、实际 VMAlert 的 namespace/rule selector、数据源和 Alertmanager 路由。规则归属和通知链路见 [VM 告警说明](../../../../delivery/cicd-developer/references/victoriametrics/alerting.md)。域名命名调整不修改现有 cluster/job 标签。

### VM 级监控组件

除 K8s 集群内的 VictoriaMetrics（以及 GCP 集群内仍在运行的 Prometheus）外，还有独立 VM 运行的监控服务：

| VM 名称 | IP | 项目 | 服务 | 覆盖范围 |
|---------|-----|------|------|----------|
| `us-tech-service-prometheus` | `10.225.0.3` | `gcp-a4xcloud-tech-service` | Prometheus (9090) + Alertmanager (9093) | 通过 federation 聚合旧 GCP 集群指标，评估 `prod.*` namespace 告警规则 |

> SSH 访问：`gcloud compute ssh us-tech-service-prometheus --project=a4xcloud-tech-service --zone=us-east4-a --tunnel-through-iap`
> Prometheus 配置：`/data/apps/prometheus/prometheus.yml`

### 监控拓扑 / Federation 链路

同一条告警可能从不同路径到达 PagerDuty，排查时需根据 PagerDuty alert 的 `client_url` 或 `cluster` label 判断来源：

```
GCP 旧 prod 集群 (gcp-a4xcloud-p)      GCP 新 prod 集群 (gcp-a4xcloud-p-us)
  kube-state-metrics                     kube-state-metrics
        ↓                                      ↓
  Prometheus (10.224.0.114:9090)         Prometheus (集群内)
        ↓ federation                           ↓ 本地 Alertmanager
  VM us-tech-service-prometheus                ↓
  (10.225.0.3:9090)                      PagerDuty (pagerduty-devops)
        ↓ Alertmanager (10.225.0.3:9093)
        ↓
  PagerDuty (pagerduty-devops)
```

**来源识别规则**：
- `client_url` 含 `10.225.0.3:9093` 或 `cluster` label = `us-tech-service-prometheus` → VM 路径，需 SSH 到 VM 查看
- `client_url` 含集群内 pod IP → K8s 集群内 Alertmanager 路径，用 kubectl 查看

### 端点选择规则

告警 labels 中的 `prometheus_group` 或 `job` 前缀只提供环境线索，查询前还要核验采集实例和资源归属；对应 API base 见 prometheus skill 入口表：
- `us-prod-*` / `prod-us-*` → us-prod VictoriaMetrics
- `us-staging-*` / `staging-us-*` → us-staging VictoriaMetrics 单机
- `eu-prod-*` / `prod-eu-*` → eu-prod VictoriaMetrics
- `eu-staging-*` / `staging-eu-*` → eu-staging VictoriaMetrics
- `us-data-*` → us-data VictoriaMetrics
- `eu-data-*` → 集群已删除，只作历史证据，不查询
- tech-service / sg-devops / GKE → 按 `cluster` label 选对应 VictoriaMetrics
- `cn-prod-*` / `prod-cn-*` → CN prod 有 cn-main（`100014919455`）和 cn-prod（`100052802231`）两个集群：先按 `cluster` label、scrape 配置和 Application destination 确认是哪一个，再选对应 VictoriaMetrics，不默认 cn-main
- `cn-staging-*` / `staging-cn-*` → 必须显式核验采集目标；cn-main 配置仍有 `cn-staging-kiss` 和 `cn-staging-kafka-metrics`，不能仅凭前缀改查新 staging vmsingle，也不能默认查 prod
- `cn-tech-service*` → CN tech-service 逻辑环境；核验资源与采集实例后，显式选择实际 VictoriaMetrics API base，不根据 job 前缀自动选择域名

`cluster`、scrape 配置与 Application destination 优先于模糊 job 前缀。Dispatcher 提取的 `cn-staging` 只是逻辑环境，不能代替现场目标核验。使用 query helper 时，这类 job 必须传明确 target：`cn` 表示已核验的 cn-main 存量指标，`cn-staging` 表示新集群，并配置目标实际 API base。缺少目标证据时先解析资源归属。VictoriaMetrics 集群在 `/select/0/prometheus` 后追加 `/api/v1/query`；单机模式不追加租户路径。

### 通过 IP/标签值反查指标

当需要查找某个 IP 地址（或任意标签值）关联了哪些指标时，按以下步骤操作：

**第 1 步：定位 IP 所在的 Prometheus 实例和标签名**

`label/__name__/values?match[]=` 对 federated 数据不一定可靠。稳妥做法是查 `up` 指标遍历所有标签值：

```bash
# 在 up 指标中搜索包含目标 IP 的标签（遍历所有端点）
curl -s "$PROMETHEUS_URL/api/v1/query?query=up" | python3 -c "
import json, sys
data = json.load(sys.stdin)
for r in data['data']['result']:
    for k, v in r['metric'].items():
        if 'TARGET_IP' in v:
            print(json.dumps(r['metric'], indent=2))
"
```

> IP 通常在 `instance` 标签中（格式 `IP:Port`），但也可能在 `node`、`host`、`__address__` 等标签中。

**第 2 步：获取该 IP 的所有指标名**

用 `series` API（**必须 POST**）：

```bash
START=$(date -v-1H +%s)  # macOS；Linux 用 date -d '1 hour ago' +%s
END=$(date +%s)
curl -s "$PROMETHEUS_URL/api/v1/series" \
  --data-urlencode 'match[]={instance="TARGET_IP:PORT"}' \
  --data-urlencode "start=$START" --data-urlencode "end=$END" \
  | jq '[.data[].__name__] | unique'
```

**要点**：
- 仅查询与目标资源相关且已核验的 VictoriaMetrics 端点；已下线的 Thanos / Prometheus 域名和待切换域名不作为探测列表
- 一个 IP 可能有多个端口（如 `:9100` Node Exporter、`:18002` JVM），需分别查询
- `targets` 类 API 响应可能非常大，避免全量下载解析
