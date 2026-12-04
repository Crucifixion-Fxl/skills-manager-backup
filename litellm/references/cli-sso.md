# LiteLLM 管理UI：统一 CLI 的原网页登录凭据

AI 先按本产品原有凭据优先级复用合法身份；缺凭据的本人访问从 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md) 安装/登录、默认profile和本人应用目录进入。使用真实应用slug，Employee只完成必要授权，不复制Token/Cookie。

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <本人目录中精确slug> --path /key/info
```

契约为 [auth-contract.json](auth-contract.json)、[cli-access.json](cli-access.json)，原凭据经私有管道消费；不输出认证头、Cookie或原登录响应。profile切换和Agent资格不能替代本产品实际用户/业务权限，401/403/身份不符停止，不自动换凭据或账号。

当前已确认 Cend prod-cn、staging-cn、staging-eu 配置为 Authentik：原 `/sso/key/generate` → IdP → `/sso/callback` → `token` Cookie。原UI JWT的 `key` claim是管理API真正使用的Bearer；共享处理从受信同源响应私有提取，并由原 `/key/info` 验 `info.user_id`，不把本地JWT解码当身份验证。缓存最长15分钟，原UI默认会话24小时；不保存刷新凭据。

`/key/info`原响应会回显key，消费端只投影 `user_id`，不能打印原响应。原`/models`模型清单是使用示例。其他响应的`key`字段也递归过滤；业务接口不维护本地白名单。服务VirtualKey、推理调用、预算/模型限制、管理写操作及原Cend接入方式保持独立；原生SSO本身按SaaS逻辑生成UI会话key，不宣称它是无限权限服务key。

依据 `DEV/litellm@a9fcf306023d96a4864d9b9c68d49b9a9bdfb3b9` 的三区sso/gateway配置、`ui_sso.py:1583–1692,2969–3023`、`useAuthorized.ts:16–50`、`key_management_endpoints.py:2980–3059`。`litellm.addx.live` tech部署尚未匹配该源码，不能跨实例套用。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

本轮脚本/隔离测试及真实运行分别记录，详见[完整交付清单](../../../../docs/requirements/485/saas-access-skill-delivery.md)。未验实例不冒充已支持。
