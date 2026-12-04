# 埋点平台：统一 CLI 获取原凭据

用户提出业务任务，由 AI 调用 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md) 处理安装、当前 profile、登录和当前身份的应用目录。已有有效凭据沿用原优先级；缺少旧凭据时走本条原网页登录路径。员工仅在必要时完成本人设备授权。选择当前目录中的精确 slug，不猜 ID。

读取 [auth-contract.json](auth-contract.json) 和 [cli-access.json](cli-access.json)，AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <当前目录中的slug>  --path /api/user/getCurrentUser
```

凭据仅通过已有 CLI 私有管道保存和消费，不打印、复制浏览器 Cookie 或导出到环境变量。默认沿用当前 profile，需要时单次 `--profile`/`--expect-profile-id`；切换后重读目录及本人。SSO、身份、401/403或资源失败明确停止，不用其他人/旧 Token兜底。

原 `/api/user/oidc/login` → Authentik → `/api/user/oidc/callback` → 原 HttpSession。配置未固定自定义 Cookie 名，因此公开原登录响应只发现 `JSESSIONID` 或 `SESSION` 名字，再走 CLI 私有 jar；未发现唯一匹配就停止，不猜或复用其他应用的 Cookie。

`/api/user/getCurrentUser` 须返回 `code=200`、`success=true`、数字 `data.userId`。原 LoginInterceptor 支持 PAT与Session并存；既有只读 Project Token、PAT、事件/Base/Context、工单、CI发布及审批门禁保留。原 OIDC 还要求已有真实飞书 union ID/应用/租户及唯一原角色，不能填模拟属性让独立 Agent 通过。

依据：`TRAC/tracker-management@1131ea9eb6dd520369a51f9864617bcaaef90dfe`，`OidcLoginController`、`OidcLoginServiceImpl:33–103`、`LoginInterceptor:27–49`、`LoginController:56–60`、`UserSessionInfo:15`、`Result:43–49`；部署声明是 prod-us-tech。源码不代替生产验证。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

生成入口、共享处理和安全边界见[统一接入契约](../../../security/authentik-saas-cli/references/owner-integration.md)，生产状态和完整清单见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。本批逐实例验证状态以交付记录为准，功能分支候选不等于正式插件更新。
