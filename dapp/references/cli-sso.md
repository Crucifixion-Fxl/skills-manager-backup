# 新版 dapp：统一 CLI 获取原凭据

用户提出业务任务，由 AI 调用 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md) 处理安装、当前 profile、登录和当前身份的应用目录。已有有效凭据沿用原优先级；缺少旧凭据时走本条原网页登录路径。员工仅在必要时完成本人设备授权。选择当前目录中的精确 slug，不猜 ID。

读取 [Micro App 认证正本](../../../development/micro-app/references/auth-contract.json) 和 [cli-access.json](cli-access.json)，AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <当前目录中的slug> --environment us --path /api/current
```

凭据仅通过已有 CLI 私有管道保存和消费，不打印、复制浏览器 Cookie 或导出到环境变量。默认沿用当前 profile，需要时单次 `--profile`/`--expect-profile-id`；切换后重读目录及本人。SSO、身份、401/403或资源失败明确停止，不用其他人/旧 Token兜底。

只适用于 `DATA/dapp` 的 MicroAuth 部署，声明目标 `https://dapp-us.addx.live`。直接引用 Micro App 唯一认证契约和原 JWT 缓存，按当前员工目录选择生产微应用平台应用，不各写一套 OIDC。

先核平台 `/api/auth/me`，再核 dapp `/api/current` 的 A4x成功状态及非空 `result.data.email` 与平台 email一致；源码 user_id/open_id 可空，不能凭空选择其中一个当 Agent 主体。随后仅向已声明目标发送同一 Bearer，保留原业务权限与回读。旧 `dapp-api.addx.live` / `DATA/dbt` 的网页 Session与独立JWT不套此链；旧 DAPP_TOKEN、SLA API和现有前端用途原样保留。

依据：`DATA/dapp@dd33f433311a7a6c313916a4faa8916756180670` 的 `app.py:92,101–112`、`api/base.py:33–49`、`schemas/response/base.py:6–36`、`docs/deployment/micro-app-platform.md:64–84`。部署声明镜像仍是6e6425fd…，尚未完成运行版本匹配；先只读身份核验，不把新master合同套到旧实例。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

生成入口、共享处理和安全边界见[统一接入契约](../../../security/authentik-saas-cli/references/owner-integration.md)，生产状态和完整清单见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。本批逐实例验证状态以交付记录为准，功能分支候选不等于正式插件更新。
