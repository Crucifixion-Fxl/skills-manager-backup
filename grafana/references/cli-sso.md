# Grafana：统一 CLI 入口

AI 执行安装、profile、本人/Agent 登录及当前身份应用目录，通用步骤见 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md)。默认沿用当前 profile；只在用户要求时切换或单次指定。无有效登录时展示新设备授权链接，由本人完成授权，远程开发机无需浏览器。

从当前用户目录选唯一应用及其真实 slug/入口，不另维护应用目录。读取 [auth-contract.json](auth-contract.json) 和 [cli-access.json](cli-access.json) 后，由 AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <目录中的精确slug>  --path /api/user
```

可单次指定 `--profile` / `--expect-profile-id`，无需每次写默认员工名。带 JSON 的已授权请求用 `--method POST --body-file <业务请求.json>`；业务请求按原API合同及本Skill的授权和审批规则执行，权限由SaaS后端判定，无需增加本地接口/方法白名单。Cookie/JWT 由私有管道消费，不直接运行或重定向 `session run`，不复制浏览器凭据。

适用于已经配置 Generic OAuth/Authentik 的目标实例：`/login/generic_oauth` → 原 `grafana_session` Cookie → `/api/user` 正整数 id。当前用户、搜索、看板、数据源和告警查询是使用示例，业务接口按实例版本及原Skill规则选择。

[官方路由](https://github.com/grafana/grafana/blob/main/pkg/api/api.go)与[默认 Cookie 配置](https://github.com/grafana/grafana/blob/main/conf/defaults.ini)是源码依据，不证明公司每个实例都启用了该登录方式。自定义 Cookie 名/子路径或未配置 OAuth 的实例须按部署事实调整 owner 配置并验收，不猜测。原 GRAFANA_TOKEN/Service Account 用法保留；面板/告警变更仍须遵循原Skill的操作授权、审批及结果核验，不由CLI额外限制为只读。

现有凭据优先级不变；无凭据的交互任务优先此 CLI 路由，显式选旧方式仍按原文档执行。CLI 失败不自动改用 PAT、密码、其他用户或旧 JWT。身份/环境不符、401/403、HTML 登录页、额外交互均停止，业务请求不自动重放。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

本批状态：共享协议、owner 配置与隔离测试见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。生产逐实例验收尚未完成，不把源码或本地通过当生产可用证明。
