---
name: litellm
description: LiteLLM C 端网关（litellm-cend，多区域实例，源码 DEV/litellm）的实例与认证 owner，维护实例地址、管理 UI SSO、Virtual Key 生命周期和身份核验边界；用于查 LiteLLM C 端地址、登录或认证问题。业务接入命令和门禁见 litellm-cend-integration。
---

## 公司 CLI 原会话入口

无已配置合法凭据且需要本人访问时，读取 [CLI原登录与凭据处理](references/cli-sso.md)。AI按当前目录及该产品契约获取/核验原会话；现有API Key、原生CLI、业务审批、参数输出和权限保留。用途和实例限制以引用为准，新路线失败不换身份。

## Description

本 Skill 是 LiteLLM C 端 的认证与接入 SSOT。读取 [平台接入](references/saas-access.md)及 [认证事实](references/auth-discovery.json)，经 [web-access](../../agent-harness/web-access/SKILL.md)复用登录、Session/Token与人工验证；平台变化由 [platform-onboarding](../../agent-harness/platform-onboarding/SKILL.md)维护。

## 实例与当前 CLI 范围

本批核对源码 `a9fcf306023d96a4864d9b9c68d49b9a9bdfb3b9`：prod-cn、staging-cn、staging-eu 的 Cend 管理 UI 已配置 Authentik；统一 CLI 只适用于这三个声明目标，分别核验运行态，详见 [CLI原会话](references/cli-sso.md)。`litellm.addx.live` tech部署尚未匹配，不套用 Cend 合同。

下表保留旧源码 `3db5004` 的 US/EU 实例记录，不代表这些实例现在仍用同一 IdP，也不覆盖当前 staging-eu 配置。

| 环境 | 实例 | 管理 UI SSO |
|------|------|------|
| staging-us | `https://litellm-cend-staging-us.addx.live` | Casdoor `casdoor-us-staging.addx.live` |
| staging-eu | `https://litellm-cend-staging-eu.addx.live` | 旧快照未配置；本批源码已改 Authentik |
| prod-us | `https://litellm-cend-prod-us.addx.live` | Casdoor `casdoor-us.addx.live` |
| prod-eu | `https://litellm-cend-prod-eu.addx.live` | Casdoor `casdoor-eu.addx.live` |

业务调用的 API base 是 `<实例>/v1`。Ingress 均为 ALB 并标为办公网安全组；namespace 为 `staging-litellm-cend` / `prod-litellm-cend`。实例声明来自各自注明的源码快照；运行态以本批交付记录逐实例结果为准。

## Rules

1. 本 owner 唯一维护实例认证资料；消费者引用本 owner，不复制登录流程或另建 auth-profile。认证源码事实、fixture与实际平台验收分别记录，delegated不代表可执行统一provider。
2. 先核对环境、目标实例、部署版本、subject及资源权限。IdP登录不等于平台API授权，能查询不等于能写入。未知事实保持pending，不猜URL、Token或接口。
3. 公开平台优先本认证reference中的官方Skill/CLI/API与部署版本对应资料；内部平台按已记录源码commit和业务契约。OpenCLI仅补已证明的缺口，不复制公共完整API。
4. [litellm-cend-integration](../../development/litellm-cend-integration/SKILL.md)继续维护业务命令、参数和门禁；读写任务先取得本owner的访问能力再执行。所有写入沿用用户授权、前置检查、结果回读和清理要求，结果未知先对账。
5. 凭据私有注入，不输出到argv、日志、仓库或聊天；申请、轮换、撤销必须有对应授权，不因缺凭据扩大身份或权限。

6. 身份端点先核对部署版本、公开 schema 和实际返回源码，不能从较新文档推测 `/v2/user/info` 已存在。旧版 `/user/info` 省略 `user_id` 的管理员分支可能读取全实例团队和 Key；即使指定本人也可能返回完整 Key 与用户行，响应处理的“移除 hash”注释不能替代字段检查。客户端只投影邮箱、别名、角色并不能缩小服务端查询与下载范围；Token hash、密码字段和任意 metadata/config 都须先审查。传入某个用户 ID 不等于核验当前调用者。没有最小、服务端绑定的安全自身份读取契约时，标记 native 身份与权限未覆盖，不创建 Key、不枚举 Key、不把登录页成功或 JWT 本地解码算 API 身份 PASS；保留原生 Virtual Key/API/CLI 与网页登录并存的方法，优先让平台运维（按 [ops-escalation](../../delivery/cicd-developer/references/ops-escalation.md) 提请求）指明已有凭据及安全身份契约。认证缓存、告警和部署自定义 callback 与业务读取副作用分别记录。

## 平台服务协作

- 规划入口 `internal-apps` / `@internal-apps-desk`，专业分流 `model`。待正式绑定及验收。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
