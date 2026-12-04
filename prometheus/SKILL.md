---
name: prometheus
description: 用 PromQL 只读查询各集群 VictoriaMetrics 指标（Prometheus / Thanos 已下线）。当用户需要查 CPU/内存/磁盘使用率、服务存活状态、容量趋势，或提及 Prometheus、PromQL、VictoriaMetrics、指标监控、targets 时使用。改采集或告警规则不在本 Skill：自己服务的走 cicd-developer，平台级的找运维。
---

# prometheus

> **Prometheus 服务已下线，公司指标统一查 VictoriaMetrics（VM）。** us-prod、us-tech-service、eu-prod、us-data、cn-main 的 prometheus-server 和 thanos-query 已缩到 0（us-prod 已删），`prometheus-*`、`thanos-*` 域名不再作为查询入口。
>
> 例外：GCP 集群（us-prod-gke、us-tech-service-gke）内的 prometheus-server 仍在运行，但不作查询入口，这两个集群同样查下表 VM。
>
> 目录名和 `name: prometheus` 保留，供其他 Skill 按此路由。
>
> **面向谁**：开发和运维都可用，只读查询。新增或修改自己服务的采集（VMServiceScrape）和告警规则（VMRule）走 [cicd-developer](../../delivery/cicd-developer/SKILL.md)；vmagent、vmalert、Alertmanager 路由等平台级监控由运维维护。下方入口表是公司 VM 查询入口的**唯一一份**，[sre-agent](../../infrastructure/sre-agent/references/infra/prometheus.md)、[grafana](../grafana/SKILL.md) 等只引用这里，新增或下线集群时只改这张表。

通过 VM 的 Prometheus 兼容 HTTP API 查询指标、检查目标健康。API 和 PromQL 语法优先查官方文档和 [VictoriaMetrics 文档](https://docs.victoriametrics.com/)，此处只记录公司特有的规则。

## Description

首次接入/变更扫描与日常认证入口见 [SaaS 接入](references/saas-access.md)；已有平台业务契约与授权门禁仍在本 Skill 维护。

适用场景：系统资源监控（CPU / 内存 / 磁盘）、服务可用性排查、告警规则审计、容量趋势分析。

| 变量 | 说明 | 必需 |
|------|------|------|
| `PROMETHEUS_URL` | 已核验的完整查询 API base（变量名保留）；取下表的值，再追加 `/api/v1/query` 等路径 | 是 |

## Rules

### VictoriaMetrics 查询入口（2026-11-07 按线上 ingress 和 workload 核实）

| 环境 | 账号 / 项目 | API base | 说明 |
|------|------------|----------|------|
| us-prod | aws-302571458622 | `https://victoria-metrics-us-prod.addx.live/select/0/prometheus` | 保留 60 天 |
| us-tech-service | aws-002497567426 | `https://victoria-metrics-us-tech-service.addx.live/select/0/prometheus` | |
| us-data | aws-769494896000 | `https://victoria-metrics-us-data.addx.live/select/0/prometheus` | 2026-11-07 实测没有 `kafka_*`，见下文 |
| us-staging | aws-390709477306 | `https://victoria-metrics-us-staging.addx.live/prometheus` | vmsingle，无租户路径 |
| eu-prod | aws-740315635167 | `https://victoria-metrics-eu-prod.addx.live/select/0/prometheus` | |
| eu-tech-service | aws-010840394398 | `https://victoria-metrics-eu-tech-service.addx.live/select/0/prometheus` | |
| eu-staging | aws-390709477306 | `https://victoria-metrics-eu-staging.addx.live/select/0/prometheus` | |
| sg-devops | aws-125710977284 | `https://victoria-metrics-sg-devops.addx.live/select/0/prometheus` | |
| us-prod-gke | gcp-a4xcloud-p-us | `https://victoria-metrics-us-prod-gke.addx.live/select/0/prometheus` | 集群内 prometheus-server 仍在跑，不作查询入口 |
| us-tech-service-gke | gcp-a4xcloud-tech-service-us | `https://victoria-metrics-us-tech-service-gke.addx.live/select/0/prometheus` | 同上 |
| cn-main | tencent-100014919455 | `http://victoria-metrics-cn.addx.live/select/0/prometheus` | CN prod 老账号；现有文档记录为 HTTP |
| cn-prod | tencent-100052802231 | `https://victoria-metrics-cn-prod-tke.addx.live/select/0/prometheus` | CN prod 新账号（`cls-302bzai9`） |
| cn-tech-service | tencent-100052802231 | `https://victoria-metrics-cn-tech-service-tke.addx.live/select/0/prometheus` | 2026-10-19 核验，见下文 |
| cn-staging | tencent-100052802231 | 无 Ingress | vmsingle；只能由 SRE/运维查 `victoria-metrics` namespace 的 Service 后 port-forward。grafana-us 上的 `victoria-metrics-cn-staging` 数据源指向不存在的 `victoria-metrics-cn-staging.addx.live`，2026-11-20 健康检查失败，修好前不能靠它 |

- **路径不同**：VMCluster 的 API base 含租户路径 `/select/0/prometheus`；vmsingle（us-staging）是 `/prometheus`，不要混用。
- **网络**：入口都限办公网/VPN（ALB/CLB 白名单），不在网内时连接失败不代表实例故障。
- **认证**：按目标核验，不能根据域名或其他实例推断无需认证。
- eu-data 已删除，不再有查询入口。集群事实以 [`clusters.yaml`](../../delivery/cicd-developer/references/data/clusters.yaml) 为准。

### CN tech-service 已核验入口（2026-10-19）

腾讯云 `100052802231` / `cn-tech-service` 的 VM 查询与 VMAlert 健康检查已于 2026-10-19 通过 TLS / HTTP 200 核验，见 [准入说明](../../delivery/cicd-developer/references/cn-tencent-migration.md)及 [CN 入口与边界](../../infrastructure/k8s-ops/references/cn-tencent-inventory.md#cn-tech-service-入口已核验2026-10-19)。这是回执时点的入口证据，不证明全部指标采集或告警通知已验收。

| 用途 | 已核验入口 | 使用边界 |
|------|-------------------|----------|
| VictoriaMetrics 指标查询 | `https://victoria-metrics-cn-tech-service-tke.addx.live/select/0/prometheus` | VMCluster API base 保留租户路径，再追加 `/api/v1/query` 或 `/api/v1/query_range`；先核验实际租户、Ingress/Service、认证与采集范围 |
| VMAlert 告警评估 | `https://vm-alert-cn-tech-service-tke.addx.live` | 评估规则并向 Alertmanager 发送告警；不是 PromQL 查询 base，不能设置为 `PROMETHEUS_URL` |

查询前核对当前目标、调用方访问权限、租户及采集范围，再设置 `PROMETHEUS_URL`；使用已核验入口（port-forward 仅 SRE/运维执行）。使用 [performance query helper](../../quality/performance-preflight/references/query-helpers.py) 时，仍必须显式设置 `PROMETHEUS_CN_TECH_SERVICE_URL`；未配置时不发请求，不自动回退其他域名或 prod。规则与通知排查按 [VM 告警链路](../../delivery/cicd-developer/references/victoriametrics/alerting.md) 核对实际 evaluator、规则选择器与通知路由。

### Job 与指标名先查后用

Job 和指标名按实例不同且会变化，本 Skill 不维护清单。查询前先用 label values 确认：

```bash
curl -s "$PROMETHEUS_URL/api/v1/label/job/values" | jq -r '.data[]'
curl -s -G "$PROMETHEUS_URL/api/v1/label/__name__/values" \
  --data-urlencode 'match[]={__name__=~"karpenter_.*"}' | jq -r '.data[]'
```

us-data 实测（2026-11-07）的 job 有 `apiserver`、`kubelet`、`karpenter`、`kubernetes-nodes`、`kubernetes-pods`、`kubernetes-service-endpoints`、`us-data-eks-nodes`、`prometheus-pushgateway`，另有 `vmagent-*` 等 VM 自身组件。这只是时点记录，不代表其他实例。

### Kafka 监控

us-data VM 当前（2026-11-07 实测）**没有 `kafka_*` 指标**，不要继续用 `kafka_consumergroup_lag` 查 Kafka 消费延迟：查询结果为空不代表没有延迟。需要 Kafka 指标时，走 [`ops-collaboration-request`](../../collaboration/ops-collaboration-request/SKILL.md) 提运维协作请求，并写明集群、Topic / Consumer Group 和要看的指标。

### 查询注意事项

- `step` 不要小于抓取间隔（通常 15s-60s），避免无效插值
- 高基数标签（user_id、request_id）**禁止**用于 `rate()` / `sum by()` 聚合
- macOS 下用 `date -v-1H +%s` 替代 Linux 的 `date -d '1 hour ago' +%s`

### 常见工作流

- **节点资源排查**：`node_cpu_seconds_total` → `node_memory_MemAvailable_bytes` → `node_filesystem_avail_bytes` → 定位高负载节点
- **Karpenter 扩缩监控**：`karpenter_nodes_created_total` → `karpenter_cluster_state_node_count` → `karpenter_voluntary_disruption_decisions_total`（2026-11-07 在 us-data 核实存在；旧名 `karpenter_nodes_created` 已无数据）
- **容器排查**：`container_cpu_usage_seconds_total` → `container_memory_working_set_bytes` → 按 pod/namespace 聚合

## Examples

### Bad

```bash
# 已下线的 Prometheus / Thanos 入口
curl "http://prometheus-us-data.addx.live/api/v1/query?query=up"

# VMCluster 入口漏了租户路径
curl "https://victoria-metrics-us-data.addx.live/api/v1/query?query=up"

# 高基数标签聚合 — 查询负载过高
curl -G "https://victoria-metrics-us-data.addx.live/select/0/prometheus/api/v1/query" \
  --data-urlencode 'query=sum by(pod)(rate(container_cpu_usage_seconds_total[5m]))'
# pod 标签基数过高（数百个 pod），应按 namespace 或 deployment 聚合
```

### Good

```bash
PROMETHEUS_URL=https://victoria-metrics-us-data.addx.live/select/0/prometheus

# 检查节点 CPU 使用率 top 10
curl -s -G "$PROMETHEUS_URL/api/v1/query" \
  --data-urlencode 'query=topk(10,100*(1-avg by(instance)(rate(node_cpu_seconds_total{mode="idle"}[5m]))))' \
  | jq '.data.result[] | {node: .metric.instance, cpu_pct: .value[1]}'

# 按 Karpenter 现存指标看节点创建速率
curl -s -G "$PROMETHEUS_URL/api/v1/query" \
  --data-urlencode 'query=sum(rate(karpenter_nodes_created_total[1h]))' | jq '.data.result'
```

## 平台服务协作

- 规划入口 `data` / `@data-desk`，专业分流 `metrics`。待正式绑定及验收。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
