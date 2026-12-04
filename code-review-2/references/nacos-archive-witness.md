# 固定 Nacos runner 包来源证明

`nacos-archive-witness/v1` 是受信 Skills 自有的独立能力，typed tool 为
`verify_nacos_runner_archive`，没有参数。候选实现仍须完成独立源码审查、合并、实际分发及
正式调用验收；文件存在或单元测试通过不表示正式审查已经得到证明。

## 准入与使用

仅允许当前原生认证的 project1055 / MR424 / `fix/nacos-runner-fixed-context` → main /
HEAD `8536a38701471f7cce92ca941a85625c43503b95`，base固定为
`cf113ae7b00bc63319ec923d0e12681f31ebb106`。先按原有规则审完整清单，并使用既有受控
`materialize-review-diff.sh` 物化清单中 `tests/fixtures/nacos_runner_source/` 下的
`gitlab-runner-0.80.0.tgz.base64` 和 `archive-members/**/*.fixture` 共30份公开数据 diff，
再调用本工具。不得猜测或枚举路径，不得用任意 shell、网络、候选检查器代替。

工具没有向 `read_review_source` 加入新 source/operation，也不扩大1146!3024的14对象/
16成员 grant。本工具在自己的 Skills MR 或任何其他项目、MR、HEAD 中不可准入。
安装时的环境检查只是减少无关注册，真正授权在每次 handler 的 native API 校验中完成。
模型、MR、policy、报告、source-context 和环境变量都不能授予权限。

## 独立来源与数据对应

调用先认证 `/job`，再验证其真实 pipeline、MR 与固定 HEAD，核打开且指派277的
Root Issue1382/7完整 related-MR列表：当前1055!424存在、唯一419!3621已合并至master，
source/target419，merge `85beb2a4186b554af3ef9a12a59b74b57ac34b89`。
这些关系来自原生响应，不来自作者 prose。

随后仅 GET 固定419 commit及五个必要完整tree元数据，在内存重建Git对象并重哈希，
从根树 `f7f8ea673685f0d451b32129a257dc3fe7cd653b` 沿
`cicd/apps/gitlab-runner/charts/gitlab-runner-0.80.0.tgz` 连至100644包blob
`4270f6f4f8d2bd7ad1b9ebb4dc4cae7803239530`。不 GET 419 blob/raw/archive/member正文。
未经完整原生身份绑定前不得查询419元数据。

工具只读当前已物化清单中的30个明确diff，核完整原始diff摘要、单一新增文件的完整字节和
受信代码独立固定的Root blob OID。包必须为29621压缩字节，SHA256
`e7e92bec5f17a960da52a35b5868591fd987106bf4c8c2a0d7987c782e9426db`，解压136192字节。
校验单一gzip流、CRC/长度及所用USTAR字段（checksum、magic、名称、类型、权限、大小），
核29个唯一regular0644成员、路径/终止/填充，
全部成员与公开镜像逐字节相同才可返回成功。不提取、不执行或渲染成员。
固定压缩包SHA/GitOID先行约束全部字节；这不是逐一校验所有USTAR保留字段的通用TAR验证器。

## 交付与证据边界

每次任务先重新加载受保护Skills main。已经过runtime attestation的Skills入口以空环境和
最小非秘密CI字段安装独名typed tool，嵌入helper绝对路径/摘要、attested Node路径和实际
Skills SHA。注册依靠子shell的文件写入，不依赖export传回；后续中央候选setup不得覆盖它。
handler再次核helper摘要，使用最小环境启动，当前job/MR在返回前重新确认。
这条独立信任链需要实际安装/调用证据，不能由候选代码宣称已可信。

成功 `status=ok` 仅证明这一个固定包的Git来源、公开载体与29镜像的字节对应。
返回执行身份、producer版本、必要对象摘要、29成员摘要、预算和 `private_419_body_requests=0`。
不覆盖其他13份plain fixture，不证明上游发布者身份、Helm render、有效配置、部署、网络或
业务验收，也不自动生成评分、通过、approval或mergeable；审查者仍独立判断整体结论。
固定13项的私有源对应关系使用独立的[普通对象元数据证明](#固定13普通对象的独立元数据证明)，
不得把本归档结果扩成13项已核验；两个能力均不扩大普通reader或consumer授权。
旧 job2546194 / note946739 的 incomplete 历史保留。当前删除私有fixture不等于历史purge。

## 预算、失败与隐私

事前固定：最多16 GET，单响应（含header）256KiB，HTTP合计512KiB，全部处理输入2MiB，
解压每次256KiB，结果16KiB，总时限45秒，typed caller48秒硬超时。related-MR每页100项最多
2页，核分页header/唯一ID/终止；固定tree必须完整单页并重哈希。没有缓存或自动重试。
这些是独立证明处理上限，既有source reader的8MiB/16对象/32窗口等预算不变。

任何身份、原生API、分页、形状、完整性、diff、hash或预算失败返回 `status=unknown` 和
白名单原因及计量。缺材料保持 incomplete，不可用本地报告、作者说明或unit结果替代。
typed caller在handler启动前失败时记录零请求；handler被中断、无法回收计量时明确记录
usage为null/unknown，不把中断误报为零请求或完整观测。
不输出凭据、原始错误、419作者邮箱/message、兄弟路径或源码正文。只访问固定GitLab
HTTPS origin，TLS校验、无重定向/代理/curlrc；token只通过curl stdin配置传递。

unknown 的 `diagnostic` 仅包含固定阶段和异常类别/代码白名单，不含 message、stack 或路径。
typed caller 另以 `[nacos-witness]` 固定前缀向自身 stderr 单次写入最多1024字节的安全摘要：
白名单状态/原因/阶段/错误类别、有限数字或null计量、installer绑定的Skills及预期helper摘要。
摘要不写入正式结果、checkpoint或runtime账本，不赋予成功证明；日志写失败不改变证明。
caller启动前拒绝使用零请求，handler中断使用null/unknown，正常handler返回按其原始计量。
现有opencode日志合并stderr后经脱敏发布；大日志会选择性保留，不能保证该行被发布。
没有实际发布的安全摘要时，保留诊断缺口，不用工具标题Unknown推断JSON状态或请求数。
job2547547/note946852已报告incomplete；诊断增量不是对该次根因的已证实修复。

恢复需再次满足同一固定HEAD和当前native身份；新HEAD或新范围需要重新审查，不可复用旧证明。

## 固定13普通对象的独立元数据证明

`verify_nacos_runner_plain_source` 是无参数的受信 Skills 工具，能力标识为
`nacos-plain-source-witness/v1`。只服务原生 project1055 / MR424 /
HEAD `8536a38701471f7cce92ca941a85625c43503b95`、base cf113、pipeline340125的当前running job。
它不能为自己的 Skills MR、其他HEAD、pipeline或consumer授予权限。

### 使用与私有分类

先按当前Root的完整index，使用既有受控 `materialize-review-diff.sh` 物化固定13个
`tests/fixtures/nacos_runner_source/repository/` 下的新增文件diff，再调用本工具。
确切13表位于受信 `scripts/nacos_plain_source_witness.cjs` 的PLAIN_PINS，不由候选policy或
模型选择；不得猜路径、枚举或运行候选检查器。工具读取已有review-data，不读取候选checkout。

这13项的源是private419；当前internal1055 Root已有获准副本，不改变源分类、读者或再次
披露许可。不得将它们称为公开上游资料，不向共享plugin、测试fixture、报告或日志复制正文。
本工具不请求419 blob/raw/archive/member正文，不执行candidate，不扩大普通reader、
1146!3024 App87ef的14对象/16成员grant或其他owner任务权限。source-context仍可只有root；
本工具提供额外受信对应证明，不能伪造source manifest准入记录。

### 完整证明

每次调用核原生job→pipeline→MR、固定HEAD/base和非fork来源，验证opened/sole277的
Issue1382/7及完整related-MR关系，含419!3621已合并85beb。
随后重算固定commit `85beb2a4186b554af3ef9a12a59b74b57ac34b89`，连接根树
`f7f8ea673685f0d451b32129a257dc3fe7cd653b` 和七棵固定完整tree。

从Root完整diff重建13个100644/blob，核固定路径、Root GitOID、24551B总量与逐项size/SHA256；
用受信19条scope元数据重建chart6188、leafd28a，并经override父树绑定95109。
其余六条只作Merkle元数据，不读取或证明其正文。所有页、两处分叉、13项和结束前job/MR
复核均满足后才返回 `status=ok`、完整13项metadata/hash、scope摘要、producer与实际计量。
不能用作者报告、本地Git自洽或单一摘要替代该完整路径。

原[归档工具](nacos-archive-witness.md)独立证明包及29个公开成员，仍明确不覆盖这13项；
这13项成功也不覆盖archive、上游发布者、整体review、评分、render、部署或业务验收。
两项所需证明均成功后仍须完成正常完整审查，不能自动改写failed/incomplete或给出approval。

### 安装、预算与失败

固定受信安装器在加载任何helper之前核旧模块ceb摘要，再单独生成两个caller。
本caller钉住新helper、Node和Skills版本；新helper再次核自身和旧依赖摘要。
不同进程/独立预算，不借用旧工具额度。原archive helper及模板字节保持。

新scope最多16 GET，单响应含header256KiB，HTTP总512KiB，input2MiB，result16KiB，
helper45秒/caller48秒。七棵tree须完整单页，related-MR最多两页；15至16是设计计数推导，
不是当前运行实测。共享Budget中的tar_bytes字段未使用，不授予archive解压或读取能力。

身份/权限/分页/形状/字节/范围/预算/依赖异常均安全unknown并保持HOLD。Token只通过curl
stdin，固定HTTPS/TLS/CA，无redirect/proxy/curlrc/任意loader或URL。不能自动重试。

caller仅向自身stderr写一行最多1024B的 `[nacos-plain-source]` 白名单状态/阶段/原因、
有限计量或null、Skills和预期helper摘要；异常属性只读取一次再投影，不记录message/stack/
任意错误或正文。handler中断时计量unknown，不冒零请求。日志可能被截取；缺实际发布证据
须报告缺口，不由工具标题或作者自述推断成功。它不写正式结果、checkpoint或runtime账本。

受信main合并/托管分发、实际当前helper调用、正式complete字面通过≥8/零红线及原strict
原生发布链必须分别验收；旧2548349/947004失败保留。新HEAD或范围须重新审查。
