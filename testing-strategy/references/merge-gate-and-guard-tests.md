# 共享分支合并门禁、抖动处理与守卫测试

何时读：多个开发者或多个并行 AI Session 直接往同一条共享集成分支合并，且这条分支没有逐 MR 的 CI（例如本地多 Session 共用的 `preview` 分支），前端用 Mock（MSW 等）先行、后端按 OpenAPI 契约优先实现，需要定合并门禁、处理 e2e 抖动，或想用便宜的测试锁住"不许再犯"的不变量时。分层、覆盖率与 CI 结构仍以 SKILL.md 为准，本文件只补这三块；走 MR 合入 main / release 的测试范围按 SKILL.md「质量门禁」和 [L3 分阶段门禁](../../code-review/references/l3-release-gate.md) 判断，不受本文件约束。

参考实现：Trellis（内部 Web 应用：React + Vite + MSW Mock、Go 后端、OpenAPI 契约优先、由多个并行 AI Session 共同开发）。下文 "Trellis 示例" 均为该仓库内路径。

## 1. 合并门禁：0 失败

合并进共享分支前，以下各项必须**全部 0 失败**，缺一项即不合并：

| 检查 | 说明 | Trellis 示例 |
| :--- | :--- | :--- |
| typecheck | 全部 package 的类型检查 | `package.json` 的 `typecheck` |
| lint | 代码 lint + 自定义守卫（如 CSS 只许用设计 token） | `scripts/check-css-tokens.mjs`、`scripts/css-token-baseline.json` |
| 单元测试 | 前端 / Mock / 组件单测 | `package.json` 的 `test` |
| go test | 后端全部包（含契约、守卫测试） | `server/internal/contract/` |
| build | 生产构建 | `package.json` 的 `build` |
| **完整 e2e** | 全量 Playwright 套件，不是只跑受影响 spec | `web/playwright.config.ts` |

- "已知抖动 / known flaky" 不是合并理由。抖动用例要么按第 2 节证明是抖动（单独重跑稳定通过，并记录跟进项去追根因）后再合，要么修好再合；不允许"先合进去，回头再看"。
- 门禁结果必须对应**待合并的那个提交**；rebase / 解冲突后提交变了，就要重跑（与 SKILL.md "已批准方案的执行效率" 中"旧 SHA 不算通过"一致）。
- 自定义守卫可以带 baseline 文件，存量问题先登记进 baseline，**只拦新增**；baseline 只减不增。

## 2. 机器负载下的抖动处理

多个 Session 在同一台机器上并行跑 e2e 时，负载曾超过 30，大量超时并非代码问题。处理协议：

1. **一个 Session 同一时间只跑一套完整 e2e**；并行 Session 用各自的端口和输出目录，不共享 server 与构建产物（Trellis 示例：`web/playwright.config.ts` 的 `PW_PORT` / `PW_OUT`）。
2. **负载高时降低 Playwright workers**（如 `--workers=2` 或 `1`），而不是加大超时。
3. **失败用例单独重跑**来区分抖动与真失败：单独跑稳定通过 → 判为抖动，可以合并，但要记录用例名和跟进项，再去追根因；单独跑仍失败 → 真失败，按 TDD 流程修。
4. **重跑必须在合并前完成**，并把"全量结果 + 单独重跑结果"一起作为门禁证据；不能合并后再补。
   **最终判定**：全量里失败的每个用例，单独重跑都稳定通过（例如连续 3 次），判门禁通过；证据写清全量结果、每个抖动用例的重跑结果和跟进项链接。只要有一个用例单独重跑仍失败，就判不通过。这里的「0 失败」指判定后没有真失败，不是要求全量第一次就全绿。
5. **慢测试要找根因，不要只调大超时**。典型根因：
   - Mock 的模拟延迟在测试里没有归零。浏览器演示里保留延迟，单测下统一走 `pause` 帮手置 0（Trellis 示例：`packages/api/src/mocks/latency.ts`）；
   - 用例里写死的 5 s 等待 / 超时，在高负载下必然擦边；改成等待明确的 UI 状态或事件。

## 3. 确定性

- **注入时钟**：后端业务代码通过 `Clock` 接口取时间，测试注入假时钟（Trellis 示例：`server/internal/platform/ports.go` 的 `Clock` / `SystemClock`）；前端单测用 `vi.useFakeTimers({ toFake: ['Date'] })` + `vi.setSystemTime(...)`（Trellis 示例：`packages/api/src/mocks/areas/design-system.test.ts`）。禁止用例依赖"当前时间"或真实 sleep。
- **不依赖顺序**：断言不依赖随机数、map 遍历顺序或 Mock 数据的不稳定顺序；需要顺序时先显式排序，或按 id 查找再断言。随机输入固定 seed（见 SKILL.md "Seeded Monkey / Chaos"）。

## 4. 守卫测试目录

守卫测试 = 一个很便宜的测试，锁住一条不变量；违反时报错信息直接告诉人该怎么修。每条都应该在第 1 节门禁里跑（只在手动生成时才跑的守卫，要补一个 `--check` 模式接进 lint 或测试）。

| 守卫 | 锁住的不变量 | Trellis 示例 |
| :--- | :--- | :--- |
| **MSW 路由清扫** | 每个 Mock 路由都必须是 OpenAPI 契约中的 operation，杜绝"只在 Mock 里存在的 API" | `packages/api/src/mocks/contract-routes.test.ts` |
| **Mock 数据符合 Schema** | Mock seed 能被前端解析响应用的同一套 schema 通过 | `packages/api/src/mocks/contract.test.ts` |
| **契约漂移** | 后端内嵌的契约 bundle 副本必须与仓库 bundle 字节相等，否则提示重新生成代码 | `server/internal/contract/drift_test.go` |
| **契约录制器** | 测试中经过的每个响应都要符合 schema，且状态码必须在契约里声明过 | `server/internal/contract/middleware.go`（`Recorder`）、`server/internal/contract/contract_test.go` |
| **契约 YAML 守卫** | 打包契约时拦截 flow-style YAML 被逗号拆出的多余 key、enum 中被解析成布尔值的 `no/yes/on/off`；存量走 baseline | `packages/api/scripts/bundle_openapi.py`（`stray_keys`）、`packages/api/openapi/stray-keys.baseline.txt`；Trellis 里只在重新生成契约时运行，尚未接入 lint |
| **第三方二进制关闭遥测** | 仓库里任何启动 SpiceDB 的命令都必须带 `--telemetry-endpoint=""`；Go 工具链 `GOTELEMETRY=off` | `server/internal/authz/telemetry_test.go`、`server/scripts/test-deps.sh`、`server/media.Dockerfile` |
| **非 prod 只连回环** | 本地 / 测试环境的外部连接（如消息 relay）只接受 loopback 地址；远程需显式开关且必须 https | `server/internal/config/config_test.go`（`TestBuzzRelayStaysLocalOutsideProd`） |
| **密钥不外泄** | 用户粘贴的 token 只进入密钥存储，不出现在任何响应体、日志行或数据表（outbox、审计、任务参数等） | `server/internal/channel/token_test.go`（`TestPastedTokenGoesOnlyToTheSecretStore`） |
| **租户 / 品牌隔离** | API、Mock、fixture 三处都断言数据只属于自己的租户 / 品牌；测试使用**仅测试用的品牌 fixture**，不复用真实业务品牌 | `packages/api/src/mocks/fixtures.ts`（`TEST_BRAND`）、`packages/api/src/mocks/areas/channels.test.ts`、`server/internal/contract/contract_test.go` |

写守卫测试时：

- 守卫扫描仓库文件时跳过 `.git`、`node_modules`、构建产物和守卫自身；
- 报错信息写清修复命令（如"运行生成脚本"、"给字符串加引号"），而不是只说"不一致"；
- 每条守卫也要做一次"故意破坏"验证，确认真的会 fail（SKILL.md Step 7.6）。

## 5. 反模式

- 只跑受影响的 e2e 就合并共享分支；
- 以"known flaky"为由带红合并，或合并后再补重跑；
- 负载高就把全局超时从 5 s 调到 30 s，不找慢的根因；
- 多个 Session 共用同一端口 / 同一输出目录并行跑 e2e；
- Mock 先行时新增了契约里没有的路由，后端到联调才发现；
- L1 / L2 / 本地 e2e 连到公共 / 公司共享服务（L4 按 SKILL.md 连 Staging 不在此列），或第三方组件默认上报遥测；
- 用真实业务品牌 / 租户做测试数据，隔离 bug 被数据掩盖。
