# ReportPortal 成员核验

本流程的源码依据绑定到官方 `reportportal/service-api` commit [`5122ebd35e2307a40eca0f421a255ea5f8b02b97`](https://github.com/reportportal/service-api/tree/5122ebd35e2307a40eca0f421a255ea5f8b02b97)，对应 AddX 当前记录的 service-api 5.12.0。它描述源码行为，不证明线上部署完全匹配；账号状态和权限仍以获授权的当前 UI 回读为准。

## 核验与添加

1. 仅用可信的企业邮箱做精确查找。该源码中的 `GET /api/users/registration/info?email=...` 返回 `{"is":true}` 表示该邮箱匹配到用户记录；它不证明账号活跃。`false` 只表示该精确邮箱当前无匹配记录，不证明人员没有其他账号。
2. 经授权的 ReportPortal UI 使用同一精确邮箱打开 Invite User，核对返回的 login 和 name。姓名搜索或可分配用户列表为空不能证明账号不存在。项目已有成员跳过添加。
3. 对尚未加入的目标，仅按已确认名单中的角色添加；无特别授权时使用 `MEMBER`。失败即停止，不切换身份或改用其他匹配方式。
4. 添加成功或结果未知后，重新读取项目成员并按邮箱/login 对账；确认成员与角色后才记为完成。结果未知时先对账，不盲目重放。

源码中的项目用户建议搜索由 `rp.environment.variable.user.suggestions` 控制（该 commit 默认值为 `true`）；管理员始终使用建议搜索，其他角色在配置关闭时按 email 精确匹配。因此名称搜索、suggestion 或 assignable 列表为空都不能单独作为账号不存在的依据。AddX 线上该配置值未核验。

该源码核验不要求用户首次 SSO 登录；不要把首次登录设为通用添加前提。遵循 [saas-access.md](saas-access.md) 的凭据宿主注入、版本与 MCP 兼容门禁以及生产写入授权/回读要求；本 reference 不另立认证或 API 契约。不得在 Skill 中保存成员名单、邮箱或角色快照。
