# Troubleshooting：统一 CLI 入口

AI 执行安装、profile、本人/Agent 登录及当前身份应用目录，通用步骤见 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md)。默认沿用当前 profile；只在用户要求时切换或单次指定。无有效登录时展示新设备授权链接，由本人完成授权，远程开发机无需浏览器。

从当前用户目录选唯一应用及其真实 slug/入口，不另维护应用目录。读取 [Micro App 唯一认证契约](../../../development/micro-app/references/auth-contract.json) 和 [cli-access.json](cli-access.json) 后，由 AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <目录中的精确slug> --environment staging-us --path /api/current
```

可单次指定 `--profile` / `--expect-profile-id`，无需每次写默认员工名。带 JSON 的已授权请求用 `--method POST --body-file <业务请求.json>`；业务请求按原API合同及本Skill的授权和审批规则执行，权限由SaaS后端判定，无需增加本地接口/方法白名单。Cookie/JWT 由私有管道消费，不直接运行或重定向 `session run`，不复制浏览器凭据。

Authentik 目录中选择生产 Micro App Platform 应用（不是直接选择 Troubleshooting API 域名），复用 [micro-app](../../../development/micro-app/SKILL.md) 的原 JWT 链路。`us`、`eu`、`staging-us`、`staging-eu` 四个目标在 cli-access.json 精确限制；平台 JWT 不保证被四个部署全部接受。

每次先核验平台 `/api/auth/me`，再以同一 JWT 请求所选环境 `/api/current`。HTTP 200、业务成功标记、userid 和 email 均须匹配：userid 是可信平台邮箱前缀，不是 Authentik UID 或平台 feishuUserId。随后才调用业务 API。不借其他环境的成功跳过目标验证。

API 的参数和写入条件继续按目标 OpenAPI、本 Skill 及原 [auth_flow.md](auth_flow.md) 执行。`--body-file` 只装业务 JSON，不装 Token；脚本不输出或导出 JWT。旧 `TROUBLESHOOTING_TOKEN`/PAT/get_token.mjs 全部保留。

现有凭据优先级不变；无凭据的交互任务优先此 CLI 路由，显式选旧方式仍按原文档执行。CLI 失败不自动改用 PAT、密码、其他用户或旧 JWT。身份/环境不符、401/403、HTML 登录页、额外交互均停止，业务请求不自动重放。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

本批状态：共享协议、owner 配置与隔离测试见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。生产逐实例验收尚未完成，不把源码或本地通过当生产可用证明。
