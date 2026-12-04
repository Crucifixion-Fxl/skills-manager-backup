# Status Workflow — 5 状态流转规则

## 状态图

```mermaid
stateDiagram-v2
    [*] --> triage: 创建
    triage --> backlog: 分类完成
    backlog --> ready: 设计定稿
    ready --> in_progress: 有人开工
    in_progress --> in_review: MR 已创建
    in_review --> [*]: MR 合并 + 生产验证
```

`flag/blocked` 与 status 正交，可叠加在任一 open 状态，不进入上面的状态机。`status::on-hold`（有意暂停）和 `status::awaiting-decision`（等人拍板）是两条支线：可以从任一 open 状态进入，结束时回到真实的工作状态。

## 每状态的进入 / 退出条件

### `status::triage`（初始）

**进入：** 新建 issue，信息、类型、优先级或归属尚未确认。

**退出到 backlog：** type、priority、范围和 owner 已完成初步判断。

### `status::backlog`

**进入：** triage 已完成，issue 已接受但设计或开工条件未完成。

**退出到 ready：** 设计文档写清楚、验收 checklist 可勾选、依赖关系盘清楚。

### `status::ready`

**进入：** 设计完成，不需要进一步决策就能开工。

**退出到 in-progress：** assignee 明确 + 开始动手。

**遇到阻塞：** 保留 `status::ready`，添加 `flag/blocked`。

### `status::in-progress`

**进入：** 有人正在写代码/做事。

**退出到 in-review：** MR 已创建并贴到 issue（comment 里）。

**遇到阻塞：** 保留 `status::in-progress`，添加 `flag/blocked`。

### `status::in-review`

**进入：** MR 已开，等 reviewer / CI / 灰度。

**退出到 close：** MR 合并且部署到目标环境验证通过。不是 MR 合并就 close — 要等**线上**确认。

### `status::awaiting-decision`

**进入：** 处理人（AI 或人）已经做完能做的部分，剩下的需要某个具体的人拍板，比如选方案、批准、给取舍。拍板后可以马上继续。

**AI 必须用脚本一次做完，不要手工分步做：**

```bash
python3 <skill-dir>/scripts/request_decision.py --issue <Issue URL> --decider <用户名> \
  --question "一句话说清楚要决定什么" \
  --option "A=做法……，代价……" --option "B=做法……，代价……" \
  --recommend A --reason "为什么" [--return-to <决定后指派回给谁，默认自己>] [--dry-run]
```

脚本先检查以下几项，任何一项不满足都只输出错误码，不写任何东西：拍板人存在、在职、不是 bot、能看到这个 Issue；Issue 开着；`status::awaiting-decision` 标签已存在（脚本不会建标签）。检查通过后依次：发决策评论（带稳定 marker，重复执行会复用这条评论，不会重复发）、换标签、改 assignee，最后读回三项都对上才输出 `DONE`。拿不准时先加 `--dry-run` 看计划和评论正文。脚本做的事就是下面三件：

1. 把当前的 `status::*` 换成 `status::awaiting-decision`（有 `flag/blocked` 的话一并去掉）。
2. 把 assignee 改成要拍板的人。默认是把这件事交给处理人的那个人；找不到时，交给项目或 Issue 负责人。被指派的人会收到 GitLab 通知。
3. 追加一条决策评论，格式固定：

```markdown
**需要你决定：** 一句话说清楚要决定什么

- **A：** 做法……，代价……
- **B：** 做法……，代价……

**我的建议：** A，因为……
**决定后：** 回复选哪个（或给出别的做法），状态改回 `status::in-progress`，并指派回给 @原来的处理人。
```

**退出：** 拍板的人在评论里给出决定，状态恢复为真实的工作状态（通常是 `status::in-progress`），assignee 改回原来的处理人。不再需要做时，按 close 规则关闭并写明原因。

**不要这样用：** 没有明确的拍板人或具体问题时不要用。卡在外部条件上用 `flag/blocked`，有意先放下用 `status::on-hold`。

### `flag/blocked`

**添加：** 任何 open 状态都可添加，条件是**依赖方不属于本 issue 的 assignee 能控制范围**。添加时不移除原 `status::*`。

**移除：** 依赖解除后只移除 `flag/blocked`；原 status 保留。若工作事实也变化，再单独流转 status。

## 阻塞的常见原因

| 原因 | 例子 |
|------|------|
| 等其他 issue | "阻塞于 #15（埋点未注册）" |
| 等决策（拍板人不在本 Issue 内，或拍板需要外部流程） | "等产品 PM 确认 A/B 组样本量"。如果是 assignee 自己团队里能直接拍板的人，改用 `status::awaiting-decision`，把 assignee 指给他 |
| 等数据 | "等 dbt 产出 dwm_xxx 表" |
| 等运维 | "等 SRE 部署 ServiceMonitor" |
| 等外部 API | "等合作方提供 webhook 接口" |

阻塞原因必须写在 **issue 描述的 `## 依赖` 段** 和 **最新一条进展 comment** 里，方便后来人一眼看清。

## close vs backlog

| 情况 | 正确操作 |
|------|----------|
| 功能做完上线 | close（写验收 comment） |
| 不做了（需求砍掉） | close + 写原因 comment + label 保留（为审计） |
| 下周做 | 留在 backlog，不要 close 再重开 |
| 依赖长期没解 | 保留 status + `flag/blocked`，每两周 review；如果永远做不了 → close 并记录 |

## 反模式

### status 停在 ready 不动

ready 的定义是 "能开工"。如果 2 周都没进 in-progress，说明要么优先级不够（降为 `priority::p3` 并回 backlog），要么实际有阻塞（加 `flag/blocked` + 说明原因）。**ready 不是垃圾桶**。

### in-progress 挂一个月

说明要么范围太大（拆子 issue），要么其实阻塞了（加 `flag/blocked`），要么 assignee 搁置了（重新分配或回 backlog）。

### in-review 永不 close

MR 合并不等于 done — 生产验证、数据回流、用户反馈都要到位。close 条件一定要在 DoD checklist 里明确。

### 漏 status::* label

每个 issue 都必须有 status 标签（开场默认 triage）。没有 status 的 issue 在 board 上看不到，等于丢了。

### 用关闭 issue 代替 blocked

"因为卡住所以先 close" 是反模式 — 失去跟踪。正确做法是保留真实 status，添加 `flag/blocked` 并描述依赖。
