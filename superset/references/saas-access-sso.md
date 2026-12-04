# 员工 CLI 原 SSO 与业务请求

适用于员工电脑、开发机和Agent环境；未安装CLI时由AI先调用通用CLI Skill完成安装。安装与身份选择见 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md)。Go CLI 0.6.2已正式发行；本轮Superset客户端限制清理仍是未提交候选，需分发后按实际版本验收。既有JWT/login2仅保留为明确选择的旧入口。

## 员工使用效果

员工直接向Agent提出“查看某个Superset看板”的请求，Agent自动检查CLI及当前登录态；需要时安装并发起设备授权，员工只完成本人授权。Agent 从 `saas-access apps` 当前身份目录选择已获准的 Superset slug，调用本 owner 的业务入口；默认沿用当前 profile，用户不填写契约路径、不复制 Cookie。

```text
python3 <已安装Superset Skill>/scripts/saas_access_request.py \
  --application <当前目录中的Superset-slug> --path /api/v1/dashboard/<看板ID>
```

命令由 Agent 执行。仅需指定身份时加 `--profile <已登记名称>`，不会修改持久当前项；隔离开发配置显式加 `--config-mode custom`。原身份检查使用 `--path /api/v1/me/`。默认业务调用使用`saas_access_request.py`；`saas_access_read.py`只保留旧GET命令和输出兼容，也接受其他合法相对API路径，不再维护本人/看板路径名单。POST/PATCH/PUT/DELETE使用通用入口。

## 内部流程与职责

1. 业务脚本私有调用 `session run --application ... --contract <owner自动定位的auth-contract.json>`，不把其 stdout/stderr 写进聊天或日志。
2. CLI 从实时目录检查准入、固定本 profile/代次及本地认证代码快照，执行 `saas_access_auth.py` 的 Acquire。
3. 认证脚本请求原 `/login/authentik`；CLI 内部走 Authentik 原授权流程，Superset 原 `/oauth-authorized/authentik` 校验 state/PKCE 并颁发自己的 `session` Cookie。CLI 不持有 SaaS client secret，不从员工浏览器读取 Cookie。
4. CLI 在仅有候选 SaaS 凭据的独立上下文执行 Validate，脚本请求原 `/api/v1/me/`，返回原本地整数用户 ID。缓存命中也验证；换成另一用户立即拒绝。
5. Superset原`session` Cookie由CLI保存在按profile隔离的SaaS会话文件中（0700目录/0600文件及所有者检查），仅通过私有管道交给业务脚本；与Agent机器认证凭据文件分开，完整存储和信任边界见 [CLI文件说明](../../../security/authentik-saas-cli/references/usage.md#session与文件)。脚本拒绝重定向，仅请求选定origin；GET兼容命令复用相同的身份探测与私有消费处理，向 Agent 输出业务 JSON 或固定错误；原授权仍由 Superset 判断。

`auth-contract.json` 按 Superset 产品族共享登录路径、Cookie 名和用户字段，不复制 US/EU 实例表。新实例先接入 Authentik 并按其策略进入目录；不匹配本契约或协议不同的实例明确拒绝，须 owner 验证后更新规则。

## 错误与边界

应用准入拒绝保留退出码 5，原身份错配保留 6，上下文变化保留 7；仅转发认可的固定错误码，未知输出/依赖失败固定报错，不回显原认证数据。原资源返回 403/404 仍为拒绝或不存在，不通过反复登录取权。应用额外同意/MFA、过期或不兼容流程明确提示，不自动借用旧 JWT/login2、其他 profile 或浏览器状态。

2026-11-23 的隔离测试使用非管理员员工及 Superset Gamma 用户，原允许/拒绝看板与直接使用原会话的结果一致。未修改 SaaS 服务端；这不是生产发布、真人飞书认证、Agent/代登录、完整续期/退出或所有 Superset API 已支持的证明。

本接线支持员工、Agent机器profile和员工代登录后的身份；先核对原本人信息再取获批看板。可用--cli固定命令、--expect-profile-id固定ID。CLI正式0.6.2已发行，当前owner接线需按候选版本另验，不复用旧结果冒充生产通过。

历史生产验证（本次客户端限制清理之前）：正式Go CLI0.6.2、当时的owner和本人员工profile通过原SSO，原本人接口、看板760/740详情及重复本人校验均返回200；没有修改线上配置或使用旧JWT/浏览器Cookie。先前interaction_required未稳定复现，原因未确认；此结果不替代新机器首次授权、其他员工、机器Agent或代登录的实际验收。也不证明本次客户端限制清理候选已完成生产回归。

## 共享处理维护

原 Cookie/身份/看板 GET 行为保留；认证入口由统一共享源码生成，字段由本 owner 的 auth-contract.json 声明，见[接入契约](../../../security/authentik-saas-cli/references/owner-integration.md)。默认业务请求使用下节通用入口与原CSRF；GET兼容命令复用同一消费层，避免维护另一套Cookie/身份处理或业务路径名单。

## 业务 API 与上层 Skill

原 `saas_access_read.py` 命令/输出保持兼容。新增 `saas_access_request.py` 私有消费原 Cookie，按Superset原API和本Skill的操作授权、审批规则消费业务请求，不再维护业务接口或方法白名单；业务权限由Superset检查。原CSRF与会话Cookie轮换在进程内处理，POST/PATCH/PUT/DELETE自动取得CSRF并携带Referer。`cli-access.json`仅保留身份、CSRF和响应适配；本轮删除新增的`request_policy.py`本地SQL权限判断。

AI 可按当前目录的精确 slug（`--application`）或唯一目标 origin（`--origin`）选择实例；多候选必须明确选择。JSON body 用 `--body-file` 传业务字段，凭据不放在此文件。`saas_access_sql.py`是SQL Lab参数/结果适配器：将SQL原文与选定数据库、schema、queryLimit传给Superset，不筛选SQL关键词、注释、语句条数或自行改写SQL。支持什么语法及能否执行，由Superset和数据库判断；AI仍须遵守用户授权及分析任务的数据范围、分区和脱敏规则。

已有上层脚本无需改命令参数：SLA/云成本分析由 AI 设置 `SUPERSET_AUTH_MODE=cli` 后执行原脚本，即转到 owner 的 `saas_access_sql.py`，输出仍按原 rows/SLA 摘要格式。没有此变量时继续原认证分支；不自动回退或覆盖其旧配置。周期报告、SLA metric、数据分析等直接引用 owner 的同一私有 API，不各写一套登录。

新 SQL helper 的数据库 ID 由业务配置或已核验的数据库列表选定；不自动挑第一项。同步请求上限120秒，超时/未知结果不自动重放。更长查询继续按原 Skill 的 runAsync/query/results 三步执行；统一入口提供这些原 API，但不把提交成功当结果成功。

兼容原SLA `--limit`：原样作为Superset的`queryLimit`请求字段传入，不改动SQL文本，也不额外封顶1000；省略时仍默认1000。查询实际返回行数/资源限制还受服务端配置影响。云成本CLI分支不再传`--select-only`；该旧参数仅保留调用兼容，使用时提示已弃用，不在本地限制SQL类型。原JWT分支及其既有分析工具不在本次改动范围，目标URL仍按原环境变量/受保护配置文件优先级读取。

业务请求与配置职责见[统一请求职责](../../../security/authentik-saas-cli/references/owner-integration.md#业务请求与权限)。新增API不需登记白名单；分析任务默认只读和有界查询；用户明确授权的业务操作按原接口执行。看板/图表变更确认、审批及结果核对规则保持，未验证的接口协议不报已支持。
