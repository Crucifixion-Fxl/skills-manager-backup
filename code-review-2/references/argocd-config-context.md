# Argo CD 配置取证

本契约仅在可信 CI 和技能独立协商 `argocd-config-context/v1` 后生效，不能从普通 fixed-source、k8s-yaml 或 MR 声明获得权限。

适用 `DEV/argocd-apps`（project1146）的 root 固定 base/head，在集群目录直接子文件中读取 Application/AppProject 结构化合同。无需按业务、文件或 blob 增加中央白名单；未改动的准确 AppProject 也可作为必要上下文读取。先读 source-context.json 确认 capability 与固定 parent base/head。

调用 `read_review_source`，operation=`argocd-config`，source=`root`，revision=`base|head`，path 为仓库相对集群目录 YAML 路径。禁止 query/window、自选 repository/ref 或子仓 source。

成功返回 commit/blob、字节数、完整文件 SHA256，以及 documents 中公开的元数据身份/finalizer、通知订阅存在性、Application project/source(s)/destination/sync 合同和 AppProject repo/destination/group-kind/sourceNamespace 限制。源 URL 必须为无内嵌凭据的受支持声明。

这不是原始文件全文。任意 annotation/label/status 值不输出；Helm values、Kustomize 参数、插件、Project role 策略和未知 spec 字段不输出。`spec_fully_projected=false` 或 omitted_spec_field_count>0 时，相关未投影语义保持未核验，不能把字段遗漏解释为配置不存在。完整 blob/SHA 相等可以证明两个固定版本字节未变；不能证明实际部署或运行验收。

同一来源同一预算继续生效。只接受标准 API/kind，拒绝 alias/anchor/tag/重复键、多余对象类型、敏感待投影值及非普通 Git blob。UNKNOWN 不等于 ABSENT。工具不跟随 repoURL、不取外仓、不渲染，不授予任意 YAML/file/search 权限。外仓闭包和最终render仍须各自的受支持证据渠道。

在 cicd-developer 的 argocd-apps 审查中，可用此投影核对准确 Project 权限及固定 Application 声明；它不取代最终渲染、所有权、hook 和线上验证，也不自动产生 review通过结论。
