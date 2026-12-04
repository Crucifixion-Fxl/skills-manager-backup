# 显式字面量脱敏源码投影

本文件只定义 code-review 对脱敏源码投影的消费边界。它不表示运行时已具备该能力，也不授予新的项目、路径、身份、网络或源码访问权限。

可信 `ci-templates` setup 必须为当前 Skills revision 独立核对本文件旁的
[`source-literal-projection-contract.json`](source-literal-projection-contract.json)、
`CODE_REVIEW_SOURCE_LITERAL_PROJECTION_ENABLED=true`、`gitlab-fixed-source/v1` 固定 GitLab 能力，以及
`read_review_source` 分发模块明确广告/证明的 projection 支持。四项都匹配后才能启用；固定 GitLab 能力
本身不隐含启用投影，模型也不能自行判断授权。条件不全时沿用既有行为，不调用投影。

## 请求与适用范围

不带 `projection` 的 `gitlab-file` / `gitlab-search` 请求保持既有原文读取行为。只有这类原文请求因
keyword/UI 文本歧义被判为 `SENSITIVE_CONTENT` 而拒绝时，且本问题确需查看非秘密语法结构，才可显式请求
`literal-redacted-source/v1`。投影只适用于这两个操作；不得用它重试 `gitlab-tree`、其他工具或不同身份、路径、revision。

```json
{"operation":"gitlab-file","project":"group/library","commit":"0123456789abcdef0123456789abcdef01234567","path":"src/client.js","projection":"literal-redacted-source/v1"}
```

```json
{"operation":"gitlab-search","project":"group/library","commit":"0123456789abcdef0123456789abcdef01234567","query":"parseConfig","path":"src","projection":"literal-redacted-source/v1"}
```

投影不是已知真秘密的绕过路径。对完整固定 blob 的已知 Token、JWT、private key 或 userinfo 命中，Project 833
保护、敏感路径、授权或固定身份校验失败，以及共享预算拒绝，仍必须硬拒绝；不得改用投影取得内容。

## 静态投影与响应

Acorn 和 parse5 只用于静态语法解析，绝不解释或执行源码。JavaScript 投影隐藏全部 literal（含字符串、数字、模板、
正则、布尔值、null、BigInt）与 comment，保留 identifier 和控制流；被隐藏的常量使其值及依赖该值的判断无法验证。
HTML 投影隐藏文本、属性和值以及标签名和属性名。所有投影都保留原始换行数和行号映射，不得因替换隐藏内容而删除换行。
未知 MIME 的 payload 全部隐藏。Parser 不支持、语法错误、资源限制或其他投影失败均 fail closed：返回明确失败/unknown，
绝不回退输出原文。

成功响应必须明确 `content_kind="literal-redacted-source/v1"`，不得标成 raw；`blob_sha` 是原始 Git object ID，
`projection_sha256` 是完整投影 UTF-8 字节的 SHA-256，`window_sha256` 是实际返回窗口 payload 的 SHA-256。
行范围和 line number 仍绑定原始 blob。脱敏统计只可给出不含秘密的计数/类别，不记录被隐藏值。
占位 ID（如 `__S000001__`）仅在本 blob 内稳定；相同解码字符串可共享同一 ID，因此会公开相等关系和出现位置；ID 不是原值 hash，且不输出原值映射。

`gitlab-search` 只在投影文本上匹配。匹配结果仅证明可见投影中存在该文本，不能据此声称被隐藏区域没有实现或没有
其他匹配。identifier 和保留的控制流也可能携带敏感信息，因此投影不保证完整源码不存在秘密。

## 结论边界

隐藏常量导致必要行为或值不能判断时，应披露具体缺口并保留条件结论，不得声称完成完整源码审查。只有该缺口直接关联本 MR
必答问题，且适用 [`deterministic-review-verdict.md`](deterministic-review-verdict.md) 的确定性阻断契约时才阻断；其余情况
按有条件通过披露限制。投影成功、脱敏计数或未命中都不改变该门槛。

关联 Issue：https://gitlab.addx.ai/engineering/ci-templates/-/issues/211
