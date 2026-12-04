# 本地埋点 TDD 接口

## 本地 MR 证据

在业务仓根目录运行。将已有测试命令放在 `--` 后面，并说明这次核对的行为。

```bash
node "$TRACKING_SKILL/cli/bin/local-tracking-evidence.js" \
  --scope='退出播放页仍上报一次，停留 5 秒时应记录 5000 毫秒' \
  -- ./gradlew :app:testDebugUnitTest --tests com.example.TrackingTest
```

默认生成 `.tracking-mr/tracking-evidence.md`。记录包含检查范围和测试结果，原始日志保留在本机。创建或更新 MR 时，按 [gitlab-mr 的步骤](../../../delivery/gitlab-mr/SKILL.md#本地埋点-tdd提交前自动执行)把内容写入 MR 描述。开发者可直接使用这条命令，也可由提交 Skill 执行。真实 SDK 上报、数仓入仓和发行使用各自的验证记录。

以下通用执行器适用于需要用配置编排新增和历史场景的项目。可运行示例见 [examples/local-tdd/README.html](../examples/local-tdd/README.html)。

## 命令

```sh
node cli/bin/events-tdd.js run-local --config=/absolute/project/tracking/local.yaml
```

在安装后的 tracking-lifecycle 目录执行。Node.js >= 20，先执行 `npm ci --ignore-scripts`。正常执行时所有场景通过退出 0，否则非零并保留可生成的失败证据。显式无变更记录也退出 0，但状态为 SKIP。

执行驱动的 `run-local` 当前支持 macOS、Linux 主机。Windows 尚无进程树清理实现，会在启动驱动前返回 `UNSUPPORTED_HOST_PLATFORM`；配置可解析时同时将旧报告覆盖为失败。这里指运行命令的主机，不是场景中的 Android、iOS 平台。只读证据检查与无变更记录不启动驱动，不受此主机限制。

## 配置

```yaml
schemaVersion: 1
kind: localTdd
version: 1-0-0
baseline: baseline.yaml
changes: [changes/issue-182.yaml]
evidenceDir: docs/tracking
report: issue-182
scenarios:
  - id: new-ready
    purpose: new
    platform: node
    scenario: scenarios/new-ready.yaml
    argv: [node, driver.js]
    timeoutMs: 30000
    contexts:
      - schema: iglu:com.tracking_lab/client_context/jsonschema/1-0-0
        fields: {platform: node-lab, environment: local}
  - id: regression-leave
    purpose: regression
    platform: node
    scenario: scenarios/regression-leave.yaml
    argv: [node, driver.js]
```

- `schemaVersion`：配置格式，当前为 `1`；`version`：待检查的埋点版本，格式为三段数字 `1-0-0`。
- `baseline`、`changes`：沿用现有 baseline/change 格式，先投影候选契约；使用配置目录内的相对路径。
- `report`、场景 `id`：字母或数字开头，只允许字母、数字、点、下划线和连字符；场景 ID 不重复。
- `platform`：真实执行平台说明，不会自动启动该平台。
- `scenario`：配置目录内的相对路径，使用现有 scenario 格式；host/applicationId 必须与候选契约匹配。
- `argv`：可执行程序及参数数组；无 shell 解释，cwd 为配置所在目录。
- `timeoutMs`：正整数，缺省 60000；在支持的主机上，超时会终止驱动及仍处于同一进程组的子进程。驱动不应将测试任务移入独立进程组；独立服务由驱动自行管理。
- `contexts`：可选。每条实际事件需包含且只包含一个匹配 schema 的 Context；`fields` 是需要核对的字段子集，采用深比较。
- `evidenceDir`：缺省 `docs/tracking`。相对路径均从配置文件所在目录解析。

配置通常放在业务仓库根目录。配置、契约、场景和用于核验的 HTML 必须是该目录内的普通文件，不能通过符号链接读取。命令行的 `--config`、`--evidence` 可以使用绝对路径，但证据仍须位于选定配置目录内。配置及每份契约/场景最多 1 MiB，HTML 最多 16 MiB，一次准备与核验累计读取最多 32 MiB；超限时返回明确错误。驱动程序的 `argv` 不属于这些文件引用。

候选契约内每个历史事件至少需要一个 `regression` 场景的正数预期，每个新增事件至少需要一个 `new` 场景的正数预期。当前是候选集合完整覆盖，不是自动按 diff 裁剪。全零预期可以验证“不发送”，但不能替代正向覆盖。某组没有场景时汇总为 `NOT_APPLICABLE`；这不是 MR 无埋点变更的判断。

## 驱动协议

runner 为每个场景创建独立临时采集文件，注入：

| 环境变量 | 含义 |
| --- | --- |
| `TRACKING_CAPTURE_PATH` | 驱动必须写入的 JSON 路径 |
| `TRACKING_SCHEMA_VERSION` | 当前埋点版本 |
| `TRACKING_SCENARIO_ID` | 场景 ID |
| `TRACKING_PLATFORM` | 配置的平台标签 |

驱动先执行真实业务操作并等待业务回调、字段处理与发送结束，再写 capture，成功退出 0。不能读取预期文件来生成实际事件。等待失败、业务断言失败、发送失败应非零退出；如果已采集到部分事件，可先写文件，以便报告保留诊断。

```json
{
  "events": [{
    "type": "SELF_DEFINE",
    "trackerType": "BASE",
    "spm": ["kbtv_video_leave"],
    "eventName": "kbtv_video_leave",
    "schemaVersion": "1-0-0",
    "schemaUri": "iglu:com.tracking_lab/kbtv_video_leave/jsonschema/1-0-0",
    "fields": {"playback_attempt_id": "visit-1", "visible_elapsed_ms": 950},
    "contexts": [{
      "schema": "iglu:com.tracking_lab/client_context/jsonschema/1-0-0",
      "data": {"platform": "node-lab", "environment": "local"}
    }]
  }]
}
```

schema 和公共信息取自实际 SDK 构造或接收的事件，不在适配器中补造。Micro 驱动返回服务端真实记录；SDK 入队成功不能替代接收端回读。

## 检查范围

复用 `verifyLocal()` 检查事件次数、预期标量字段值、必填字段、未知字段、基础类型和应用范围；新入口补充埋点版本、完整 schema URI 和配置中的 Context。字段标量使用严格等值；Context 字段支持深比较。

单位用确定性操作和精确值断言。可选的 `sequence` 用事件身份及每次出现的字段子集对照完整采集顺序。用于验证依赖先后次序或同一次访问的确定性 ID。枚举、范围或其他动态跨事件关系可由业务测试补充。历史参数变更时保留未改字段预期，为新类型、默认值、缺失值和公共字段增加场景。不要把当前输出整体复制为历史预期。

常见错误码：

| 错误码 | 含义 |
| --- | --- |
| `NEW_EVENT_COVERAGE` / `REGRESSION_COVERAGE` | 新增或历史事件没有正向场景 |
| `UNSUPPORTED_HOST_PLATFORM` | 执行驱动的主机不是 macOS 或 Linux，未启动场景 |
| `LOCAL_INPUT_PATH` / `LOCAL_INPUT_TYPE` | 输入越界、使用符号链接或不是普通文件 |
| `LOCAL_INPUT_TOO_LARGE` | 超过单文件或本次累计读取上限 |
| `DRIVER_FAILED` / `DRIVER_TIMEOUT` | 驱动未成功完成 |
| `CAPTURE_MISSING` / `CAPTURE_INVALID` | 未写采集或 JSON 不合法 |
| `EVENT_COUNT` / `FIELD_MISMATCH` | 数量或预期字段值不符 |
| `REQUIRED_FIELD` / `FIELD_TYPE` / `UNDECLARED_FIELD` | 必填、类型或未知字段问题 |
| `SCHEMA_VERSION` / `SCHEMA_URI` | 版本或完整 schema 路径不符 |
| `CONTEXT_MISSING` / `CONTEXT_FIELD` | 公共信息缺少、重复或字段不符 |

## 证据

输出 `<evidenceDir>/<version>/<report>.html`，产品查看操作、预期、实测和差异。HTML 的 `script#tracking-evidence` 记录两组、逐场景状态、预期、capture、退出码和错误。保留原有本地同名 JSON 供兼容读取，CI 只归档 HTML。驱动日志留在命令输出，超限时保留尾部最多 128 KiB 并标记 `logTruncated`。

开始执行即覆盖为 `RUNNING`，每完成一个场景写入当前进度，最后汇总 `PASS` 或 `FAIL`。失败继续执行剩余场景，既保留新增通过，也保留历史失败。能读取合法版本与报告名的配置错误会覆盖为失败报告；不能解析配置时返回原始错误。

`platformStatus`、`stagingStatus` 当前固定为 `NOT_RUN`，远端检查需另行执行。报告按 schema 版本归档。CI 模式自动加入候选执行身份。变更文件的 baseDigest 沿用既有契约投影格式。

## 无埋点变更记录

```sh
node cli/bin/events-tdd.js run-local --config=tracking.local.yaml \
  --no-changes="仅调整文档排版，未改变埋点定义或调用"
```

`--no-changes` 必须有非空判断依据。命令仍校验配置、契约与场景覆盖，但不启动 argv，写 `status: SKIP`、两组 `SKIP` 和 `reason`。CI 必须独立检查 diff；有埋点影响时不能用 SKIP 代替通过证据。

## 只读内容核验

```sh
node "$TRACKING_SKILL/cli/bin/events-tdd.js" check-local-evidence \
  --config=tracking.local.yaml \
  --evidence=docs/tracking/1-0-0/issue-182.html
```

`TRACKING_SKILL` 是可信中央环境安装的 Skill 根目录。不要从 MR 里的未知脚本路径运行中央核验器。该命令只读配置、契约、场景与 HTML，**不会运行配置中的 argv，不联网**。

- HTML 必须恰有一个 `script#tracking-evidence` JSON 块，报告类型正确、整体 PASS 且已完成。
- 应用、host 和 schema 版本必须与所选配置一致；配置内场景与证据逐一对应，平台和 new/regression 分类相同。
- 每个场景必须 PASS、退出码 0、没有 error/cleanupError；读取实际 capture 重新执行事件、参数、schema URI 与 Context 校验。
- 两组汇总必须与场景数及结果一致；无对应组时为 `NOT_APPLICABLE`。新增 PASS 不能覆盖历史 FAIL。
- 返回平台与数仓 `NOT_CHECKED`，不以本地证据代替远端收数验证。

新增错误码：`SKIP_REASON`（无变更依据为空）、`EVIDENCE_FORMAT`（HTML 机器数据不合法）、`EVIDENCE_NOT_PASS`（非已完成 PASS）、`EVIDENCE_VERSION`（应用或版本不符）、`EVIDENCE_COVERAGE`（场景或分组不符）。采集不符也可能直接返回 `FIELD_TYPE`、`EVENT_COUNT` 等原有检查错误。

## 影响范围与候选作业

项目使用 MR diff 和项目所维护的路径到场景及平台映射。范围覆盖 YAML、业务触发、参数构造、共享 Context、序列化和 SDK 桥接。公共依赖可能改变多端的 payload，运行全部受影响端。无法收窄时使用相关模块的完整场景和平台集，仅能明确确认对触发、值与 ABI 无影响时跳过。纯排版与测试说明可以跳过，改动驱动或断言需要重新运行。已接入的项目由项目 CI 独立执行该判定，保留路径、场景选择和作业结果。

启用 `--impact=tracking.impact.yaml` 时，执行器从比较提交读影响规则。普通 MR 使用 GitLab 的 diff base，merged result 与 merge train 使用实际目标提交。路径从该提交到候选的 Git diff 计算，移动文件同时核对旧路径和新路径。下面的规则适用于项目自己的场景 ID 和平台。

```yaml
schemaVersion: 1
kind: localTrackingImpact
ignore: [docs/]
fallback:
  - {id: leave-android, platform: android}
  - {id: leave-ios, platform: ios}
rules:
  - paths: [packages/explore_feature/]
    scenarios: [{id: leave-android, platform: android}, {id: leave-ios, platform: ios}]
  - paths: [android/tracking/]
    scenarios: [{id: leave-android, platform: android}]
```

路径按仓库根目录书写，尾部 `/` 表示目录，其他为精确路径。多条匹配规则取并集，规则匹配优先于忽略。未分类路径和配置输入、影响规则本身的变更使用完整 fallback。候选缺少任何必需场景 ID 和平台组合时返回 `IMPACT_COVERAGE`，即使余下场景全绿。运行时仍执行配置中的完整测试集，必需场景是覆盖下限。只有全部路径明确可忽略或 diff 为空才生成独立的 SKIP；核验作业重算差异并比较报告里的范围。普通本地 SKIP 不能成为候选证据。CI 执行及核验要求配置、基线、变更和场景文件都纳入 Git 跟踪；驱动与依赖由项目的固定安装和审查流程管理。

在隔离的 GitLab MR 作业中运行固定版本的 CLI。当前 Skills 仓示例以相关 Skill 路径触发，执行 Node 模型的完整场景集。业务仓接入后用自己的映射和驱动，不沿用示例平台或采集点。普通 MR 执行只用合成账号和测试数据，生产凭据留在受保护发行作业。

```sh
node "$TRACKING_SKILL/cli/bin/events-tdd.js" run-local --ci=gitlab \
  --config=tracking.local.yaml --impact=tracking.impact.yaml --evidence-dir=.ci-tracking
node "$TRACKING_SKILL/cli/bin/events-tdd.js" check-local-evidence --ci=gitlab \
  --config=tracking.local.yaml --impact=tracking.impact.yaml --evidence=.ci-tracking/1-0-0/issue-182.html
```

CI 模式校验 GitLab MR 的 checkout SHA 和已跟踪配置。运行前后检查候选及执行器 checkout 的跟踪文件。HTML 记录候选、MR diff 基线、可用的 target SHA、执行器 Git SHA、项目、pipeline、job 和应用身份。merged result 或 merge train 使用实际运行的合并结果 SHA。第二条命令在同一作业内检查报告与该 job 完全一致，再重算 capture。来自另一候选或另一次 job 的报告返回 `EVIDENCE_CANDIDATE`。只读内容检查可在独立的中央环境执行，跨作业的来源以 GitLab API 和指定作业 artifact 为准。传入的环境变量和 HTML 单独只能说明它们声称的身份。

上述 CI 命令用于选择通用执行器的独立验证场景。日常提 MR 使用[本地 Markdown](#本地-mr-证据)，也可继续沿用项目已有测试。

## 分层验收

本地 L1/L2 证明可见的业务逻辑与采集。真实宿主 SDK 发往独立接收端后，按实际事件 ID 核对 good/bad、完整 URI、字段、关联、次数和 Context。公司沙盒单独记录。Staging 用同一产物绑定 runId、物理表与查询 ID 并核对水位和到达时间。发行沿现有受保护门禁核对平台工单、生产 Schema 和部署回执。Skill 的 Node 示例只证明执行器及断言，产品结果引用实际宿主与业务流水线。
