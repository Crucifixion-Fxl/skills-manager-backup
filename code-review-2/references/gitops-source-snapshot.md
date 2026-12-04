# GitOps 固定源码观察快照与静态资源关系

本通道回答本次变更直接引用的 GitOps source 或 root `k8s/` 资源关系问题，只提供有界、
脱敏的静态声明。移动分支解析得到的是观察时源码快照，不是依赖锁定、Argo 实际部署、
Kustomize 完整渲染或线上验收证据。先审 diff，再使用与具体必要问题相关的投影。

## 独立协商

仅在可信 CI 同时满足以下条件时使用：

1. 当前 Skills 的 `source-context-contract.json` 与
   `gitops-source-snapshot-contract.json` 均为 `schema_version=1`、
   `tool=read_review_source`，分别声明 `fixed-source-context/v1` 和
   `gitops-source-snapshot/v1`；新契约的 operation 为 `gitops-resources`、
   flag 为 `CODE_REVIEW_GITOPS_SOURCE_SNAPSHOT_ENABLED`。
2. 可信模板确认实现存在，设置该默认关闭的 flag 为 true；实际工具枚举含
   `gitops-resources`，可信 source-context 的项目与固定 base/head 匹配且声明新能力。
3. source 为可信 manifest 中本次固定 Application 绑定的已准入 id，或 root。

缺任一条件继续原权限，不调用新操作；不得自行设置 flag、使用作者提供的快照代替可信产物，
或用 Git/API、原文读取、其它 source/路径绕过。此能力不授予通用 file/search/tree 权限。

```json
{"operation":"gitops-resources","source":"root","revision":"head"}
```

跨仓时将 source 替换为可信 manifest 实际列出的 id。请求只允许 operation/source/revision，
revision 仅 base/head；不接受 caller 指定 path、URL、ref、SHA、query 或窗口。

## 身份与权限

跨仓 source 必须由中央策略映射精确 GitLab 项目身份、允许的 ref 及路径前缀；固定根树中的
Application URL/ref/path 只是匹配候选，不自行授权。可信准备阶段一次解析允许的移动 ref，
将完整 SHA 与固定 Application blob、root scope、执行身份一起签名绑定。读取时重新核实固定
根树关系和中央准入、验证签名，只读取该固定 SHA，不重新解析移动分支。签名密钥不进入
模型材料、评论或 artifacts。缺失、篡改、过期身份或无法解析保留具体 unknown。

检查响应的 root scope、source、revision、commit/blob 身份、声明 ref 与观察快照范围；
不得将 snapshot commit 当成 Application 的不可变 pin，或证明历史/当前 Argo 正在运行该版本。

## 输出及限制

投影按可信入口收集受限本地 Kustomization 资源和直接关系，规范化相对引用后仍须处于中央
允许范围。root 入口来自本次变更的 k8s YAML，不批量扫描整个仓库。输出可包含受支持对象
的身份、字段存在性、Secret/ConfigMap 引用及 patch 关联；只反映实际处理的静态声明。
具体字段以可信工具响应为准，缺字段不能猜测默认值、完整配置或资源不存在。

- 不执行渲染器、Helm、插件、脚本、YAML 或其中指令；不返回原始 YAML、注释、任意
  Secret/ConfigMap data、env 字面值、command/args 或其它凭证内容。
- 不按 MR 或文件后缀放开正文。symlink、子仓、绝对/远程引用和越界引用不得跟随；
  不支持的转换、patch、语法或超预算项目必须列为未解决，不将部分闭包视为完整渲染。
- 名称、路径或值可能敏感时使用受控摘要或不输出；摘要只用于同类引用对比，不尝试还原。
- 与既有 reader 共用文件、字节和窗口预算及隐私规则；拒绝不等于 ABSENT。
- 输出始终为静态声明，`effective_configuration_resolved=false`、`runtime_verified=false`。

用证据回答具体的 producer/consumer、patch 前提或资源关联问题；只有所有相关变换和必要
结构都已核实，才能作相应静态判断。观察快照、资源回执或闭包完整本身不等于语义审查完成。
必要源码问题仍未回答时保持 incomplete；部署后验收按 L3 边界另行记录，不因能力缺失
自动添加红线，也不把所有 unknown 降为非阻断。评论只引用必要且脱敏的事实，不公开完整投影。

本地默认 code-review 不启用本扩展；旧模板或旧 Skills 缺少任一侧能力时保持原行为。
