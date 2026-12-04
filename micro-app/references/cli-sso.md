# Micro App：统一 CLI 入口

AI 执行安装、profile、本人/Agent 登录及当前身份应用目录，通用步骤见 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md)。默认沿用当前 profile；只在用户要求时切换或单次指定。无有效登录时展示新设备授权链接，由本人完成授权，远程开发机无需浏览器。

从当前用户目录选唯一应用及其真实 slug/入口，不另维护应用目录。读取 [auth-contract.json](auth-contract.json) 和 [cli-access.json](cli-access.json) 后，由 AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <目录中的精确slug>  --path /api/auth/me
```

可单次指定 `--profile` / `--expect-profile-id`，无需每次写默认员工名。带 JSON 的已授权请求用 `--method POST --body-file <业务请求.json>`；业务请求按原API合同及本Skill的授权和审批规则执行，权限由SaaS后端判定，无需增加本地接口/方法白名单。Cookie/JWT 由私有管道消费，不直接运行或重定向 `session run`，不复制浏览器凭据。

原路径为 `/api/auth/oidc/authentik/config` → `/login` → 后端 `/callback` → 前端 `/auth/oidc/authentik/callback?ticket=…` → `/exchange`。CLI 私有 Cookie jar 保持原会话，owner 从 config 取得 CSRF，携带原 Origin 和 X-OIDC-CSRF 换取平台原 JWT，再访问 `/api/auth/me` 核验 ENABLED、feishuUserId。

源码固定 [WEB/micro_app_platform@09641378](https://gitlab.addx.ai/WEB/micro_app_platform/-/tree/096413784b90e95f0157b1ca67b18860a507f312)。该版本仍要求真实飞书资料字段；独立 Agent 缺资料时明确失败，不模拟飞书属性。此路径是员工网页登录 JWT，不是 MCP online、chat 或服务身份 token，不能取代这些独立用途。

现有凭据优先级不变；无凭据的交互任务优先此 CLI 路由，显式选旧方式仍按原文档执行。CLI 失败不自动改用 PAT、密码、其他用户或旧 JWT。身份/环境不符、401/403、HTML 登录页、额外交互均停止，业务请求不自动重放。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

本批状态：共享协议、owner 配置与隔离测试见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。生产逐实例验收尚未完成，不把源码或本地通过当生产可用证明。
