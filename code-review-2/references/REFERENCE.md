# Code Review - 参考文档

> 本文档是 SKILL.md 的补充参考。
>
> 普通审查不预读本索引。运行时只按 `SKILL.md` 的触发条件读取对应 reference；本索引用于维护和定位分发资源。

## 审查标准来源

本 skill 的审查标准全部来自 `/architect` skill：
- 文档规范：核心原则 1-7、跨文档维护规约
- 架构质量：Step 2c 架构质量原则（结构性/健壮性/可演进性）
- 测试标准：Step 5 质量标准
- 可观测性：Step 2b 可观测性追问 + Step 4 可观测性设计

## 抽象思维与 Code Smell 培训

- [`abstraction-thinking-training.md`](abstraction-thinking-training.md)：面向员工的抽象思维训练文档，解释为什么复杂 `if/else`、隐式状态机、重复条件和职责过重函数会提高认知负荷，以及如何通过命名、guard clause、变化轴识别、Policy/State Machine/DDD 等方式训练抽象能力。

## i18n 资源文件质量审查

- [`i18n-quality-review.md`](i18n-quality-review.md)：当 diff 涉及 Android/iOS/Flutter 的 l10n 资源文件时触发的 6 维度增量检查（占位符一致性、漏翻、未翻译、语种匹配、HTML 标签、空值）。LLM-driven，不查 Crowdin、不查代码引用，只对最终落地资源文件负责。

## app UI 无障碍 + 可测试性审查

- [`app-ui-a11y-testability-review.md`](app-ui-a11y-testability-review.md)：当 diff 涉及 app UI 源文件（iOS `*.swift` / Android `layout*.xml`·`*.kt` / Flutter `*.dart`）时触发的双轴增量检查。**可测试性轴（T）硬卡**：交互控件缺稳定测试标识（`accessibilityIdentifier`/`testTag`/`Key`），T1 高置信进红线。**无障碍轴（A）阶段一试跑**（全 ⚠️ 不阻断）：缺可读名、装饰未排除、字号不可缩放、热区过小、输入缺标签；阶段二把 A1/A5 高置信升 🔴。查标注存在性而非质量，读整份文件消跨行误报，区分 `accessibilityIdentifier`(测试) ≠ `accessibilityLabel`(朗读)。

## 权限与隐私文案审查

- [`permission-privacy-copy-review.md`](permission-privacy-copy-review.md)：diff 涉及权限声明或申请、权限/隐私/同意文案、同意默认值、数据采集上传或位置/PII 日志时触发。五个维度：P-A 必要性与最小化、P-B 文案准确性（覆盖全部用途、全部语种）、P-C 歧义与默认值（同意默认不勾选、无暗黑模式）、P-D 与隐私政策和仓库规则一致（位置按 R15）、P-E 日志与存储。未披露的数据使用、数据共享类同意默认勾选为红线；用途错配 P1；死声明 P2。

## PRD → observability → 埋点

- [`issue-mr-alignment-review.md`](issue-mr-alignment-review.md)：`[ISSUE-ALIGN]`。用绑定 Issue 的描述和最近人工评论逐条对照 MR，找出未实现、超范围和矛盾。日历、跳过条件和证据规则写在该文件。
- [`prd-observability-tracking-review.md`](prd-observability-tracking-review.md)：`[PRD-OBS-TRACK]`。从 MR 关联 issue 的 PRD 核对 observability 是否覆盖本次交付的功能，再核对埋点调用点。日历、跳过条件和证据规则写在该文件。
- [`release-feature-tracking-review.md`](release-feature-tracking-review.md)：`[RELEASE-TRACK]`。feature MR 合入 `master`、`release/*` 或作为生产线的 `main` 时，核对关键链路调用点、测试环境验证证据和测试环境看板。级别与看板切换日期写在 `code-review-policy.yaml` 的 `rules.release_feature_tracking`；本地可用 `scripts/release_tracking_gate.py` 判定。

## L3 staging / release 分阶段门禁

- [`l3-release-gate.md`](l3-release-gate.md)：L3 分阶段门禁。非 release review 中，只有代码/测试事实证明依赖已部署 staging 的 L3 才可延后且不阻断；release context 必须具备绑定 revision 且执行成功的 L3 report。automation capability 只证明可执行性，未运行时仍以 `RELEASE_L3_EXECUTION_UNVERIFIED` 阻断。

## 设计交付与 SVG 预览

- [`design-deliverable-review.md`](design-deliverable-review.md)：按阶段、需求和真实交付角色审查必要设计对象；HTML 依行为分类，SVG 视觉证据仅在 `svg-preview/v1` 双端协商后读取。原生提取、受限预览与视觉观察分开记录。
- [`design-review-report.md`](design-review-report.md)：设计/混合 review 结果契约；必要交付物的 `role` 与 `required_by` 依据写入现有 evidence 项，不新增结果 schema。

## 大型 JSON/HTML diff 覆盖

- [`review-evidence-checkpoint.md`](review-evidence-checkpoint.md)：仅对 design/mixed 的必要对象，或 reviewer 主动选择的技术风险，按可信固定分页和真实页回执核验大型 diff；无适用文件、能力缺失、截止停止或 incomplete 的边界均见该文件。

## 代码中文字面量拦截

- [`code-chinese-literal-review.md`](code-chinese-literal-review.md)：当 diff 涉及源码文件（`*.go`/`*.ts`/`*.tsx`/`*.js`/`*.jsx`/`*.java`/`*.kt`/`*.swift`/`*.dart`/`*.py` 等，排除 i18n 资源文件与 `*.md`/docs）时触发的增量检查。**C1**：源码字符串字面量含中文（`\p{Han}` 或中文标点）—— 非豁免高置信子集覆盖用户可见文案/接口返回值/日志/枚举/普通测试数据/品牌名硬编码；只有随 Skill 分发的 `references/code-review-policy.yaml` 中 `blocking_namespaces` 后代项目或 `blocking_projects` 精确项目才进红线 🔴，范围外高置信项及注释·docstring·外部绑定·生成文件·测试意图不明均为 ⚠️。i18n 资源文件，以及 test-only 且明确验证中文 locale / 多语言文案的期望值、fixture、snapshot/golden 完全豁免。LLM-driven，读整份源文件并结合测试语义消除误报。

## 条件专项路由

- [`implementation-risk-review.md`](implementation-risk-review.md)：功能代码或生产行为变更时的默认风险清单；安全、固件和部署专项只作增量补充。
- [`tracking-event-publish-review.md`](tracking-event-publish-review.md)：跟踪配置、事件版本或调用点变更时核对发布状态。
- [`adr-review.md`](adr-review.md)：架构 ADR 文件变更时审查决策质量与格式边界。
- [`migration-review.md`](migration-review.md)：migration SQL 或 `schema_migrations` 访问变更时使用；含数据变更红线与 expand-and-contract 检查。
- [`catalog-consistency-review.md`](catalog-consistency-review.md)：catalog/API/MkDocs/服务依赖或 catalog-backed 文档变更时，限定核对受影响契约与 TechDocs 路径。
- [`a4x-deployment-review-routing.md`](a4x-deployment-review-routing.md)：命中 A4x 部署文件范围时路由 `cicd-developer` 专项审查。
- [`firmware-security-routing.md`](firmware-security-routing.md)：产品固件或相关启动、打包、安全接口变更时路由固件安全基线审查。
- [`bounded-review-execution.md`](bounded-review-execution.md)：仅可信 CI 明确注入 `CODE_REVIEW_BOUNDED_EXECUTION=true` 时启用；否则不得读取或调用该扩展。
- [`deadline-review-verdict.md`](deadline-review-verdict.md)：仅可信 CI 在有界执行、phased execution、CI assessment、deadline flag 与双 capability 协商齐备，且进入截止后的 synthesis 阶段时启用；仅覆盖该路径的 partial conditional verdict。
- [`deterministic-review-verdict.md`](deterministic-review-verdict.md)：本地与 CI 全阶段共同遵循的 confirmed-only 红线与固定事实阻断政策；可信 CI 协商 `deterministic-review-verdict/v1` 后可输出 partial conditional，并验证结构化阻断证明字段。

## CI Job 依赖安装声明

- [`ci-job-setup.md`](ci-job-setup.md)：固定 root GitLab CI 文件中单 Job / 单 Python dependency 的脱敏静态安装声明；anchors、merge、default、extends 的支持边界和负向结论限制见契约。

## 固定项目源码审计事实

- [`project-source-audit.md`](project-source-audit.md)：仅 project 1296 两条固定审计文档的受限事实投影；必须独立协商，不返回原文，也不证明调用链语义或测试执行。

## GitLab 固定源码与依赖发现

- [`gitlab-fixed-source.md`](gitlab-fixed-source.md)：独立协商后先发现固定 root 依赖，再读取显式 GitLab 项目与完整 commit SHA；严格区分 `verified-dependency` 与辅助/未验证来源。
- [`source-literal-projection.md`](source-literal-projection.md)：仅在原文固定源码请求因 keyword/UI 歧义触发 `SENSITIVE_CONTENT` 时，经独立协商显式请求静态脱敏投影。

## 变更获取方式详解

### 远程 MR

```bash
# 获取 MR diff
curl -s --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  "https://gitlab.addx.ai/api/v4/projects/{id}/merge_requests/{iid}/changes"

# 获取 MR commits
curl -s --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  "https://gitlab.addx.ai/api/v4/projects/{id}/merge_requests/{iid}/commits"
```

需要先通过项目搜索 API 获取 project ID：
```bash
curl -s --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  "https://gitlab.addx.ai/api/v4/projects?search={project_name}&simple=true"
```

### 本地已提交

```bash
# 当前分支与 main 的差异
git diff main..HEAD --name-only      # 文件列表
git diff main..HEAD                  # 完整 diff
git log main..HEAD --oneline         # commit 列表
```

### 本地未提交

```bash
git diff --name-only                 # 未暂存变更
git diff --staged --name-only        # 已暂存变更
git status                           # 总览
```

## 端到端一致性审查示例

### 文档同步时效

- 代码改变可观察行为时，当前 MR 必须同步更新当前行为文档，或给出证据证明既有文档仍准确。
- “后续补文档”“另开 MR”或 TODO 不能作为通过理由；文档缺失、过时或仍描述旧行为，均按 `documentation-code drift` 阻断。
- `planned` / `target state` 只适用于尚未实现的未来行为；代码落地后文档仍停留在目标态，同样属于文档过时，必须在当前 MR 更新。

以 MR !52（鸟类图鉴 schema 更新）为例：

| 变更 | US | 架构设计 | 功能代码 | 测试 | 可观测 | 状态 |
|:-----|:---|:--------|:--------|:-----|:------|:-----|
| species_reference 改造 | US-CL-04 | overview.md §4.1 | species.go | species_test.go | observability.md | ✅ |
| species_content 新表 | US-CL-09 | overview.md §4.2（标注 `planned`） | 未实现 | — | — | ✅ 目标态，不计入当前实现 |
| keyshots JSON 字段 | US-CL-10 | overview.md §4.5 | event.go 仍用 keyshot_url | — | — | 🔴 documentation-code drift |

关键判断：
- species_content 文档明确标注 `planned`，代码没有 → ✅ 目标态，不宣称已实现
- keyshots 文档说 JSON 但代码用 keyshot_url → 🔴 已实现部分的描述与代码不一致

## 六大支柱（历史参考）

原 dev-standards-review 的六大支柱已整合：
- P1 架构 → `/architect` Step 2c 架构质量原则
- P2 CI/CD → `/architect` Step 6
- P3 可测性 → `/architect` Step 5
- P4 可观测性 → `/architect` Step 2b/4b
- P5 合规安全 → `security-compliance-review` skill
- P6 性能 → `/architect` Step 2b 设计约束（SLA 相关）
