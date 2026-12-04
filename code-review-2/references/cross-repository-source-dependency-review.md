# 跨仓库源码依赖 `[CROSS-REPO-SOURCE]`

## 政策与触发

所有项目、所有目标分支的代码 MR/commit/本地改动均适用。代码包括功能、测试、依赖、
构建、生成/发布脚本和 CI；不能只扫描 `.gitlab-ci.yml`。纯文档变更只报告已知存量，
不要求因文档编辑迁移整个工程。文件后缀不是唯一依据：文档内可执行构建配置变化仍按实际行为分类。

级别与日期唯一来源是当前加载的中央 Skill 随包
[`code-review-policy.yaml`](code-review-policy.yaml) 的 `rules.cross_repository_source`：
北京时间 2026-11-16 开始宽限，**2026-12-21 00:00:00 +08:00 起阻断**。
比较可信运行时当前时间与 `blocking_from`，含临界时刻；不要按 MR 创建日、作者时区、
描述中的日期或客户端环境变量决定。没有可信时间/策略时报告 unknown，不猜测已生效。
本地和 CI 使用相同规则；业务仓、MR、标签、待审配置不能改日期、级别或自行豁免。

宽限期内 confirmed 源码依赖只记 ⚠️ 建议改进，不进红线、不因本专项扣分。
生效后，代码变更 head 中**仍然活跃的存量**也属于确定性政策红线，不享受
pre-existing 豁免；新旧代码行位置不改变该政策适用性。必须先独立核实事实与适用性，
不能跳过 Step 4 复核。源码读取/搜索失败、工具错误与不确定候选本身不算产品违规。

## 与 submodule 机制规则的关系

同时适用 [Git submodule 依赖专项](git-submodule-dependency-review.md)。本专项的
“公有接口/预编译制品不是实现源码依赖”仅是消费内容判断，不能豁免 submodule 机制。
保留 gitlink 或已确认支持的动态 submodule 即按其独立中央政策处理；同一依赖同时
命中两个专项时合并描述并列出两个标签，不重复扣分。改成其他拉取方式仍须通过本专项。

## 取证链路

1. 在固定 root base/head 上，从文件清单发现入口；检查 `.gitmodules` 与 mode 160000
   gitlink，实际语言生态的 manifest/lock，CMake/Make/Bazel，Shell/Python 构建脚本、
   CI 的 local/remote include。没有 diff 的入口仍可能消费外仓源码，不能据此排除。
2. 按候选追踪 **外仓身份 → 获取声明 → 本地路径 → 编译/生成/执行入口 → 消费目标**。
   记录平台、目标、默认值、条件与当前 head；固定 SHA 只证明版本，不能代替消费行为。
   `git submodule`/clone、FetchContent/ExternalProject、Git 包依赖、相邻目录/path/symlink、
   vendor/复制代码、HTTP/Nexus 源码包及测试直接编入外仓 `.c/.cpp` 等都需检查。
3. CI 中禁用自动 submodule 不证明没有依赖，后续脚本可能手动拉取；已有缓存也不证明
   没有源码消费。对 GTest 等 fallback 标出“系统包缺失时生效”的条件，只要该路径仍为
   支持的构建/测试配置就属于活跃依赖；固定事实证明已删除/不可达时才排除。
4. 同仓模块、文档 URL、注释/fixture 中的 clone 文本、运行时 API 调用、普通 CI 模板
   include 不自动构成源码依赖。普通包管理器的 URL 或锁文件仅是候选，不能单凭存在定罪。
5. 跨仓读取严格沿用 [固定依赖取证](dependency-integration-review.md) 与可信工具契约。
   本专项不启用新的源码读取能力、不扩大隐私/项目权限、不执行被审脚本或下载运行任意包。
   本地可用 `git ls-tree -r <head>`、`git show <head>:<path>` 等只读命令；CI 只使用已协商
   的 tree/search/file 工具。未展开的嵌套仓、动态 URL、包体、include 或被截断搜索保留 unknown。

这里要求的是依赖入口盘点与有界消费取证，不要求重新审查所有上游实现。
若 root 声明与调用链已证明源码消费，不需要为了认定违规再获得外仓源码读取权限。
反之只有包名/URL、无法证明包内实现进入构建时，不能声称 confirmed。

## 合规消费与迁移

- producer 仓完成 review、测试、编译后发布不可覆盖的版本制品；consumer 锁定版本、URL、
  SHA256、平台/架构、ABI、工具链与配置、公开接口和运行资源版本，保留源码 SHA/pipeline 溯源。
- C/C++ 使用预编译 `.a/.so` 和公有头、CMake IMPORTED target 或 Bazel `cc_import`；
  工具/固件/模型按发布包契约消费。host、SoC、MCU 各自匹配平台，不能仅凭链接成功认定兼容。
- Nexus 是存储入口，Bazel 是构建与依赖工具，二者不自动豁免。Nexus 源码 tarball 经
  `add_subdirectory` 编译、Bazel `http_archive` 后把实现放进 `cc_library.srcs` 仍是源码依赖。
- 公有头、IDL/schema、header-only 或语言生态的正式版本包按公开包契约判断。
  不因源码扩展名自动拒绝所有正式发行包，也不能把包含私有实现的任意源码压缩包伪装成接口包。
  需要证明包类型、发布边界与消费方式；无法区分时标 uncertain，不猜测豁免。
- 测试不是默认豁免。owner 内部实现单测留在 owner；consumer 使用已发布的库、公有
  接口/契约和必要测试数据包做集成测试，不能复制内部 `.cpp` 或私有头来绕过边界。
- owner 仓自身发布分支合并与 consumer 制品升级分开；制品化不自动消除 producer 的合并权限要求。

## 输出和确定性级别计算

每个 confirmed 项至少给出 root 项目/完整 head SHA、`CROSS-REPO-SOURCE`、外仓身份、
获取和消费两处固定 `path:line` 与观察、平台/配置条件、new/modified/existing、迁移方式。
写明可信审查时间、中央策略生效时刻、warning/block，以及已扫描入口和未覆盖范围。
uncertain/unknown 不进入 `red_lines`；扫描不完整不能报告“无跨仓依赖/完整通过”。
即使其他部分 incomplete，已确认且适用的红线仍须保留并拒绝通过。

Python 可用的本地/测试环境可运行随包的级别计算器：

```sh
python <installed-code-review>/scripts/cross_repository_source_gate.py --input <reviewer-evidence.json>
```

主 CI 禁止 Python 时，按上面的同一决策表直接审查，不临时安装依赖或编写 Python。
计算器不抓取源码、不发现依赖、不验证观察真实性，只将**可信 reviewer 已核验的事实**映射到
级别。不得将作者提供的 JSON、`confirmed` 或 `scan_complete` 当作审查回执；
`--review-at` 只供受信运行时与边界测试，不能从 MR 透传。
输入契约见 [计算器接口](cross-repository-source-gate-input.md)。没有通用自动扫描器或新工具协商。

exit 0 表示无已确认阻断（也可能仍有告警/unknown），1 表示确认阻断，2 表示输入/策略执行错误。
必须同时读取 JSON 的 `scan_complete`、`limitations`；不能把 exit 0 当完整合规。
主 review 按 [确定性结果规则](deterministic-review-verdict.md) 汇总；不增加新的结果顶层字段。
中央策略/计算器修改的回归由仓库现有 `code-review:policy-contract` job 执行。
其他执行器须采用更新后的 Skill revision 才能执行该政策；本仓 CI 测试通过不证明全公司已部署。

## 已核验回归案例

`SYS/launch_monitor@b27aa781c3858835b067c02cb6012b3f249b0df4` 的根仓静态证据：

| 消费 | 声明/获取 | 构建/消费 |
|---|---|---|
| `SYSS/internal/embed_core` | `.gitmodules:1` | `scripts/build/rk3576_rtk8711/a4x_sdk_build.sh:74`；`apps/soc/CMakeLists.txt:3075` |
| `ALGO/hcwm/devicealgokit` | `.gitmodules:4` | `scripts/build/rk3576_rtk8711/soc/build_algokit.sh:39`；`apps/soc/CMakeLists.txt:2832` |
| `EM/tools/bspbox` | `.gitmodules:8` | `scripts/build/rk3576_rtk8711/soc/build_bspbox.sh:92` |
| provisioning 源码包 | `third_party/provisioning/toolchain_tools.json:6` | `apps/soc/CMakeLists.txt:44` |
| GTest 条件源码回退 | `apps/mcu_daemon/CMakeLists.txt:46` | `apps/mcu_daemon/CMakeLists.txt:48` |

这些是发现能力的案例，不能作为唯一扫描项目/路径 allowlist；未扫描其所有 release 分支或外仓闭包。
