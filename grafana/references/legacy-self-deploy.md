# 存量项目自带脚本写 Grafana（只维护，不新增）

原 `grafana-dashboard-alert-update` skill 的内容，2026-11-20 并入 grafana。适用于已经用项目自带的 format / deploy 脚本直接写 Grafana 的存量项目（grafana-us `Services` 下按服务分组的规则多来自这类脚本）。**新项目不要照做**：面板走 cicd-developer 的 Dashboard-as-Code（`workflows/manage-grafana-dashboard.md`），告警走 vmalert（`workflows/manage-vmalert-rules.md`）。

## 规则

- **先 staging 再 prod**：模板或告警改动先部署 staging 验证，再部署 prod，不跳过 staging。
- **模板必跑 formatter**：编辑面板模板后执行项目的格式化脚本，由脚本统一维护 panel ID 与 `gridPos`，不手改 ID。
- **不写死数据源**：面板用模板变量（`${datasource}`、`$job`）；告警不能用面板变量，用占位符（如 `${job}`）由部署脚本按区域/环境替换。不要写死 `thanos-*` 等已下线的数据源。
- **统一告警（v9+，即 grafana-us / eu / cn）用 Provisioning API**：`PUT /api/v1/provisioning/folder/:folderUid/rule-groups/:group`，按 folder **UID** 写；不要用 Ruler API（`POST /api/ruler/...` 常返回 403），也不要按 folder 名称写。旧版 grafana.addx.live（8.3.3）是 Legacy Alerting，接口不同。
- **新实例先发现再配置**：各实例的数据源 UID、job 名称不同，先读取 `GET /api/datasources`、`GET /api/folders` 再填部署配置，不能照搬其他实例。
- **通知**：统一告警按 Grafana contact point / 路由发送，项目 rules 文件里的 `notifications` 字段可能被忽略。
- **写操作需用户确认**：部署、创建/修改面板或告警前先确认。

## 什么时候需要部署

| 改动 | 动作 |
|------|------|
| 面板模板变了 | 跑 formatter，再部署面板 |
| 告警规则变了 | 先 `--dry-run` 看生成的规则，再部署 |
| 只改了代码或指标、没改 JSON | 不需要部署 Grafana |

格式化和部署脚本的参考实现见 [legacy-self-deploy-scripts.md](legacy-self-deploy-scripts.md)。
