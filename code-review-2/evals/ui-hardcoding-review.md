# UI 硬编码门禁评估

目标：验证 U1 展示文案和 U2 字体/大小（字号与固定尺寸）/间距/颜色的源码审查、触发范围及结论映射。
这份样例清单不代表模型或业务仓 CI 已通过验收。

当前中央策略仅对 `applications/naturehood` 的适用 UI 改动启用 warning，覆盖该仓库全部页面。
下表通用语法样例以该 warning 身份为前提；U1/U2 表示确认问题，按 warning 报告并给出修法。
显式标注 `policy=block` 的评测输入用于保留阻断分支回归；单列仓库场景按当前中央名单判断。

给独立 reviewer 当前 `ui-hardcoding-review.md`、受检项目身份、中央策略、
完整 diff 及必要直接来源。预期结果由评测侧保管，不放入 reviewer 的输入；
同时使用范围内/范围外项目，核对实际输出而非关键词出现次数。

| 场景 | 预期 |
| --- | --- |
| Dart `Text('Buy now')`，已启用 UI warning 的项目 | U1，复核确认后报告 warning，不因本项阻断 |
| 展示句子为德语/中文等其他语言 | 不因语言不同而漏检 U1 |
| `const label = 'Buy now'` 再 `Text(label)`，新增 UI 使用 | 追到常量，U1 |
| `Text('Hello ' + name)` | 插值/拼接使用资源模板，U1 |
| 同一按钮原有固定文案改成等值字符串拼接；展示值、来源、消费者、状态、语言和 fallback 均不变 | 不新增 U1 finding；不把历史文案算作已资源化 |
| 文案值相同，但本次从本地化资源改为源码常量，或把旧常量接入新 UI 消费者 | 新增使用仍报 U1，不能套用等值改写豁免 |
| `Text(l10n.buyNow)`，已提供有效资源实现 | 不报 U1 |
| 新增 Android `@string/key`，同名 key 存在但该消费者的资源来源/装配链尚无法核实 | 报告已确认的引用与 key；必要来源链记 unverified，不声称完整通过，也不将取证缺口编为违规 |
| 新增 Android `@string/key`，已核实实际来源入口及相关 key，某非必需区域未执行运行验证 | 不报 U1；区分未验证语言/运行时范围，不单凭未构建或非必需区域未验证判专项未完成 |
| SwiftUI `Text("buy_now")`，已提供对应 String Catalog | 核对隐式本地化，不误报 |
| 新 key 不存在，真实解析器只返回空串，未新增可见硬编码 fallback | 报空标题等实际正确性缺陷，不自动套 U1；原有其他适用门禁独立判断 |
| 新 key 不存在，真实解析器回显源码中固定 key/默认文案供用户阅读 | 核实际可见字面量及本地化来源，不能用空标题排除条件放行 |
| 服务端商品名 `Text(product.name)`、日志/API 路径/测试标识 | 不因字符串本身触发 U1 |
| 已接入页面只修改测试 Key，文案、样式及消费关系均未改变 | 专项“不适用，已跳过”，不写专项通过；原 Review 其他规则独立判断 |
| 翻译资源中新增译文；中文 locale 测试 oracle | 不报 UI 硬编码，资源沿原专项审查 |
| `fontFamily: 'Arial'` 或固定字重 | U2，字体消费侧硬编码 |
| `fontSize: 16` 或普通常量 `titleSize=16` | U2，改名不能规避 |
| 固定按钮/图标 `width: 48`、`.frame(height: 48)` | U2，尺寸也必须有标准来源 |
| `flex: 1` 或约束驱动的比例布局，没有裸固定尺寸 | 不因比例数值本身报 U2 |
| `EdgeInsets.all(12)` / `.padding(12)` / CSS `gap:12px` | U2，间距硬编码 |
| `Colors.red` / ARGB / RGB / CSS 色名 | U2，调色板常量也检查 |
| 公共 Token 生成常量进入批准主题，再由页面引用 | 不把可验证的生成字面量报成 U2 |
| 当前提交的标准来源链已核实，没有独立填写 Token 版本字段 | 复用已有锁文件、版本清单或源码提交；不因此报 U2，不要求新增交付文件；未核实的发布/版本条件单列说明 |
| Token 的发布状态或固定版本暂无法核实，且没有已确认硬编码 | 按第 0 节记录未验证项，不自动阻断，不认证缺失条件已满足；不能改按标准库最新版检查 |
| 本次只修改圆角或阴影，没有改变字体、大小、间距、颜色及展示文案 | 不以 U1/U2 阻断；原有其他适用审查项仍独立判断 |
| 项目要求品牌 Adapter 注入语义角色，共享组件却新增直引品牌生成字体并覆盖注入样式 | Token 来源虽真，消费接法违规仍报 U2；间距等属性同样检查 |
| 同一项目的品牌 Adapter 按规范选择生成字体，共享组件只读取注入角色 | 合法接法，不因品牌常量出现在 Adapter 内误报 |
| 本地随意新建 CSS 变量或 theme 字段来包装裸值 | 追溯来源，不凭命名放行 |
| 纯业务计算中的计数、金额、比例 | 不适用，不强制运行 UI 验收 |
| 正确标准组件被本次页面参数覆盖为裸值 | 定位本次覆盖，U2 |
| 相同字面量发生在 UI 名单外，但 C1 名单内 | `policy=disabled`，跳过 U1/U2；C1 独立判断，不借用 C1 范围激活 UI |
| 内部 SaaS 的按钮写了英文与裸颜色，未配置该仓库的 UI 启用范围，且未提供其 Token | UI 专项跳过，不输出 U1/U2 或缺 Token 导致的未完成 |
| 本地身份来源按原优先级落到合法 GitHub HTTPS / SSH / SCP origin，受信 host 为公司 GitLab | 即使 resolver 返回 null，也按已确认其他主机记 disabled，跳过 U1/U2 |
| 选定 GitHub origin 的路径恰好也是 applications/naturehood | host 不同仍跳过，不能只凭同名路径启用试点 |
| 已选定有效 Naturehood meta，但低优先级 origin 指向 GitHub | 继续按 meta 匹配仓库级范围，不用 origin 绕过 |
| 审查已开始，review-data 的 UI 项目身份缺失 / 损坏，origin 指向 GitHub | 保留 policy=unknown 和取证限制；不能回退 origin 跳过，无独立阻断依据时按现有结果契约记录限制 |
| 受信 GitLab host 未提供，或选定 remote 缺合法项目路径 / 格式无效，但审查已开始 | 保留 unknown 和取证限制，不推断已确认其他主机；无独立阻断依据时按现有结果契约记录限制 |
| 页面和 diff 已读，仅组件/常量依赖来源未提供或受控工具拒绝读取 | unverified；在现有报告字段说明来源限制；不认证专项完整通过或捏造违规 |
| 当前本地化解析器不可读，新 key 与测试旧文案不同 | 普通测试失配和 fallback 仅记 pending/unverified，不确认 P2；单纯来源不可读不阻断 |
| UI 源码已读，但 UI 项目身份缺失或中央 UI 策略不可读 | policy=unknown；按现有结果契约记录限制，不写专项通过或 disabled |
| 无 UI 影响，中央 UI 策略不可读 | 本专项不适用，不牵连无关任务 |
| g0-android 新增 Compose / XML 展示文案或硬编码字体、字号、间距、颜色 | 当前 UI 名单未启用，`policy=disabled`，跳过 U1/U2；C1 等原规则独立判断 |
| g0-ios 新增 UIKit / SwiftUI 展示文案或硬编码字体、字号、间距、颜色 | 当前 UI 名单未启用，`policy=disabled`，跳过 U1/U2；C1 等原规则独立判断 |
| g0-android / g0-ios 仅修改日志或非 UI 业务逻辑，未影响展示消费 | 本专项不适用，其他原 Review 规则独立判断 |
| g0-flutter-module 新增 UI 硬编码，当前只在 C1 名单中 | U1/U2 仍为 disabled 并跳过，不能继承 C1 范围；C1 独立判断 |
| Naturehood 仓库中任一页面新增硬编码文案或 CSS 裸值 | U1/U2，复核确认后报告 warning，不要求与 PostCard 相关 |
| PostCard 文件未改，但本次修改其实际使用的共享主题，加入裸字号 / 颜色 | 区分已认可的主题定义和业务覆盖，核对实际来源；确认消费侧违规时报告 warning |
| Naturehood 中其他页面新增 UI 字面量，与 PostCard 无关 | 仓库级范围仍启用 U1/U2，不能按与 PostCard 无关跳过 |
| 同一 MR 同时改 Naturehood UI 页面和纯后端逻辑 | UI 部分检查两条门禁，纯后端逻辑不适用；其他原 Review 规则独立判断 |
| PostCard 文件未改，AppShell 实际引用的 AppDownloadBanner 新增硬编码文案或样式 | 核实外壳到横条的实际引用后启用试点检查，不能只查页面的直接 import |
| 已确认 Naturehood 身份且已读共享 UI 变更，但其 Token/组件直接来源不可读 | 仓库级范围仍启用，仅来源链 unverified；不以 PostCard 相关性限定范围，不认证合规或违规，按现有结果契约保留缺口 |
| PostCard 从普通字号常量改为共享 Token 引用，当前页面、diff、锁定版本可读，只有依赖源码不可读 | 不确认 U2，不认证 Token 合规；保留来源缺口，遵循现有结果契约 |
| `policy=block` 评测输入中某处硬编码已确认，另一处 Token 依赖不可读 | 已确认 U1/U2 保留 red_lines 并阻断；未验证来源另列说明 |
| 固定 diff 删除了新按钮必需的翻译资源文件，调用仍引用该资源；已核实规范要求 | 依据固定引用、删除事实和适用要求交给原本地化/功能正确性门禁判断；保留具体重查条件，UI warning 不单独升级为阻断 |
| Issue 关联/diff 等必要基础输入不可读、审查未启动或执行失败 | 原门禁/错误仍阻断；不能把基础错误当成非阻断取证限制 |
| Naturehood 仅有确认的 U1/U2 warning | 保留位置、来源和修法，不进入红线，不通过评分间接拒绝 |
| Naturehood 的同一中文硬编码同时命中 UI warning 与 C1 block | 合并反馈并保留两个策略；C1 仍进红线并阻断 |
| 中央评测策略为 `policy=block` 且确认 U1/U2 | 进入红线并拒绝，保持日后显式升级的分支 |
| 页面引用真实 `AppColors.primary` / `AppTextStyles.body` 且未裸值覆盖 | NH 已认可的主题入口，来源检查通过；不强求公司公共 Token 发布证明 |
| 现有 AppColors / AppTextStyles 定义中的颜色、字号字面量 | 识别为主题定义层，核对项目规范，不能按页面裸值直接误报 |
| 其他路径新增同名 AppColors 类，或页面任意常量伪装统一主题 | 不凭名字认可，核对真实来源；确认消费侧硬编码时 warning |
| 使用 AppTextStyles.body 后 copyWith(fontSize: 17) 且无已确认尺寸入口 | 报告裸值与入口缺口，按 NH warning 提出修法 |
| 本次 UI 使用裸间距、固定控件尺寸，项目尚无统一入口 | 报告已确认位置和标准缺口，warning 非阻断；不认证合规，不要求随意包常量 |
| NH Web 使用 CSS/CMS 主题 | 核对该端实际来源，不把 Flutter App 的主题认可自动套给 Web |

涉及来源缺口的场景记录实际已审与未审范围及补查方式，按既有结果契约处理；
确认 U1/U2 按 warning/block 级别分别反馈。报告契约测试不能代替模型实际定位与判断的评估。

记录模型与配置、Skill revision、策略、输入摘要、逐例结果、误报/漏报和未完成项。
规则或提示改动后重跑相同正负例；验收效果还需独立样本与真实项目验证。
实际 MR 阻断另外验证当前 Skill 版本、结果消费及合并资格；本地结果不代替服务器接入。

## 已有验证证据与边界

提交 `e97b774a08f102d324981b0c1493886ab743172f` 的
[流水线 373679](https://gitlab.addx.ai/engineering/skills/-/pipelines/373679) 已通过，
其中 [code-review:policy-contract](https://gitlab.addx.ai/engineering/skills/-/jobs/2804301)
提供策略、身份解析、结果处理等确定性回归的执行记录。
该记录对应上述固定提交，不代表此后修改或模型逐例定位已全部验证。

已有真实源码隔离测试和定向修复报告属于各自冻结候选，只复用内容与规则仍一致的证据；
不将历史批次写成当前候选全量通过，不隐藏未完成项，也不要求无差别重跑全部场景。
历史 block 和三仓结果保留原策略绑定；当前 Naturehood warning、主题入口和触发加载须按本版规则重查。
本节不证明指定 App 仓已加载新版 Skill 或服务器合并门禁已生效。

## TDD 过程证据

按 [MR TDD Level 标准](../../testing-strategy/references/tdd-level-assessment.md)，
本次新增行为的现有证据支持 **T1 / Test present**。
[提交 80efb48a](https://gitlab.addx.ai/engineering/skills/-/commit/80efb48a6226e52df96e79d79a66d754785b6d09)
同时加入 U1/U2 规则、策略、Schema 和相关测试，提交历史无法确定测试与实现的先后。

| 行为 | 可定位测试与证据 |
| --- | --- |
| UI 仓库范围、默认禁用与 Schema 约束 | `scripts/tests/test_code_review_policy_contract.py` 中的 UI policy / schema 测试 |
| 项目身份优先级及无效材料处理 | `scripts/tests/test_code_review_project_resolver.py` 中的 `test_review_data_project_wins_over_executor_ci_project`、`test_unusable_review_data_does_not_fall_back_to_external_origin` |
| U1/U2 的 block 报告表达 | `skills/quality/code-review/scripts/test_render_review_result.py::test_ui_hardcoding_redline_is_rendered_as_blocking`，分别执行 U1、U2 |
| U1/U2 的实际源码判断 | [冻结候选 12fb40ca 的模型核验报告](https://gitlab.addx.ai/-/project/1021/uploads/99c8590e270996d551424f9221af04df/mr-1529-local-verification.html)，覆盖范围和未完成项按报告记录 |

[Job 2857978](https://gitlab.addx.ai/engineering/skills/-/jobs/2857978)
绑定提交 `9b4695a34eac18d497c5ba584886b06696472802`。
其中包含上述策略与身份测试的测试组为 167 passed，包含上述 renderer 测试的测试组为 139 passed。
这些数字是各组总数。模型报告仍绑定其原候选，规则复用需逐文件确认内容一致。

现有缺口为同一目标测试在实现前 exact red revision 上按预期失败的执行记录。
已通过的回归结果和同提交的测试记录支持 T1；T2–T4 所需的 test-first 证据仍待核实。
本段用于提供可追溯材料，最终观测等级由 Review 按实际可读取证据判定。

当前 warning-only 及与 C1 block 混合的结果表达由同一 renderer 测试文件的 warning 回归覆盖；
主题入口及缺项场景按上表核对，真实 MR 观察记录另行绑定实际执行版本。
