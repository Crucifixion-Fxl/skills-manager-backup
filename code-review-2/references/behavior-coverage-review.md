# 行为差异与漏报复核

finding 复现验证不能替代入口覆盖核验；新增流程合理，也不证明旧入口仍满足契约。
本文中的 `incomplete` 表示覆盖事实不完整，不自动构成门禁阻断。统一阻断门槛遵循
[全阶段确定性结果政策](deterministic-review-verdict.md)：没有 confirmed 红线或符合固定事实门槛的阻断缺口时，
审查已开始且只剩非阻断覆盖限制，可输出 partial 有条件通过并保留所有缺口。

## 触发与记录层级（唯一判定入口）

Step 0 按实际行为影响选择下列层级；主流程、角色和 CI 均引用本节，不另设条件。
配置、常量、声明式规则和 Skill 指令也可能改变行为，不能只按扩展名判断。

| 层级 | 触发条件 | 必须完成的记录与复核 |
|---|---|---|
| 不适用 | 纯格式、机械替换或文档变动，且已确认不改变行为 | 一行“不适用 + 理由 + diff 范围证据”；不生成 JSON |
| 简要自查 | 其他实际行为变更，且不满足下列详细覆盖条件 | 简短记录 base/head 的受影响入口、用户意图、相关条件、结果和证据；零 finding 也自查漏项。无需 JSON、检查器或专门的独立漏报 agent |
| 详细覆盖 | 改变影响多个入口/用户意图的共享入口、分发或兼容行为；改变授权、租户隔离、交易或不可逆数据副作用等高风险行为；或用户/项目明确要求详细覆盖 | 逐入口记录、漏报复核及内部 coverage JSON；固定 commit 对必须运行随包检查器 |

改动小不自动豁免高风险行为；仅触及共享文件或支付模块也不自动触发，需说明实际行为影响。
普通 CR 没有 JSON 不代表未完成；简要自查仍需列出证据缺口，可选的详细记录也必须真实。

声明式 GitOps 资源也按**实际受影响入口**判层级。仅在 Kustomization 中登记一个新建、
独立命名且未改变旧资源执行的只读 Job，不自动把同目录所有未改动的旧 Job 变成受影响入口，
也不仅因共用 PVC 就断言改变了共享分发或不可逆数据副作用；先核新 Job 的写权限、凭证、挂载、hook、
sync wave、prune 与旧资源的实际交互。若它会改变旧 Job 的可达性或执行顺序、争用活跃
RWOP 消费者、扩大授权或可能写入已有数据，按上述详细覆盖条件判定，不因「只新增文件」
而降级。若影响确实只限新建只读入口，通常做简要自查，并把合并后才能取得的 Pod/卷
实测列为部署验收待核验，不冒充静态审查已验证。

CI 的旧受控 `read-source-file.sh` 仅按 [`ci-integration.md`](ci-integration.md) 的能力确认、
固定版本和预算读取直接依赖源码或构建配置白名单的限定字段投影（`build_config_projection:1`，不返回全文）；投影 UNKNOWN 不能算已核验或无消费者，原始 diff 仍须审查。白名单之外的 GitOps Job YAML、
Helm values 仍不能补读。旧 helper 不因此获得新权限；拒绝或能力不支持不是配置不存在。审查者不得为填满自选覆盖表而
把无实际影响的旧配置列为必读入口，或以拿不到配置为由自动升为详细覆盖。反之，若
真实详细触发条件成立且旧配置内容是判定结果的必要证据，仍须标明取证缺口和
`incomplete`，不能用作者描述或本条说明代替固定版本的配置证据；该覆盖状态本身不代替全局阻断适用性判断。

另有独立的 [受限 K8s YAML 上下文](k8s-yaml-context.md)，只在可信能力共同协商后
补读必要 root `k8s/` 证据。它不扩展上述 shell helper，不改变详细覆盖触发条件，
不授权为填满覆盖表而遍历旧资源；无法取得必要证据仍保持覆盖状态 `incomplete`，是否阻断按固定事实和当前 diff 影响判断。

独立 [工作负载元数据](k8s-workload-metadata.md) 只补固定标签摘要和显式副本数，
不授权全文或最终 overlay 推断；与已准入 PDB 标签比较后仍须区分字面事实与线上验收。

独立 [固定 GitOps 身份上下文（planned）](gitops-identity-context.md) 仅补 project419 唯一路径
11个已支持对象的必要完整语义；不改变详细覆盖触发条件、旧取数权限或线上验收边界。
必要证据缺能力或被拒继续保持 UNKNOWN/incomplete，不用作者夹具代替真实固定源；取证能力缺失本身不自动阻断。

范围限本次行为及其直接调用者、必要桥接和直接下游，能判定入口最终结果即停止；不扩展为
全仓审计或历史债治理。沿用 [`review-data-contract.md`](review-data-contract.md) 和 CI 取证边界：
材料不全则列缺口，不把无法访问解释成不存在，不绕过认证、网络或用户授权限制。

依赖升级与宿主接线按 [依赖集成审查](dependency-integration-review.md) 复用固定版本证据，
不自动重复全量上游审查；必要集成入口仍按本节完成覆盖。
可信 CI 注入 `CODE_REVIEW_GITLAB_FIXED_SOURCE_ENABLED=true` 并协商
`gitlab-fixed-source/v1` 时，依赖证据按
[GitLab 固定源码契约](gitlab-fixed-source.md)先发现固定 root 依赖，再按完整项目/commit SHA
补读必要上下文；该独立通道不放宽本文的审查触发条件、敏感数据处理或其它专项契约，缺少能力时
维持旧 helper 权限。

补读决策、必要/可选证据和停止条件统一遵守 [diff 优先范围](diff-scoped-review.md)。
新协商的 CI 变量投影只是相关性线索，不代替必要的语义核验。

## Step 0 → Step 3：先列入口，再比较结果

1. 固定 base/head SHA，从原始变更提取分发点、公共方法及状态/副作用；在授权范围内核调用点、
   事件/路由注册及相关测试，按“入口 + 用户意图 + 相关条件”列清单。同一方法的不同调用意图
   不合并；只列本次相关的可达开关、provider 或状态组合，不做无界笛卡尔积。
2. 逐项追踪“触发 → 桥接 → 分发 → 最终页面/返回值/状态/副作用”，比较新流程与需保留的旧入口。
   实现仍存在不等于原入口仍可到达。按验收和旧契约区分保持、预期改变、回归；回归须证明同一
   前提在 base 可工作、head 失败及本 MR 的因果改动，不能把所有行为变化都报 bug。
3. 记录结论及前后证据：`verified` 另标 `preserved / intended_change / regression`；回归 finding
   仍需 Step 4 事实、归因与严重性复核。`not_applicable` 写排除理由和证据，不删除候选项；
   `unverified` 写缺少的源码、契约或必要运行证据及验证方法，不计为 confirmed bug。
4. 静态链路足以证明时不强求 E2E，也不声称已运行验证。测试须覆盖实际入口、相关意图并绑定
   revision；测试文件存在、CI 总体 success 或共享方法覆盖率高不能替代入口核验。
   外仓调用者绑定仓库和固定 revision，拿不到必要源码则标未核验。

简要自查用短句即可；详细覆盖按下述 schema 记录。主报告第 4 段只保留覆盖结论、关键证据
定位和未决缺口，不重复展开覆盖表或 JSON。

## Step 4：漏报自查与详细覆盖复核，即使 finding 为零

所有行为变更在总结前重新从原始变更检查入口、意图和条件是否遗漏，不能只复核已报告 bug。
简要自查由当前审查者完成，不为此增派 agent。

详细覆盖复用现有“追溯链路审查员”。支持独立 agent 时，提供固定 diff、范围来源和必要调用
文件，**不先给主审的 finding、结论或覆盖表**；独立列入口/意图/条件及证据，再对账。
prompt 见 [`review-roles.md`](review-roles.md)。没有可靠独立 agent 时，单 agent 重新枚举再对账，
记录 `self_check` 和“未独立漏报复核”；不能换角色名或 reviewer ID 声称独立执行，不循环重审。

保留主审及复核/重枚举两份实际记录与执行标识。只统一同义 ID，不静默删项制造集合相等；
缺项补审前标 `unverified`，新候选 bug 回到 finding 复现验证。完整性依赖原始材料和重新枚举，
不由勾选数量证明。

## 测试材料与源码审查覆盖分开判断

MR 描述/附件是可用测试材料，本地 L3 受限且有具体说明、平台未采集测试结果或发布关系
未知，按 `l3-release-gate.md` 完成评审；不把这些情况填成行为覆盖 `unverified/incomplete`。
行为记录核验的是实际入口、意图与代码变化；运行验证未执行单独注明，不虚构执行成功。
真实入口源码未读到或未完成必要枚举才属于本节的审查覆盖缺口。

red/green commit 顺序、同一测试先失败后通过的历史轨迹属于 TDD Level 或团队成熟度评估，
按对应 TDD 规则处理；缺少这类历史证据不能单独使当前行为覆盖或审查 `incomplete`。
physical/device L3 执行、执行凭证和部署后验收属于测试与验收状态，不是源码入口覆盖条件，
也不能替代源码审查。反过来，即使已有通过的单测、物理 E2E 或部署验收，若必要的变更入口、
直接调用方/桥接/下游源码未读，或入口枚举和漏报对账未完成，仍保留行为覆盖缺口并标
`incomplete`；不能用测试结果填补源码证据。

## 记录校验与完成条件

仅详细覆盖要求 coverage JSON，固定 commit 对在总结前必须运行随包检查器。
JSON 只作内部临时记录，不在主报告重复展开。检查器只读 stdin，不联网、不取源码、
不执行记录中的命令、不写 MR；证据记录只含定位信息，不含完整 diff、token 或用户数据。
使用可信的随包脚本，不执行被审 MR 提供的同名脚本。CI 可暂存本次执行记录，不上传或
提交为报告 artifact；最终仍按现有 5 段格式输出。

```bash
node <skill-path>/scripts/validate_behavior_coverage.cjs <fixed-base-sha> <fixed-head-sha> < coverage.json
```

SHA 参数来自 Step 0 固定的 revision，不能从待校验 JSON 自取以绕过旧版本检查。记录结构：

```json
{
  "schema_version": 1,
  "base_sha": "<40位base SHA>", "head_sha": "<40位head SHA>",
  "reviewer_id": "<实际主审执行标识>",
  "scope": {"status": "complete", "evidence": [{"revision": "<head SHA>", "locator": "<完整范围索引>"}]},
  "applicability": "required",
  "entries": [{
    "id": "<入口/意图/条件的稳定ID>", "entry": "<调用点到分发点>",
    "intent": "<用户意图>", "condition": "<相关条件>",
    "before": "<旧结果>", "after": "<新结果>", "expected": "<应有结果及依据>",
    "status": "verified", "outcome": "preserved",
    "before_evidence": [{"revision": "<base SHA>", "locator": "<file:line>"}],
    "after_evidence": [{"revision": "<head SHA>", "locator": "<file:line>"}]
  }],
  "audit": {
    "base_sha": "<base SHA>", "head_sha": "<head SHA>",
    "reviewer_id": "<实际复核执行标识>", "mode": "independent", "status": "complete",
    "required_entry_ids": ["<独立枚举并对账后的ID>"],
    "evidence": [{"revision": "<head SHA>", "locator": "<调用清单/源文件位置>"}],
    "notes": "<枚举依据、补审项和实际执行记录位置>"
  }
}
```

- 本仓前后证据必须分别包含固定 base/head 的定位。外仓证据可追加 `repository`，并绑定
  该仓完整 SHA；不允许用浮动分支替代。本次新增入口的 before 证据可引用 base 的注册表/
  完整树索引，说明该入口尚不存在，而不是捏造旧文件行号。
- `regression` 另填 `finding` 引用；`not_applicable / unverified` 填 `reason`。
  `required_entry_ids` 包含所有候选项（含有证据排除的项）。schema 保留
  `applicability=not_applicable` 的兼容形式（`entries=[]`、顶层 `reason` 和 scope 证据、无需 audit），
  不因此要求无行为变更的审查生成 JSON。
- `self_check` 的 reviewer ID 必须与主审相同；`independent` 必须不同。ID 和证据必须来自
  实际记录，不能为了过校验伪造。检查器只检查格式、SHA 与集合对账，无法证明独立性、
  证据位置真实或入口完整；两边同时删项仍可能通过，不能据此声称没有遗漏。
- 退出码 `0`：记录完整或确有依据不适用；`1`：覆盖未完成；`2`：输入/调用无效。
  `complete` **不是审查通过**：含已确认 bug 的完整记录也会返回 0。
- 必要行为存在未核验项、范围不全，或应做的详细覆盖对账/复核未完成时，审查状态为 `incomplete`；不得报告
  “无回归”或覆盖 complete，不把覆盖缺口计入产品 bug。门禁按全局确定性政策处理：有直接 diff 风险且满足固定证据与解除条件才阻断；否则保留覆盖缺口并可有条件通过。已确认红线仍按原规则阻断。
- 详细覆盖的检查器不可用时如实记“未执行”，不声称机器校验通过；未提交工作树没有固定 head，使用
  实际 diff/相关文件摘要绑定快照，人工执行同样的清单对账并明确说明。只读取证缺口仍须
  标未完成，不能因改用人工就跳过检查。新增提交或快照改变后，旧记录不可用于新结论。

这是 Skill 执行要求和记录完整性检查，不是已经接入所有调用方的强制平台门禁。
仓库 CI 只运行检查器自身的契约测试，不自动验证每个业务 MR 的行为覆盖记录。


固定 StreamPark 外仓依赖仅在独立协商 `gitops-owner-fixed-context/v1` 后，按
[固定 owner 取证契约](gitops-owner-context.md) 核对1146/!2810到419的两固定提交、
完整身份投影和五文件实际Git闭包。作者快照不能替代该权威取证；缺失则保持incomplete。
该能力不扩大通用源码/YAML权限，也不替代部署后Role-only与运行验收。
