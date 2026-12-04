# GitLab：统一 CLI 的原网页登录凭据

AI 先按本产品原有凭据优先级复用合法身份；缺凭据的本人访问从 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md) 安装/登录、默认profile和本人应用目录进入。使用真实应用slug，Employee只完成必要授权，不复制Token/Cookie。

```bash
python3 <本Skill>/scripts/saas_access_request.py \
  --application <本人目录中精确slug> --path /api/v4/user
```

契约为 [auth-contract.json](auth-contract.json)、[cli-access.json](cli-access.json)，原凭据经私有管道消费；不输出认证头、Cookie或原登录响应。profile切换和Agent资格不能替代本产品实际用户/业务权限，401/403/身份不符停止，不自动换凭据或账号。

当前公司 `/users/sign_in` 原页面提供 POST `/users/auth/openid_connect` 表单，GET 同路径为404。共享处理读取原表单隐藏 CSRF，缺少隐藏值时仅读取明确声明的原 `csrf-token` meta字段，携带同一私有 jar POST原表单，再由 CLI 走 Authentik 授权码及原回调，取得 `_gitlab_session`。不读密码字段、不导入员工浏览器 Cookie。

[官方API认证合同](https://docs.gitlab.com/api/rest/authentication/#session-cookie)支持原Session Cookie；`/api/v4/user` 的正整数id核验本人，再按原API调用项目/MR/Issue/CI等功能。现有 glab、PAT/OAuth、CI_JOB_TOKEN、仓库成员权限及MR/Issue写操作审批/CSRF流程保留；通用入口不额外限定为只读；不用Cookie给glab伪造PAT，也不在SSO失败后切管理员。

业务请求遵循[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)：保留原身份、实例/目标、CSRF及凭据用途约束，由SaaS判断业务权限。新增API不需登记本地白名单；接口的额外CSRF/crumb、请求格式或非JSON响应仍按产品实际协议验证，未验能力不报已支持。

本轮脚本/隔离测试及真实运行分别记录，详见[完整交付清单](../../../../docs/requirements/485/saas-access-skill-delivery.md)。未验实例不冒充已支持。
