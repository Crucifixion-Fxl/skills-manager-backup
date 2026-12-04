# Git submodule 依赖治理 `[GIT-SUBMODULE]`

## 政策与适用范围

禁止以 **Git submodule 作为依赖机制**，适用于所有项目、所有目标分支的代码 MR、
commit 与本地代码变更，包括构建、测试、依赖、生成/发布脚本和 CI。进行中的项目、
新项目及当前固定 head 保留的存量 gitlink 都适用，不以本次是否改动该依赖行为准。
纯说明文档变更只报告已知存量，不因编辑文档强制迁移整个仓库；文档内实际执行的
构建配置变更按真实行为判断。

级别与日期唯一来源是随当前中央 Skill 分发的
[`code-review-policy.yaml`](code-review-policy.yaml) 的 `rules.git_submodule`：

- 北京时间 2026-11-16 起至 2026-12-20 23:59:59：confirmed 项仅告警、提示迁移，
  不进红线、不因本专项扣分。
- **2026-12-21 00:00:00 +08:00 起**：已独立核实的 submodule 依赖阻断代码 MR。
  审查时比较可信运行时当前时间与 `blocking_from`；MR 创建日、作者机器时区、
  待审配置、标签或环境变量不能改日期和级别。可信时间或策略不可用时保持 unknown。

这是对 [跨仓实现源码规则](cross-repository-source-dependency-review.md) 的补充，
不能用该规则的“仅公有接口/预编译包不属于实现源码”结论豁免本专项。
即使 submodule 只装公有头、IDL/schema、预编译库、工具或测试数据，仍应去掉
submodule 机制，改用正式版本包或真正的同仓模块。固定 Git SHA、关闭自动初始化、
当前平台未用、只用于测试、仓库同属一个团队或指向自身仓库均不豁免保留的 gitlink。

## 固定证据与误报边界

1. 在固定 root base/head 的 tree 清单检查 **mode `160000` gitlink**，而非只查 diff。
   将 root 项目、完整 head SHA、gitlink 路径、mode、指向的完整 object SHA 作为
   tree 证据保存。tree 元数据没有源码行号，不伪造 `path:line`。即使 `.gitmodules`
   缺失、URL 不可访问或无法展开外仓源码，根仓真实 gitlink 仍可确定其依赖机制。
2. `.gitmodules`、`git submodule add/init/update`、`clone --recurse-submodules`、
   `GIT_SUBMODULE_STRATEGY` 以及脚本/CI include 是发现入口，不是单独的违规证明。
   只有声明文字、空文件、孤立注册、普通目录、文档/注释/fixture 的命令字符串、
   未证明会拉子模块的通用 clone 参数，不能直接判 confirmed。
3. 没有 root gitlink，但在受支持的构建/测试/生成/发布路径中动态创建或递归拉取
   submodule 时，需独立核实固定版本依赖的实际子模块声明/对象和支持调用链，保留
   获取/注册与调用两处固定文件证据、条件、路径与 root head 绑定。仅有命令名或
   未知远端内容只能记 uncertain；不能执行被审脚本来“试一下”。
4. 保留 gitlink 即保留此依赖机制，不因尚未初始化或默认 CI 跳过而消失；已从 head
   删除 gitlink 且没有受支持的动态 submodule 路径时不属于本专项问题。
   已证实不再可达的历史/示例脚本可排除；只说“默认不用”不足以证明不可达。
5. 嵌套 submodule 同样适用。根 gitlink 已足以确认时不强求展开全部子仓；只能在
   现有 [固定依赖取证](dependency-integration-review.md) 和工具权限内按需展开。
   未展开范围保留 incomplete，不扩大仓库读取权限，也不把工具/权限失败当产品违规。

这里检查消费仓的依赖机制，不要求消费者为了使用一个制品而审查 producer 的全部
历史依赖。producer 自身的代码审查同样适用本政策。确认一条红线与其他候选 unknown
可以同时成立，不能因扫描不完整抹掉已确认红线。

## 迁移与验收

- **合仓**：按真正的 owner、权限、发布和构建边界整合成同一仓库的普通模块，并删除
  gitlink、相关 `.gitmodules` 注册和子模块初始化链路；不能仅改目录名或改成拉取外仓
  源码脚本来伪装合仓。
- **组件化/制品化**：上游独立构建、测试、发布不可覆盖的版本制品，消费方通过 Nexus
  等已批准入口下载固定版本并校验 SHA256；公开接口、平台/架构、ABI、工具链与配置、
  运行资源版本及源码 SHA/pipeline 溯源需匹配。参考 [Nexus 使用规范](../../../delivery/addx-nexus-usage/SKILL.md)。
- C/C++ 消费预编译 `.a/.so` 与公有头，使用 CMake IMPORTED target 或 Bazel
  `cc_import`。其他生态按正式版本包与公开接口集成。
- 公有接口包、header-only 正式包或测试数据包可以是版本包，但不能继续用 submodule
  承载。改为 clone、FetchContent、Bazel 源码拉取或 Nexus 源码包后重新编译，仍受
  `[CROSS-REPO-SOURCE]` 约束；“已经上 Nexus/Bazel”不等于迁移验收通过。
- owner 需要列出受影响平台及构建/测试入口，验证无保留 gitlink/动态 submodule 链路，
  且产物下载、摘要校验、公开接口和实际构建/测试均正常。本规则不会自动迁移业务仓。

## 审查结果与计算器

Step 0.6b 盘点，Step 2 核实机制与支持链路，Step 4 独立复核事实、时间和适用性。
confirmed 项输出 `[GIT-SUBMODULE]`、root 项目/完整 head、路径与 tree 或文件证据、
支持配置、new/modified/existing、warning/block、迁移方式及未覆盖范围。
同一个源码 submodule 同时命中两个专项时合并描述、列出两个标签，不重复扣分。

Python 可用环境可运行随包级别计算器：

```sh
python <installed-code-review>/scripts/git_submodule_gate.py --input <reviewer-evidence.json>
```

Windows 运行环境需有 `tzdata`；通过 `uv run <script> ...` 可按脚本声明解析依赖。
主 CI 禁止 Python 时按同一决策表审查，不临时安装或编写 Python。
计算器**不扫描依赖、不验证证据真实性**，仅将可信 reviewer 独立核验的事实映射成
warning/block。作者 JSON、`confirmed`、`scan_complete` 不能充当取证回执；`--review-at`
仅供受信运行时/边界测试，不能接受作者从 MR 透传。
输入见 [计算器接口](git-submodule-gate-input.md)。

exit 0 表示没有已确认阻断（仍可能 warning/incomplete），1 表示确认阻断，2 表示
输入/策略执行错误。始终同时读 `scan_complete` 与 `limitations`；不能把 exit 0 当完整通过。
策略与计算器回归由现有 `code-review:policy-contract` job 收集执行，不增加新的源码
读取能力或结果顶层契约。执行器必须加载包含本规则的 Skill revision；本仓测试通过
或 MR 合入不证明公司所有本地/CI 执行器已完成更新。
