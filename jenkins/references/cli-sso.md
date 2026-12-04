# Jenkins：统一 CLI 获取原凭据

用户提出业务任务，由 AI 调用 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md) 处理安装、当前 profile、登录和当前身份的应用目录。已有有效凭据沿用原优先级；缺少旧凭据时走本条原网页登录路径。员工仅在必要时完成本人设备授权。选择当前目录中的精确 slug，不猜 ID。

读取 [auth-contract.json](auth-contract.json) 和 [cli-access.json](cli-access.json)，AI 执行：

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <当前目录中的slug>  --path /whoAmI/api/json
```

凭据仅通过已有 CLI 私有管道保存和消费，不打印、复制浏览器 Cookie 或导出到环境变量。默认沿用当前 profile，需要时单次 `--profile`/`--expect-profile-id`；切换后重读目录及本人。SSO、身份、401/403或资源失败明确停止，不用其他人/旧 Token兜底。

当前确认的实例是 `https://jenkins-next.addx.live`，原 `/securityRealm/commenceLogin?from=/` 实际跳 Authentik，原 `/securityRealm/finishLogin` 建立 Session。Cookie 名带实例后缀，先仅从公开原登录响应识别 `JSESSIONID.<suffix>` 的名字，再生成临时自包含契约；不导入匿名 Cookie 值，不固定历史后缀。正式登录仍由 CLI 的私有 Cookie jar 完成。验证 `authenticated=true`、`anonymous=false` 与稳定 name。

通用入口按原授权消费JSON Job/Build等API，不维护业务接口白名单；consoleText/持续日志流继续原 Jenkins 路线，不能将未处理的文本当 JSON 成功。GET 不取 crumb；已有 Basic/API Token、原生 CLI及写操作的 crumb/授权/结果核对保留。旧 Jenkins 的 LDAP/其他 realm 不能自动当作 Authentik 实例。

依据：公司 Authentik 原部署契约；OIC 插件 `3f5f201de5dc`、`OicSecurityRealm.java:974–990,1282–1308`，core `WhoAmI.java:41–52`；本轮匿名只读确认 Next 的302及 Cookie 名，未完成真实本人登录。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

生成入口、共享处理和安全边界见[统一接入契约](../../../security/authentik-saas-cli/references/owner-integration.md)，生产状态和完整清单见[交付记录](../../../../docs/requirements/485/saas-access-skill-delivery.md)。本批逐实例验证状态以交付记录为准，功能分支候选不等于正式插件更新。
