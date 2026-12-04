# Harbor：统一 CLI 入口

AI 执行安装、profile、本人/Agent 登录及当前身份应用目录，通用步骤见 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md)。默认沿用当前 profile；只在用户要求时切换或单次指定。无有效登录时展示新设备授权链接，由本人完成授权，远程开发机无需浏览器。

从当前用户目录选唯一应用及其真实 slug/入口，不另维护应用目录。读取 [auth-contract.json](auth-contract.json) 和 [cli-access.json](cli-access.json) 后，由 AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <目录中的精确slug>  --path /api/v2.0/users/current
```

可单次指定 `--profile` / `--expect-profile-id`，无需每次写默认员工名。带 JSON 的已授权请求用 `--method POST --body-file <业务请求.json>`；业务请求按原API合同及本Skill的授权和审批规则执行，权限由SaaS后端判定，无需增加本地接口/方法白名单。Cookie/JWT 由私有管道消费，不直接运行或重定向 `session run`，不复制浏览器凭据。

适用于 OIDC 模式实例：`/c/oidc/login` → 原 `sid` Cookie → `/api/v2.0/users/current` 正整数 user_id。项目、仓库、artifacts 和 robots查询是使用示例；业务操作遵循原Skill规则，不输出一次性secret。

依据[官方 OIDC 实现](https://github.com/goharbor/harbor/blob/main/src/core/controllers/oidc.go)及[官方 API](https://github.com/goharbor/harbor/blob/main/api/v2.0/swagger.yaml)。首次 OIDC 可能要求补 Harbor 用户名或额外交互，此时停止并报告。LDAP/Basic 实例不套用 OIDC 契约。网页登录 Cookie 不是 Docker/registry 凭据；原 robot、Basic、管理审批和密钥交付不变。

现有凭据优先级不变；无凭据的交互任务优先此 CLI 路由，显式选旧方式仍按原文档执行。CLI 失败不自动改用 PAT、密码、其他用户或旧 JWT。身份/环境不符、401/403、HTML 登录页、额外交互均停止，业务请求不自动重放。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

本批状态：共享协议、owner 配置与隔离测试见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。生产逐实例验收尚未完成，不把源码或本地通过当生产可用证明。
