---
name: gitlab
description: GitLab CI/MR/Issue平台唯一登录与能力入口，维护实例、身份权限、Token生命周期和官方工具路由；用于登录恢复、认证检查、仓库权限申请与提权指引及路由平台读写任务，业务Skill共享本owner的认证契约。
---

## 公司 CLI 原会话入口

无已配置合法凭据且需要本人访问时，读取 [CLI原登录与凭据处理](references/cli-sso.md)。AI按当前目录及该产品契约获取/核验原会话；现有API Key、原生CLI、业务审批、参数输出和权限保留。用途和实例限制以引用为准，新路线失败不换身份。

## Description

本 Skill 是 GitLab CI/MR/Issue 的认证与接入 SSOT。读取 [平台接入](references/saas-access.md)及 [认证事实](references/auth-discovery.json)，经 [web-access](../../agent-harness/web-access/SKILL.md)复用登录、Session/Token与人工验证；平台变化由 [platform-onboarding](../../agent-harness/platform-onboarding/SKILL.md)维护。

## Rules

1. 本 owner 唯一维护实例认证资料；消费者引用本 owner，不复制登录流程或另建 auth-profile。认证源码事实、fixture与实际平台验收分别记录，delegated不代表可执行统一provider。
2. 先核对环境、目标实例、部署版本、subject及资源权限。IdP登录不等于平台API授权，能查询不等于能写入。未知事实保持pending，不猜URL、Token或接口。
3. 公开平台优先本认证reference中的官方Skill/CLI/API与部署版本对应资料；内部平台按已记录源码commit和业务契约。OpenCLI仅补已证明的缺口，不复制公共完整API。
4. [gitlab-mr](../gitlab-mr/SKILL.md)继续维护业务命令、参数和门禁；读写任务先取得本owner的访问能力再执行。所有写入沿用用户授权、前置检查、结果回读和清理要求，结果未知先对账。
5. 凭据私有注入，不输出到argv、日志、仓库或聊天；申请、轮换、撤销必须有对应授权，不因缺凭据扩大身份或权限。

### CLI OAuth 前置核验

优先使用已验证的原生 CLI 凭据；需要新 OAuth 登录时，先检查当前二进制的 `auth login --help` 是否实际支持 Web/Device，不因在线文档已有 `--device` 就把旧版本当成支持。自建 GitLab 的 device flow 还要核对服务端版本及已注册公共 OAuth 应用的 client ID、grant 和权限；client ID 不是访问 Token，不能拿 PAT 代替它。没有已批准的应用时，记录前置条件，不自动创建 OAuth 应用或管理凭据。

远端原生 CLI 直连、远端租约调用本机 CLI 与网页会话是不同模式，分别记录实测结果；租约成功不证明远端已安装 CLI 或独立 OAuth 登录成功。任务临时 CLI/配置/凭据与已有配置隔离；只读调用核验当前用户及明确目标资源，随后按本次授权清理。官方前置条件见 [GitLab CLI authentication](https://docs.gitlab.com/cli/authentication/)，仍以安装版本和目标实例实际行为为准。

### 复用成熟 CLI 认证

已有可用 glab CLI、SSH 或开发环境认证时，优先用现有原生路径核验身份并读取目标资源；不为了统一验收流程反复网页登录或强制重新 OAuth。Device OAuth 用于确实需要新增登录的场景，缺新流程前置条件不阻断已经实测可用的认证方式。远端模式仍需实际远端消费证据，不能只凭本机成功推断。

**显式绑定实例：** 在非公司 Git 仓库目录、没有 Git remote 的目录，或跨仓操作时，`glab api` 可能使用默认 host（例如 `gitlab.com`），即使参数中填写了公司项目路径也不会自动切换实例。针对公司实例使用 `glab api --hostname gitlab.addx.ai user`，核验当前用户后，再对目标项目使用相同的 `--hostname gitlab.addx.ai`。不得把其他 host 的 429、认证或资源错误当作公司实例的结果；host 或身份未核实时先纠正目标，再做业务读写。不要打印 token 或更改全局默认 host。

**JSON 请求体：** 2026-11-10 在 `gitlab.addx.ai` 使用 `glab 1.114.0` 向 Issue notes 端点 POST 时，`--input` 读取 JSON 文件但未显式指定 Content-Type 返回了 HTTP 415；同一端点补上 `--header 'Content-Type: application/json'` 后成功并回读。此记录不推断其他端点或 CLI 版本的行为；按目标 API 要求选择媒体类型。已授权创建评论时，`encoded_project` 是已核验项目的 URL 编码路径，`issue_iid` 是 Issue IID，`issue_note_json_file` 是任务临时 JSON 文件：

```bash
glab api --hostname gitlab.addx.ai --method POST \
  --header 'Content-Type: application/json' --input "$issue_note_json_file" \
  "projects/$encoded_project/issues/$issue_iid/notes"
```

不要在请求文件或日志中泄露凭据。写入失败或结果未知时先回读目标并核对任务标记及实际状态，再决定是否重试，避免重复创建；415 不代表其他接口、身份或内容的错误都能通过加 header 解决。

远端缺少官方 CLI 而已有获准复用的原生凭据时，可在任务独立临时目录安装对应系统/架构的官方固定版本，核对官方 release checksum，再将凭据只通过加密 stdin 和进程环境注入。隔离 CLI 配置目录，不复制用户凭据配置、不执行 auth login 写入；实际远端核验身份和明确资源，结束删除仅本任务 binary/config 并清理私有内存。此模式是远端原生 CLI 的既有凭据消费，不能宣称新的 Device OAuth 登录已通过。

远端缺 CLI 时，在任务授权范围内可使用受限本机 CLI 租约，核验同一目标结果并清理。此模式与直接远端 CLI、原生 HTTP 消费分别报告；长期原有凭据保留，仅清理本任务临时租约及私有副本。

### 仓库权限申请与提权

用户说“仓库打不开 / 403 / 404”“申请 GitLab 权限”“提升到 Developer”时，读取
[权限申请指引](references/access-requests.md)。先核验本人身份和用户给出的目标，区分
未登录、原生可申请、已有待审批申请、不可见私有项目和已有成员提权。

已验证部署公司的GitLab扩展原生审批服务、统一A版本及真实消息链路后，按 [服务申请流程](references/native-access-service.md)，
通过本人飞书消息提交，由服务查询 GitLab 管理者并创建或签实例；Skill 不直接创建审批或指定审批人。
服务部署/通道未验证时明确该缺口，再判断原生请求或负责人交接，不编造已上线。

符合实例条件时，经用户授权使用本人 `glab api` 提交原生 access request；原生请求不支持
选择目标角色、原因和期限，不等于已授权。不可见私有项目与已有成员提权进入负责人审批交接，
不换管理员身份绕过。申请受理、审批通过、权限实际生效分别报告；批准后用申请人身份验证原操作。
申请、批准、实际生效分别回读。运行状态以当前部署和真实通道证据为准，错误页入口不在本期范围。

## 平台服务协作

- Buzz **gitsecops** · `@gitsecops-desk`。GitLab、共享 CI、Runner、缓存、CICD 接入与部署平台问题。
- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
