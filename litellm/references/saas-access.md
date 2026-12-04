# LiteLLM C 端 接入与认证

统一CLI原会话路线见 [cli-sso.md](cli-sso.md)，原API/CLI身份保留；当前实例认证方式不只取旧扫描摘要。

平台 owner：`litellm`。认证正本：[auth-discovery.json](auth-discovery.json)；执行配置：[auth-profile.json](auth-profile.json)。日常认证由 [web-access](../../../agent-harness/web-access/SKILL.md)协调，首次或变化由 [platform-onboarding](../../../agent-harness/platform-onboarding/SKILL.md)更新本 owner。

旧实例快照（源码 `https://gitlab.addx.ai/DEV/litellm` commit `3db5004`，不作为当前 IdP 判断）：`https://litellm-cend-staging-us.addx.live`、`https://litellm-cend-staging-eu.addx.live`、`https://litellm-cend-prod-us.addx.live`、`https://litellm-cend-prod-eu.addx.live`；业务 API base 为 `<实例>/v1`，服务认证是 Bearer Virtual Key。管理 UI 走 Casdoor SSO（staging-us `casdoor-us-staging.addx.live`，prod-us `casdoor-us.addx.live`，prod-eu `casdoor-eu.addx.live`；staging-eu 源码未配置 SSO）。Ingress 标为办公网安全组。本批源码 `a9fcf306023d96a4864d9b9c68d49b9a9bdfb3b9` 已确认 prod-cn、staging-cn、staging-eu 的 Authentik 配置；当前 CLI 范围和逐实例运行结果见 cli-sso 与交付记录，旧 web-access profile 不自动变成已验收。

业务命令和现有门禁仍由 [litellm-cend-integration](../../../development/litellm-cend-integration/SKILL.md)承担。本平台 owner 保存实例、登录/Token、身份权限和官方能力路由；业务消费者不复制认证事实。已有 CLI/客户端属于原实现，调用前读取本 owner 的认证契约。

只有 source 证据时保持 delegated/runtime pending；未验证部署版本、身份和资源权限不能宣称已接入。申请/撤销凭据或业务写入沿用本次明确授权及原业务门禁，未知结果先对账，不自动重放。凭据仅私有注入，不写仓库、日志、argv或聊天。
