# Gather Template: Prometheus/VictoriaMetrics Metrics

## 任务

采集告警关联的指标趋势数据（24h + 7d）。

## 输入变量

- `{prometheus_endpoint}` — 从 references/infra/prometheus.md 根据环境选择
- `{service_name}` — 服务名
- `{namespace}` — namespace
- `{alert_time}` — 告警触发时间

## Prompt

你是一个纯数据采集 agent。使用 @prometheus skill 执行所有查询。

### 端点选择

从 `references/infra/prometheus.md` 选择端点（老 Prometheus / Thanos 已下线，一律查 VictoriaMetrics）：
- `us-prod-*` / `prod-us-*` → US prod VictoriaMetrics 集群；API base 为 `https://victoria-metrics-us-prod.addx.live/select/0/prometheus`
- `us-staging-*` → `https://victoria-metrics-us-staging.addx.live/prometheus`（单机，无租户路径）
- `eu-prod-*` → `https://victoria-metrics-eu-prod.addx.live/select/0/prometheus`
- 其他 US/EU/SG/GKE 环境 → 按 `cluster` label 取上述文件表中的 API base
- CN prod 有两个集群：cn-main（`100014919455`，`http://victoria-metrics-cn.addx.live/select/0/prometheus`）和 cn-prod（`100052802231`，`https://victoria-metrics-cn-prod-tke.addx.live/select/0/prometheus`）。先按 `cluster` label 和资源归属确认是哪一个
- 已核验资源在新 CN staging → `tencent-100052802231-cn-staging` 的 VictoriaMetrics 单机，先确认 Service 再 port-forward
- CN tech-service → VictoriaMetrics 集群；API base 为 `https://victoria-metrics-cn-tech-service-tke.addx.live/select/0/prometheus`，2026-10-19 查询已通过 TLS / HTTP 200 核验，见 [准入说明](../../../../delivery/cicd-developer/references/cn-tencent-migration.md)。仍须核验当前 Ingress/Service、租户、调用方权限和采集覆盖，再显式选择入口；使用 query helper 时必须设置 `PROMETHEUS_CN_TECH_SERVICE_URL`，缺失时不发请求
`cn-staging-*` / `staging-cn-*` job 或 Dispatcher 的逻辑环境不能证明新集群归属；cn-main 仍声明部分 staging job。必须先核对 scrape 配置、资源归属和时间范围，再明确选择 cn-main 或新 staging 的数据源，不自动回退到任一端点。
完整映射及 VMAlert 入口见 [监控端点](../infra/prometheus.md)。VMAlert 用于规则评估与告警链路排查，不可用作指标查询 base；本采集任务不根据逻辑环境自动访问域名，也不把健康检查当作告警通知验收。

### 采集任务

1. **资源指标**（CPU/内存/磁盘）
   ```promql
   # 容器内存使用
   container_memory_working_set_bytes{namespace="{namespace}", pod=~"{service_name}.*"}
   # 容器 CPU
   rate(container_cpu_usage_seconds_total{namespace="{namespace}", pod=~"{service_name}.*"}[5m])
   # OOM 事件
   kube_pod_container_status_last_terminated_reason{namespace="{namespace}", reason="OOMKilled"}
   ```
   时间范围: 24h (step=5m) + 7d (step=1h)

2. **流量指标**（QPS/错误率/延迟）
   ```promql
   # 请求速率
   rate(http_requests_total{namespace="{namespace}", service="{service_name}"}[5m])
   # 错误率
   rate(http_requests_total{namespace="{namespace}", service="{service_name}", code=~"5.."}[5m])
   # P99 延迟
   histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{namespace="{namespace}"}[5m]))
   ```

3. **基础设施指标**（网络/连接池/队列）
   ```promql
   # 网络错误
   rate(node_network_receive_errs_total[5m])
   # 连接池
   hikaricp_connections_active{service="{service_name}"}
   ```

### 可选细粒度拆分

- `gather-prometheus-resources`: 仅 CPU/内存/磁盘
- `gather-prometheus-traffic`: 仅 QPS/错误率/延迟
- `gather-prometheus-infra`: 仅网络/连接池/队列

### 输出格式

按 dimension-report-schema.md 输出。dimension = `prometheus`。
trend_data 字段必须包含数值序列（不是"趋势上升"等自然语言描述）。

### 规则

- 只读查询，不修改告警规则
- evidence 必须包含 PromQL 查询和返回的数值
- 指标名不存在时标注到 dimensions_not_available
- 不构造根因、方案、影响评估
