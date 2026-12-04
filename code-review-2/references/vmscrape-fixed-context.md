# revenue-sharing 固定 VMScrape 声明（planned / consumer-only）

本文仅定义待 provider 和 consumer 分别交付、安装并协商后的目标契约，不声明 provider 已发布、可用或已验收。provider 与实际权限/运行验收独立跟踪于 [ci-templates #172](https://gitlab.addx.ai/engineering/ci-templates/-/issues/172)。

该能力只回答 CLOUD/revenue-sharing project 664 的 MR !1351 是否使用了与一个固定 k8s 源码版本一致的 `up.instance` 映射。它不是通用跨仓准入。只有可信中央安装器、`fixed-source-context/v1` 与 `vmscrape-fixed-context/v1` 的 descriptor、实际工具 operation 和 `source-context.json` 均匹配时才可调用；否则保持 UNKNOWN。不要自行开启标志或相信 MR 作者、source-context 可写副本、测试摘要或人工贴出的任意 SHA。

真实 GitLab API 核验的 MR project/IID、目标 staging、base/head、diff 中 VMRule 路径须与中央 provider 的静态许可一致。manifest 必须有 source `revenue-sharing-scrape`，目标 project 419，binding `vmscrape-fixed-context/v1`，且 base 和 head 都绑定 `1207aa7c78bee4a5601ab67bd7022e7b3258859e`。调用只允许以下请求；不接收 `query`、窗口、其他路径或版本：

```json
{"operation":"vmscrape","source":"revenue-sharing-scrape","revision":"head","path":"clusters/tencent-100014919455-cn-main/victoria-metrics-config/application.yaml"}
```

核验响应 `status=ok`、`operation=vmscrape`、`project_id=419`、父项目的 base/head、source、revision、commit、path、blob `d0cb70e6372643ec2f28348df893b7e83d506195`、`schema_version=1`、`coverage=declarations_only`、`effective_configuration_resolved=false`、`runtime_verified=false`，以及 `omitted_fields=["other_documents","metadata_annotations","scrape_timing","metrics_path","severity"]`。source 对象必须为 `VMScrapeConfig/revenue-sharing-prod-cn-f64048f7`、namespace `victoria-metrics`；只核验返回的 pod discovery、按顺序的过滤及 job/instance relabel。不得将任意其他字段推为已审。

固定声明仅说明该历史版本的配置意图；它不能证明当前运行配置、源是否仍适用、最终标签、指标、Alertmanager 路由或通知送达。静态规则中的 instance 约束与投影对照后，仍须分别记录集群实时证据和测试边界。非目标文档及 annotations 不输出、不执行，本能力也不是整文件 secret 扫描。

能力缺失、身份/对象不符、拒绝、预算耗尽、权限/对象不可用、未知字段或返回缺项均为 UNKNOWN，不是 ABSENT；该必要证据未知时保持 incomplete。该 source 不继承通用读取权限；除上述唯一操作外，不对该 source 使用 file/tree/search 或替代读取；不得使用 shell、Git、API、未经认证的 CI artifact、路径变体或其他 helper 重试被拒正文。
