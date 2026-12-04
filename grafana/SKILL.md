---
name: grafana
description: 只读查询公司 Grafana 面板、告警状态和数据源。用户要看 Dashboard、查某条告警为什么触发、确认面板用的数据源，或提及 Grafana、监控面板、告警状态时使用。新建或修改面板、告警不在本 Skill：自己服务的走 cicd-developer，平台级的找运维。
---

# grafana

**面向谁**：开发和运维都可用，以只读查询为主。新建或修改面板、告警规则不在这里做：自己服务的面板走 [cicd-developer](../../delivery/cicd-developer/SKILL.md) 的 Dashboard-as-Code，告警走它的 vmalert 规则；Grafana 实例、数据源、通知路由等平台级配置由运维维护。PromQL 直查用 [prometheus](../prometheus/SKILL.md)（实际是 VictoriaMetrics），VM 查询入口只在那里维护。

## 统一 CLI 登录

无已配置的合法凭据且需要本人/Agent 访问时，先读 [CLI 登录与原凭据消费](references/cli-sso.md)，调用已发行 `saas-access`；AI 处理安装、当前 profile、应用目录、SSO 和身份核验，员工只完成必要的本人授权。原有凭据/命令优先级和业务门禁保留，失败不静默换身份。

## Description

通过 Grafana HTTP API 查询。API 用法按实例版本查官方文档，此处只记录公司特有的规则。首次接入/变更扫描与日常认证入口见 [SaaS 接入](references/saas-access.md)。

## 四个实例（2026-11-20 只读核对）

| 实例 | 版本 | 告警机制 | 现状 | 用来做什么 |
|------|------|---------|------|-----------|
| `https://grafana.addx.live` | 8.3.3 | 旧版告警（Legacy Alerting，告警挂在面板上） | 39 个 folder、313 个面板、375 条旧告警；`thanos-*`、`Prometheus-*-old` 等数据源仍在但后端已下线，查询会失败 | 存量业务面板（`上线必看`、业务监控、Flywheel 等），只查不新增 |
| `https://grafana-us.addx.live` | 12.0.2 | 统一告警（Unified Alerting） | 278 个面板；890 条告警规则，其中 656 条在 `SLA Metric` folder（dapp SLA 指标，由数据团队的 sla-metric 维护），其余在 `Services` 下按服务分组 | Dashboard-as-Code（`DEV/grafana-dashboards-as-code`）的发布目标；新面板都在这里 |
| `https://grafana-eu.addx.live` | 11.3.0 | 统一告警 | 没有面板 | 暂未使用 |
| `https://grafana-cn.addx.live` | 11.6.0 | 统一告警 | 5 个面板 | CN 少量面板 |

数字是核对时点的快照，会变化；用来判断「该去哪个实例找」，不要当成验收依据。

**已知问题（2026-11-20）**：grafana-us 上 `victoria-metrics-cn-prod`、`victoria-metrics-cn-tech-service`、`victoria-metrics-cn-staging` 三个数据源的地址缺 `-tke`（cn-staging 根本没有对外入口），健康检查失败，这三个 CN 集群的面板查不出数。这是平台配置问题，交运维修，不要在面板里换成其他数据源凑数。

## 告警走的三条路

同一个「告警」可能来自三处，排查时先确认是哪一条：

1. **vmalert**（现行方案）：规则写在各服务部署目录的 VMRule 里，由各集群 vmalert 计算，经 Alertmanager 发到 PagerDuty / 飞书。新告警一律走这条，见 cicd-developer 的 `workflows/manage-vmalert-rules.md` 和 [VM 告警链路](../../delivery/cicd-developer/references/victoriametrics/alerting.md)。
2. **grafana-us 统一告警**：`SLA Metric` folder 的 SLA 规则（数据团队）以及少数项目用自带脚本写入 `Services` 下的规则。查 `GET /api/v1/provisioning/alert-rules`。
3. **grafana.addx.live 旧版告警**：挂在老面板上的存量告警，查 `GET /api/alerts?state=alerting`。只维护不新增。

## 使用

| 变量 | 说明 | 必需 |
|------|------|------|
| `GRAFANA_URL` | 上表中本次目标实例的地址 | 是 |
| `GRAFANA_TOKEN` | 该实例的 API Key / Service Account token | 原 API Token 路径需要；CLI Cookie 路径不需要 |

认证：`curl -s -H "Authorization: Bearer $GRAFANA_TOKEN" "$GRAFANA_URL/api/..."`。不同实例的 token 不通用，按目标实例取；不在命令参数、日志或聊天里输出 token。

### 专项资源路由

当用户问题明确聚焦于 iot-service/naturehood 监控盘点时，先读取 [references/iot-service-monitoring.md](references/iot-service-monitoring.md)。典型信号包括：

- 明确提及 `iot-service` / `naturehood-server`
- 关键词包含 `library` / `timeline` / `postcard`
- 关键词包含 `iot 接口报错` / `MQTT` / `绑定` / `OTA` / `灰度上线`
- 以 `prod-{cn/us/eu}-iot-service` 监控状态为上下文

非明确 iot-service 场景按通用流程执行；涉及日志、工单、设备事件时转 `troubleshooting`。

CN 当前部署全部使用腾讯云（prod 有 `100014919455` / cn-main 和 `100052802231` / cn-prod 两个集群，staging / tech-service 为 `100052802231`）。Folder 或旧 Dashboard 名不会随迁移自动变化；查询前核对实际 datasource 和 `cluster` 标签，不能从 `AWS` Folder 或旧 CN 名称推断仍是 EKS，也不能把退役集群的历史指标当作当前健康状态。当前集群入口见 [CN 清单](../../infrastructure/k8s-ops/references/cn-tencent-inventory.md)。

## Rules

### grafana.addx.live 存量面板的命名规范

| 模式 | 示例 | 说明 |
|------|------|------|
| `上线必看 - {区域}` | `上线必看 - 美国` | **部署后必看**，监控设备离线率、直播成功率、切片上传、Kafka 消费延迟 |
| `业务监控-{主题}-{区域}-{环境}` | `业务监控-Saas-美国-prod` | 后端业务指标，按区域+环境拆分 |
| `k8s-{区域}-{环境}-{服务}` | `k8s-us-prod-gpu-infer` | K8s 服务监控 |
| `Flywheel Alerts - {环境}-{区域}` | `Flywheel Alerts - prod-us` | AI 服务告警 |
| `{类型}监控-{区域}-{团队}` | `Kafka监控-美国-DATA` | 按组件和区域的监控 |
| `埋点看板-{分类}` | `埋点看板-事件-PIR` | 埋点数据看板 |

**三个区域**：CN（中国）、EU（欧洲）、US（美国），加 staging 变体。

### 标签约定

Dashboard 标签用于筛选，主要维度：区域（`中国` / `欧洲` / `美国`）、类型（`业务`、`服务`、`saas`、`staging`、`webhook`）、技术栈（`node_exporter`、`Kafka`、`kubernetes`）、业务功能（`音视频`、`绑定`、`直播`、`增值营销`、`埋点`）。

### Prometheus Job 标签约定

Job label 是定位服务的关键，格式为 `{env}-{region}-{service}`：

| 模式 | 示例 |
|------|------|
| `prod-us-{service}` | `prod-us-statemachine`, `prod-us-a4x-log-report` |
| `prod-us-iot.*` | IoT 服务（通配） |
| `us-prod-{service}` | `us-prod-kiss`, `us-prod-kiss-jvm`, `us-prod-kafka-public` |

> 注意：存在 `prod-us-*` 和 `us-prod-*` 两种前缀格式，查询时建议用正则匹配。

### 自定义业务指标

| 指标 | 含义 |
|------|------|
| `device_state_change_counter` | 设备状态变化（offline/online），按 `type`, `modelNo`, `job` 分组 |
| `video_upload_complete_count_total_high_level` | 视频切片上传完成数，按 `serviceName`, `sliceType` 分组 |
| `kiss_receive_tcp_udp_count` | Kiss 服务 TCP/UDP 接收计数 |
| `log_level_count_total` | 日志级别统计，按 `loglevel` 分组 |
| `kafka_consumer_group_ConsumerLagMetrics_Value` | Kafka 消费延迟，`name="OffsetLag"` |

### 关键部署看板

**`上线必看`** 系列是部署后必看 Dashboard，监控以下核心指标：
- 设备离线率（实时 vs 上线前对比）
- 各型号固件离线率
- 直播成功率
- Kafka topic 消费延迟（P0 级）
- 切片上传成功率
- 设备状态变化统计
- 错误日志趋势
- Kiss 服务 TCP 连接数

### 操作红线

- 生产 Dashboard **禁止删除**，只能归档（移到 Archive Folder）
- 写操作（创建/修改 Dashboard、告警规则）**必须用户确认后才执行**
- 查询优先用 search API + tags 筛选缩小范围，再用 uid 获取详情

### 常见工作流

- **查找 Dashboard**：`/api/search?query=...&tag=美国` → 取 uid → `/api/dashboards/uid/{uid}` 获取详情
- **部署后检查**：直接查 `上线必看 - {区域}` Dashboard（uid: US=`T2-U1V3Vk`, EU=`-eN6JV3Vk`, CN=`TtuJoV34z`）
- **排查告警**：`/api/alerts?state=alerting` → 查触发规则 → 定位 Dashboard 面板 → 查看 PromQL 表达式
- **按区域筛选**：`/api/search?tag=美国` 或 `tag=欧洲` 或 `tag=中国`

## Examples

### Bad

```bash
# 直接 DELETE 生产 Dashboard（禁止删除，只能归档）
curl -X DELETE "$GRAFANA_URL/api/dashboards/uid/abc123"

# 不加筛选条件拉取所有 Dashboard 详情（应先 search 缩小范围）
for uid in $(curl ... /api/search | jq -r '.[].uid'); do curl ... /api/dashboards/uid/$uid; done
```

### Good

```bash
# 按区域标签搜索 Dashboard
curl -s -H "Authorization: Bearer $GRAFANA_TOKEN" "$GRAFANA_URL/api/search?tag=美国&type=dash-db" | jq '.[] | {uid, title, folderTitle}'

# 部署后直接查关键 Dashboard
curl -s -H "Authorization: Bearer $GRAFANA_TOKEN" "$GRAFANA_URL/api/dashboards/uid/T2-U1V3Vk" | jq '.dashboard.panels[] | {title, type}'

# 查看当前触发的告警
curl -s -H "Authorization: Bearer $GRAFANA_TOKEN" "$GRAFANA_URL/api/alerts?state=alerting"
```

### 操作红线

- 生产 Dashboard **禁止删除**，只能归档（移到 Archive Folder）。
- 写操作（创建/修改 Dashboard、告警规则、数据源）**必须用户确认后才执行**；新面板优先走 Dashboard-as-Code，不在 UI 里手改 grafana-us 上由代码管理的面板。
- 查询优先用 search API + tags 筛选缩小范围，再用 uid 获取详情；不要一次拉全部面板详情。

### 常见工作流

- **查找 Dashboard**：先定实例 → `/api/search?query=...&type=dash-db` → 取 uid → `/api/dashboards/uid/{uid}`。
- **部署后检查**：grafana.addx.live 的 `上线必看 - {区域}`（uid: US=`T2-U1V3Vk`, EU=`-eN6JV3Vk`, CN=`TtuJoV34z`）。
- **排查告警**：先按上面三条路判断来源，再查对应规则和 PromQL；vmalert 的规则去服务仓库或 VM 查，不在 Grafana 里找。
- **面板没数据**：先确认数据源健康（`GET /api/datasources/uid/{uid}/health`），再用 [prometheus](../prometheus/SKILL.md) 查 `up{job=...}` 确认是否被采集；未采集按 cicd-developer 的 `workflows/manage-victoriametrics-scrape.md` 接入。

### 存量自带部署脚本的项目

少数项目（如 kineai、cswebhook 等在 grafana-us `Services` 下的规则）用项目自带的 format/deploy 脚本直接写 Grafana。只给这些存量项目维护时用，新项目不要照做：规则和脚本参考见 [legacy-self-deploy.md](references/legacy-self-deploy.md)。

## Examples

### Bad

```bash
# 直接 DELETE 生产 Dashboard（禁止删除，只能归档）
curl -X DELETE "$GRAFANA_URL/api/dashboards/uid/abc123"

# 新服务告警直接在 Grafana UI 里建（应写 VMRule 走 vmalert）
```

### Good

```bash
# 在 grafana-us 按名称找面板
curl -s -H "Authorization: Bearer $GRAFANA_TOKEN" "https://grafana-us.addx.live/api/search?query=litellm&type=dash-db" | jq '.[] | {uid, title, folderTitle}'

# 老实例查当前触发的旧版告警
curl -s -H "Authorization: Bearer $GRAFANA_TOKEN" "https://grafana.addx.live/api/alerts?state=alerting"
```

## 平台服务协作

- 规划入口 `data` / `@data-desk`，专业分流 `metrics`。待正式绑定及验收。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
