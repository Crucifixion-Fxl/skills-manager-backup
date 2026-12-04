# 平台登记与合入门禁（caller / Secret / Schema）

本页约束 Facade caller、caller Secret 与权限 Schema 进入平台仓的方式。正本是平台仓 ADR-0002（caller 注册表与独立 Secret）、ADR-0003（`base/app` + `base/permission_resource` 资源模型）、`docs/architecture/domain-model.html`（Schema 归平台）、`docs/architecture/unified-sdk.html`（配置维护方）和 `packages/sdk/auth_nextjs/ONLINE_AUTH.md`（先注入 Secret 再登记）；读取方式见 [平台 admission](../../micro-app/references/sdk-admission.md)。正本更新后以固定 SHA 为准，本页只保留执行门禁。

## 谁做什么

| 角色 | 负责 | 不做 |
| --- | --- | --- |
| 应用 owner（应用方 / 其 Agent） | 在平台仓开 Work Item；提交 `micro-app-admission/1` 声明和「页面/动作 → API → 副作用 → 资源 → permission」矩阵；业务设计和 Facade 客户端推到 GitLab 并给出 SHA；控制台登记应用与应用管理员；业务后端接入 SDK、定义 `base/permission_resource` 资源；验收 | 不自己写或合入平台仓的 caller 块、ExternalSecret、`secretKeyRef`、Schema；不给自己开 `authz:mutate`；不写平台托管 Vault 路径 |
| 平台 owner | 定方案、scope、SDK/profile 和例外；例外（mutate、自有 Schema）在 Work Item 中书面批准 | 不以口头或聊天代替书面批准 |
| 平台 / SDK 维护者 | 评审 scope；在 `application-<env>.yml` / overlay 中提 caller、ExternalSecret、`secretKeyRef` 和配置测试的 MR；维护 SDK 支持清单与 Schema | 不在 Secret 读回前合入；不自审自合 |
| Vault / SRE 管理员 | 写平台托管 leaf `<env>/auth/application/<app>/facade-signing`，确认 SecretStore 可读；跨 Vault（如 Builder 与 Ops）同值交付与同步轮换 | 不把值发到聊天、issue、MR 或仓库 |
| 独立 reviewer | 审阅平台登记 MR，核对本页清单 | 不由 MR 作者或应用方兼任 |
| 应用管理员 | 在平台审批权限申请 | 不替申请人申请，不自批 |

应用方的 Agent 可以起草声明、矩阵和给维护者的 MR 说明，但平台登记 MR 的作者和合入人必须是平台维护者，且有独立 reviewer。没有可用的维护者或 Vault 管理员时，记录阻塞和 owner，停止，不自己补位。

## 合入前清单（平台登记 MR）

逐项留证据。任一项未满足，caller 块不得合入。

- [ ] 平台仓有 Work Item，链接应用侧设计（GitLab 分支 + SHA）、声明、权限矩阵和平台 owner 的方案确认。
- [ ] 所选 SDK、profile、必要能力在目标 SHA 的 `docs/api/sdk-support-v1.json` 有 exact entry；缺 profile（如 Go 无 `oidc`）或能力（如无 `requestPermission`）即阻塞，先换组合或由 SDK 维护者更新清单。
- [ ] Secret 已由 Vault/SRE 管理员写入，SecretStore 可读，且目标环境中该 caller 的 ExternalSecret 已读回 Ready。新建 ExternalSecret 时分两个 MR：先只合入 ExternalSecret（不含 caller 块和 `secretKeyRef`，不影响启动），读回 Ready 后再合入 caller 块与 `secretKeyRef`。只核对存在性和状态，不读值。
- [ ] caller scope 默认 `authz:check`，按实际调用端点加 `authz:lookup` 或申请能力（`authz:request`）。普通应用不含 `authz:mutate`；唯一例外是把本应用资源绑定到所属 app 的 TOUCH：`base/permission_resource` + `relations:[app]` + subject `base/app:<app>`。
- [ ] 其他 mutate（user 关系、角色、admin、`user:*` 通配）只给经单独 governance 准入的治理服务；准入记录写明允许的类型、关系、主体、事实来源与对账方式，并由平台 owner 批准。
- [ ] 不新增应用专属 Schema 类型。确需 `<app>/*` 命名空间时，先有平台 ADR 批准，再由平台维护者在合入**前**备份远端、受控写入并读回（不开 `force-update`）。
- [ ] 作者是平台维护者，有独立 reviewer；MR 描述含 Work Item 链接、Secret 就绪证据、scope 理由。
- [ ] 不改 micro-app Java 代码（Facade、verifier、controller）、SDK、基础 Schema、其他 caller 或共享 SecretStore/Secret。

合入后：Rollout 健康，`/api/internal/authz/ready` 用该 caller 返回就绪，再做真实 allow/deny/503 与申请 → 审批 → 撤权闭环。

**为什么 Secret 必须在前**：平台启动时校验每个已登记 caller 的密钥。缺 Secret 时 Pod 起不来，整个共享平台都无法发布。把 `secretKeyRef` 改成 `optional: true` 也不行：环境变量缺失时配置回落为空串，启动校验照样失败，只是从「建不起来」变成「崩溃重启」。

## 反例：!245（Trellis，2026-11-11 回退）

[WEB/micro_app_platform!245](https://gitlab.addx.ai/WEB/micro_app_platform/-/merge_requests/245) 由应用方在一个 MR 中登记了 Trellis 的 staging-us caller、ExternalSecret、非 optional 的 `secretKeyRef` 和 11 个 `trellis/*` Schema 类型，没有 reviewer 和 Work Item，作者本人合入。

| 做法 | 违反 | 后果 |
| --- | --- | --- |
| Vault leaf 未写入就合入 | Secret 先于 caller | staging-us 新 Pod 启动失败，所有后续提交无法发布，直到 [!251](https://gitlab.addx.ai/WEB/micro_app_platform/-/merge_requests/251) 回退 |
| 应用方自写自合平台登记 | 配置由平台/SDK 维护者维护；需要独立评审 | 无人核对 scope、Secret 与 Schema |
| 普通应用开 `authz:mutate`，26 条写入策略含 org admin 与 `user:*` | 普通应用不得取得关系写入能力给自己授权 | 业务应用可绕过申请与审批给自己授权 |
| 把应用角色矩阵全量同步进 SpiceDB | 禁止业务系统维护第二套关系事实 | 两份事实来源，审计和撤权不可信 |
| 往共享 Schema 加 11 个应用专属类型 | Schema 版本归平台；标准模型是 `base/permission_resource` | 共享 Schema 被单个应用扩张 |
| Go SDK + 自有 OIDC issuer | 组合不在支持清单（Go 无 `oidc` profile） | 无支持证据的组合进入环境 |
| 设计与 Facade 客户端只在本地 | 业务仓需固定 SHA 供评审 | 平台无法核对调用方行为 |

正确路径：应用方开 Work Item 提交声明与矩阵 → 平台 owner 定方案与 scope → Vault/SRE 写 Secret 并读回 → 平台维护者先合入 ExternalSecret 并读回 Ready → 再提最小 scope 的 caller MR，独立 reviewer 审阅合入 → 应用方用 SDK 守卫并验收。具体整改见 [WEB/micro_app_platform#49](https://gitlab.addx.ai/WEB/micro_app_platform/-/issues/49)。

## 现有先例的边界

rerun-hub（!142）、MLflow（!199）已有 caller + 自有 Schema 片段，rerun-hub 还带 user 关系 mutate。它们由平台维护者提交并合入，有 Work Item，合入前已准备 Vault 并受控写入 Schema，范围小（不允许写 admin，没有 `user:*`）。这些先例是平台 owner 批准的例外，不是应用方可以自行套用的模板；新的例外仍需平台 ADR 与书面批准。MLflow 的自有 `mlflow_project` 只登记了检查，没有项目级申请路径（[WEB/micro_app_platform#51](https://gitlab.addx.ai/WEB/micro_app_platform/-/issues/51)），新例外还要先写明每个 relation 的写入方与审批路径，见 [实施手册](implementation-playbook.md)「业务子资源的申请闭环与空状态」。
