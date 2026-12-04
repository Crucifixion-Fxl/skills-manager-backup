# Argo CD：统一 CLI 获取原凭据

用户提出业务任务，由 AI 调用 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md) 处理安装、当前 profile、登录和当前身份的应用目录。已有有效凭据沿用原优先级；缺少旧凭据时走本条原网页登录路径。员工仅在必要时完成本人设备授权。选择当前目录中的精确 slug，不猜 ID。

读取 [auth-contract.json](auth-contract.json) 和 [cli-access.json](cli-access.json)，AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <当前目录中的slug>  --path /api/v1/session/userinfo
```

凭据仅通过已有 CLI 私有管道保存和消费，不打印、复制浏览器 Cookie 或导出到环境变量。默认沿用当前 profile，需要时单次 `--profile`/`--expect-profile-id`；切换后重读目录及本人。SSO、身份、401/403或资源失败明确停止，不用其他人/旧 Token兜底。

从当前应用目录选择具体 Argo 实例。登录前读取公开 `/api/v1/settings`，仅在 `oidcConfig.issuer` 的 origin 是 `https://authentik.addx.live` 时继续；Casdoor、Dex或其他 issuer 不使用本契约，原官方 `argocd login --sso --grpc-web` 仍保留。已只读确认 SG DevOps 的 issuer 是 Authentik。

原 `/auth/login` → 服务端 `/auth/callback` → 原 `argocd.token` Cookie；`/api/v1/session/userinfo` 必须 `loggedIn=true` 且 username非空，再读应用/资源树/项目的原 JSON API。通用入口不限制业务接口列表；sync/rollback/delete等仍遵循原运维审批、SaaS执行权限和结果核验。

依据：[固定上游授权码回调](https://github.com/argoproj/argo-cd/blob/v2.14.11/util/oidc/oidc.go#L335-L418) 和 `server/session/session.go`。SG公开settings只证明认证配置，不等于真实用户或资源已验收。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

生成入口、共享处理和安全边界见[统一接入契约](../../../security/authentik-saas-cli/references/owner-integration.md)，生产状态和完整清单见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。本批逐实例验证状态以交付记录为准，功能分支候选不等于正式插件更新。
