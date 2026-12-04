---
name: sre-agent
description: >-
  告警分析处理自动化。Dispatcher 轮询 PagerDuty，关联告警，派发 Investigation/Execution subagent，
  两阶段飞书通知，L4 审批执行，L5 自动修复。在 agent 会话里用 cron 运行，不是线上 Go 服务 DEV/sre-agent。
  当用户明确要启动、查看或停止本 skill 的告警自动化（"启动告警自动化"、"start alert automation"、"/sre-agent status"）时使用。
  只是询问 sre-agent 项目、代码或线上服务时不要启动轮询。
argument-hint: "[status | start | stop | debug]"
---

平台认证与接入唯一正本：[pagerduty](../../observability/pagerduty/SKILL.md)。本流程保留业务授权与执行门禁，不复制登录或 Token 申请方式。


# sre-agent (Alert Automation)

## Description

告警分析处理自动化系统。覆盖 L1（分析）到 L5（自动修复）。

**与线上服务的关系**：本 skill 是在 agent 会话里由 cron 驱动的流程，不是线上服务。线上的 sre-agent 是另一套 Go 服务（仓库 `https://gitlab.addx.ai/DEV/sre-agent`，PagerDuty → 飞书诊断报告），有自己的部署和配置。有人问 sre-agent 项目、代码或线上行为时，读该仓库回答，不要启动本 skill 的轮询：两套同时轮询 PagerDuty 会重复处理告警、重复发飞书卡片。

## 启动

根据 `$ARGUMENTS` 路由：

| 输入 | 动作 |
|------|------|
| `status` / 默认 | 读取 .sre-agent 展示当前状态（只读，不启动 cron） |
| `start` | 仅在用户显式给出 `start` 时执行：初始化状态 + 启动 cron 轮询。启动前向用户确认环境变量已就绪，并确认不会与线上服务重复处理同一批 PagerDuty 告警 |
| `stop` | 取消 cron |
| `debug` | Debug 模式：设置 env + reset 状态 + 启动 cron（与生产相同执行模型） |

## 启动流程

1. 读取 `references/dispatcher-loop.md`，严格遵循
2. 初始化状态目录（调用 `scripts/state_manager.py`）
3. CronCreate: `*/1 * * * *`，每分钟执行 dispatcher loop；每轮命令为 `python3 scripts/dispatcher_loop.py --state-dir .sre-agent`

## Debug 模式

Debug 模式与生产共享完全相同的执行模型（cron 驱动、subagent 后台派发、状态管理、超时检测、review 流程、execution 流程）。区别仅通过 `SRE_AGENT_DEBUG=true` 环境变量控制：

- PD poll：`limit=1, statuses=["triggered","acknowledged"]`
- 飞书通知：发送到 debug webhook（`ONCALL_FEISHU_WEBHOOK_URL_DEBUG`）

### 前置条件

- 环境变量 `PAGERDUTY_API_TOKEN` 已设置
- 环境变量 `ONCALL_FEISHU_WEBHOOK_URL_DEBUG` 已设置
- 环境变量 `ONCALL_FEISHU_WEBHOOK_SECRET_DEBUG` 已设置

如果缺少任一环境变量，报错并终止。

### 启动步骤

1. `python3 scripts/state_manager.py --state-dir .sre-agent-debug init`
2. 启动 cron（与生产相同）：CronCreate `*/1 * * * *`，每轮命令把开关写在命令本身：`SRE_AGENT_DEBUG=true python3 scripts/dispatcher_loop.py --state-dir .sre-agent-debug`

不要只在当前 shell 里 `export SRE_AGENT_DEBUG=true`：shell 状态不一定跨 cron 轮次保留，丢失后该轮会按生产模式拉取 PagerDuty 并发到生产 webhook。

### 与生产的区别

- 状态目录：`.sre-agent-debug/`（不影响生产状态 `.sre-agent/`）
- PD poll：仅获取 1 条 triggered/acknowledged 告警
- 飞书通知：发送到 debug webhook
- 其余逻辑与生产完全一致

### 停止

与生产相同：取消 cron

## Rules

### Incident Issue lifecycle

- **契约不变**：新告警组创建后，紧急可逆缓解不等待建单；在首个安全检查点、任何持久修复/RCA final/关闭声明前，必须按 [`gitlab-issue-sop` 生命周期契约](../../collaboration/gitlab-issue-sop/references/lifecycle-binding.md) 创建或复用 open、assigned Incident Issue，并将 `cg_id`、PagerDuty IDs 与 environment 写入 binding；调查、审批、执行、回滚和恢复证据写回该 Issue 或其子 Task 并回读。
- **自动化缺口**：`dispatcher_loop.py` 目前不会自动建单或绑定，也不会自动执行上面的门禁；L5 分支产生 `dispatch_execution` 时不校验 binding。因此门禁由执行者手动执行：派发或执行持久修复、写 RCA final、声明关闭前，先确认 binding 存在且 Issue 为 open + assignee；确认不了就保留 `ISSUE_BINDING_UNVERIFIED`，只做紧急可逆缓解，停止持久修复、RCA final 和关闭声明。不要声称这一步已由 dispatcher 保证。
- 通知发送成功、自动修复退出码 0 或告警消失都不等于事故关闭。

### 两层架构

- `scripts/dispatcher_loop.py`（Python）处理所有确定性逻辑：poll PD、告警关联、状态管理、飞书通知、产出物检测
- LLM cron 只执行 action plan 中的 subagent 派发（需要 Agent tool 的操作）
- Subagent 只写产出文件（report.yaml / result.json / pattern_candidate.yaml），不更新状态，不发通知

### Dispatcher 职责边界

**dispatcher_loop.py 做**：
- Poll PagerDuty
- 告警关联（故障实体匹配 + 复发检测）
- 状态管理（create_cg、complete_cg、更新 approval status）
- 飞书通知（Phase 1、Phase 2、审批卡片、执行结果）
- 产出物检测（report.yaml、result.json、pattern_candidate.yaml）
- 审批状态轮询（飞书审批 API）
- 输出 action plan（JSON）

**LLM cron 做**：
- 运行 dispatcher_loop.py
- 读 action plan，对每个 action 用 Agent tool 派发 subagent。**严禁先用 Read 读 `prompt_file` 再把全文作为 prompt 参数透传** —— 这会让 dispatcher LLM 把 20~40KB 的 prompt 作为输出 token 再吐一遍（Opus 输出速度 ~50 tok/s，单次派发 2~4 分钟，一轮多个派发就会塞爆 cron interval）。正确做法是用 wrapper prompt 让 subagent 自己 Read：

  ```
  Agent(
    description: "Investigate CG-{id}" / "Review CG-{id}" / ...,
    prompt: "严格按 {action['prompt_file']} 中的指令执行。第一步用 Read tool 读取该文件完整内容（文件可能 400+ 行，必要时分段读完），然后立即开始执行，不得总结、改写、跳步。",
    run_in_background: true,
  )
  ```

  wrapper 只有 ~100 字符，完整内容由 subagent 在其隔离 context 中自行加载 —— 语义与原做法等价，但不再经过 dispatcher LLM 的输出通道。**禁止缩写/摘要/改写** 的约束仍然成立，只是落点从"dispatcher LLM 必须原样吐出"变成"subagent 必须原样执行 prompt_file"。
- 同一轮 action plan 里的多个 dispatch action **必须在同一条消息中并行发出**（一条 assistant 消息里多个 Agent 工具调用），不得串行。串行派发会让多个 CG 的 subagent 启动时间叠加，严重拖慢一轮 cron。

### 无持久 Agent

所有 subagent 通过 Agent tool 派发，全新 context，一次性。不使用 SendMessage。

### 状态外置

所有状态写入 `.sre-agent/`，Dispatcher context 恒定小。

### 密钥

所有密钥通过环境变量获取，禁止在命令行中 export/echo 密钥值，脚本应从 `os.environ` 读取。

- PagerDuty Token: 环境变量 `PAGERDUTY_API_TOKEN`
- 飞书 Webhook: 环境变量 `ONCALL_FEISHU_WEBHOOK_URL`、`ONCALL_FEISHU_WEBHOOK_SECRET`
- 飞书审批: 环境变量 `FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_APPROVAL_CODE`、`FEISHU_APPROVER_OPEN_ID`（用应用身份 `tenant_access_token`，脚本自动换取并缓存到 `~/.sre-agent/feishu_tenant_token.json`）
- Debug 飞书 Webhook: 环境变量 `ONCALL_FEISHU_WEBHOOK_URL_DEBUG`、`ONCALL_FEISHU_WEBHOOK_SECRET_DEBUG`（仅 debug 模式需要）
- Debug 模式开关: 环境变量 `SRE_AGENT_DEBUG`（由 debug 流程自动设置，无需手动配置）

### 环境与端点

所有基础设施上下文见 `references/infra/` 目录（prometheus.md / cloud-accounts.md / k8s-contexts.md / diagnostic-skills.md），禁止猜测。

**CN 路由**：AWS CN 已弃用；prod 有两个集群：腾讯云 `100014919455` / `cn-main` 和 `100052802231` / `cn-prod`（`cls-302bzai9`），staging 与 tech-service 是腾讯云 `100052802231` 的另两个独立集群。`cn-*` 不代表同一个账户或同一个监控端点。先核对 [当前 CN 清单](../k8s-ops/references/cn-tencent-inventory.md)、告警 cluster label 与 Application destination，再派发云资源/K8s/指标采集；旧告警记录只作历史证据。

CN tech-service 的 [监控入口](references/infra/prometheus.md) 已于 2026-10-19 完成 VM 查询 / VMAlert 健康检查，见 [准入说明](../../delivery/cicd-developer/references/cn-tencent-migration.md)。入口核验不代表采集覆盖或告警通知验收。Dispatcher 环境分类不代替目标确认；采集前核对实际 API base、调用方权限和租户，query helper 仍要求显式 `PROMETHEUS_CN_TECH_SERVICE_URL`，不自动连接新旧域名。VictoriaMetrics 查询入口与 VMAlert 告警入口分别核验。

## Examples

### Bad

```
/sre-agent
```

不指定动作时只做 `status`。用户只是想了解 sre-agent 时，不要自作主张改成 `start`：启动前要确认 PagerDuty token 和飞书 webhook 环境变量已就绪，并确认线上服务不会重复处理同一批告警。

### Good

```
/sre-agent debug
```

先用 debug 模式验证链路：独立状态目录 `.sre-agent-debug/`，PD 只拉 1 条告警，通知发到 debug webhook，跑通 Investigation → Review → Phase 2 通知后再切 `/sre-agent start` 接生产流。
