---
name: rerun-hub
description: Rerun Hub平台唯一登录与能力入口，维护实例、身份权限、Token生命周期和官方工具路由；用于登录恢复、认证检查及路由平台读写任务，业务Skill共享本owner的认证契约。
---

## Description

本 Skill 是 Rerun Hub 的认证与接入 SSOT。读取 [平台接入](references/saas-access.md)及 [认证事实](references/auth-discovery.json)，经 [web-access](../../agent-harness/web-access/SKILL.md)复用登录、Session/Token与人工验证；平台变化由 [platform-onboarding](../../agent-harness/platform-onboarding/SKILL.md)维护。

## Rules

1. 本 owner 唯一维护实例认证资料；消费者引用本 owner，不复制登录流程或另建 auth-profile。认证源码事实、fixture与实际平台验收分别记录，delegated不代表可执行统一provider。
2. 先核对环境、目标实例、部署版本、subject及资源权限。IdP登录不等于平台API授权，能查询不等于能写入。未知事实保持pending，不猜URL、Token或接口。
3. 公开平台优先本认证reference中的官方Skill/CLI/API与部署版本对应资料；内部平台按已记录源码commit和业务契约。OpenCLI仅补已证明的缺口，不复制公共完整API。
4. [rerun-hub-data](../../data/rerun-hub-data/SKILL.md)继续维护业务命令、参数和门禁；读写任务先取得本owner的访问能力再执行。所有写入沿用用户授权、前置检查、结果回读和清理要求，结果未知先对账。
5. 凭据私有注入，不输出到argv、日志、仓库或聊天；申请、轮换、撤销必须有对应授权，不因缺凭据扩大身份或权限。

## 任务路由

- 按功能查方法、路径、operationId 和审批、工作流、Buzz 回读步骤，见[发布版 API 索引](references/release-api.md)。

- 控制台生成的「用 rerun-hub skill」指令走[控制台动作](references/saas-access.md#控制台动作)。
- SDK 查询、导出与训练走 [rerun-hub-data](../../data/rerun-hub-data/SKILL.md)。
- RRD 上传、下载及冒烟验收走 [rerun-hub-roundtrip](../../data/rerun-hub-roundtrip/SKILL.md)，按其环境表判定区域能力。

## 平台服务协作

- Buzz **Rerun** · `@rerun-dev`。Rerun Hub 接入、上传或读回问题及工具需求。
- 规划入口 `data` / `@data-desk`，专业分流 `collect`。待正式绑定及验收。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
