# 权限与隐私文案审查（条件专项）

> 由 `SKILL.md` Step 0 文件分类命中「权限与隐私」行时读取。只审查本次 diff 新增或修改的声明、申请、
> 文案、默认值和数据流；未改动的历史问题记 🟣 既有债，不计分。并入 Step 2 安全审查员，finding 进入
> 现有 Step 4 复现验证与 Step 5 结论，不另设门禁。

## 1. 触发范围

diff 新增/修改行命中下列任一项即触发（命中文案资源时，只看权限、同意、隐私、数据使用相关 key）：

| 类别 | 典型路径 / 关键字 |
|:-----|:-----------------|
| 平台权限声明 | `**/AndroidManifest.xml` 的 `<uses-permission*>`、`tools:node="remove"`、`maxSdkVersion`、`usesPermissionFlags`；`Info.plist` 的 `NS*UsageDescription`、`UIBackgroundModes`；`*.entitlements`；`PrivacyInfo.xcprivacy`；Web `Permissions-Policy` |
| 运行时申请 | `requestPermissions`、`ActivityResultContracts.RequestPermission`、`ContextCompat.checkSelfPermission`、`requestWhenInUseAuthorization` / `requestAlwaysAuthorization`、`requestAuthorization`、`AVCaptureDevice.requestAccess`、`PHPhotoLibrary.requestAuthorization`、`ATTrackingManager`、Flutter `permission_handler` / `photo_manager` / `image_picker` / `record`、WebView `onPermissionRequest` / `grant` |
| 权限与隐私文案 | `InfoPlist.strings`、`Localizable.strings`、`strings.xml`、`*.arb` 中与权限说明、拒绝引导、同意、公开/分享、数据使用相关的 key；隐私政策、同意弹窗、前置说明页 |
| 同意与默认值 | 授权/同意/公开/分享/记住/上传类 checkbox、switch、toggle 的初始值与提交字段（如 `consent`、`allowCommunity`、`isChecked = true`） |
| 数据采集与上传 | 新增读取或上传位置、音频、图片/视频、通讯录、设备标识（IMSI、IDFA、MAC）、SSID/BSSID、剪贴板；埋点新增上述字段 |
| 日志与存储 | 日志、埋点、本地存储写入精确位置、地址、PII、凭证、Wi-Fi 密码 |

不触发：纯 UI 文案与权限/隐私无关；测试 fixture；已被 `tools:node="remove"` 移除且本次未改的声明。

## 2. 审查维度

逐项核对；每条 finding 必须给出 `file:line`、对应的实际调用点或数据流证据，并按 §3 定级。

### P-A 必要性与最小化

- 每个新增/保留的权限声明必须能在固定 HEAD 找到实际申请或使用方；无调用方的声明是死声明（如声明
  `NSLocationAlwaysAndWhenInUseUsageDescription` 却从不调用 `requestAlwaysAuthorization`；
  Android `READ_PHONE_STATE`、`SYSTEM_ALERT_WINDOW`、无用 entitlement）。
- 选最小范围：粗略优先于精确定位；只需保存图片时用 add-only 而非完整相册读写；
  `BLUETOOTH_SCAN` 不用于定位时加 `neverForLocation`，且各模块声明一致；旧存储权限设 `maxSdkVersion`。
- 即时申请：在用户触发对应功能时申请，并先有前置说明；App 启动即申请（如 `didFinishLaunching`
  直接 `requestAuthorization`）或进入页面即自动开始录音/采集，均需说明理由。
- 申请与声明一致：代码申请的权限不能已被 manifest 移除；WebView 授权必须校验 origin 和资源类型，
  不能整体 `grant(request.resources)`。

### P-B 文案准确性

- 每条权限说明（`NS*UsageDescription`、Android 前置/拒绝说明）必须写出**所有**使用该权限的功能的真实用途。
  新功能复用已有权限时，必须同步更新说明（例：相机文案只写"扫码"，但新增 Photo ID 拍照；
  麦克风文案只写"语音通话"，但新增 Sound ID 录音）。
- 说明与实际用途不能错配（例：GPS + 地址反查功能复用"获取附近 Wi-Fi 列表"的定位说明）。
- 所有已上线语种同步更新；新增或修改英文源文案而其他语种仍是旧意思或未翻译，按 P-B 处理
  （占位符等资源结构问题仍由 `i18n-quality-review.md` 负责）。
- `PrivacyInfo.xcprivacy`、商店数据安全申报与新增的数据类型一致。

### P-C 歧义与默认值

- 涉及数据共享、公开、上传或二次使用的同意项必须**默认不勾选**，并由用户主动选择
  （例：Edit Species `_consented = true`、PostCard「公开到社区」默认勾选、配网「记住 Wi-Fi」默认勾选）。
- 文案不能暗示与实际行为不同的同意范围：例如「仅用于识别」但数据会留存或训练；「停止后上传」但实际边录边传；
  拒绝同意却仍提交或上传。
- 不使用暗黑模式：隐藏或弱化拒绝选项、把同意与主操作强绑定、反复弹窗诱导授权、
  把必要功能同意与可选用途同意合并为一项。
- 前置说明、系统弹窗、拒绝后引导三处的用途描述一致。

### P-D 与隐私政策和仓库规则一致

- 读取目标仓 `AGENTS.md` / `CLAUDE.md` 和现有隐私约束（例：naturehood「禁止申请地理位置权限」），
  新增行为不得违反；规则适用范围不明时记 `uncertain` 并写明需合规方确认。
- 位置与网络标识按 `security-compliance-review` 的 R15 判定（配网读取 SSID 属合理场景，
  经纬度、持续定位和地址反查需要独立需求与数据处理说明）。
- 新增采集类型或第三方共享必须已在隐私政策、同意文案或商店申报中披露；无法取得政策原文时记 pending，
  不推测为违规。

### P-E 日志与存储

- 日志、埋点、崩溃上报不得写入精确经纬度、完整地址、IMSI、手机号、邮箱、SSID + 密码、token；
  只记 ID、计数或脱敏值。持久文件日志和会随反馈上传的日志按同等标准审查。
- Wi-Fi 密码、凭证等敏感值不得明文写入 SharedPreferences / UserDefaults，应使用 Keystore / Keychain。

## 3. 定级

| 级别 | 适用情形 |
|:-----|:---------|
| 🔴 红线（Step 4 `confirmed` 后） | 未披露的数据使用：新增采集、上传、留存或第三方共享，在权限说明、同意文案和隐私政策中均未说明；用于数据共享、公开或二次使用的同意项默认勾选；拒绝同意后仍上传或使用；精确位置或 PII 写入持久日志 |
| P1 | 用途错配：权限说明未覆盖新用途或与实际用途不符；多语种未同步；启动即申请或进入页面即采集且无前置说明；申请范围大于需要（完整相册、精确定位、Always）；WebView 不加限制授权 |
| P2 | 死声明（无调用方的权限、usage description、entitlement）；声明属性不一致（`neverForLocation`、`maxSdkVersion`）；占位或无调用方的权限文案；拼写错误导致的无效权限名 |

- 红线遵循[阻断适用性与确定性结果契约](deterministic-review-verdict.md)：`uncertain` 不进红线。
- 文案是否构成"未披露"需要对照隐私政策或同意文案原文；无法取得时记 pending，并列出需核对的文本。
- 本专项不替代 `security-compliance-review`；命中 R15、导出、第三方等高敏线索时按安全审查员规则标注 R# 并升级。

## 4. 输出

在第 3 段「内容质量」输出一张子表；无命中时只写一行
「N 个权限/隐私相关文件，权限与隐私文案无问题 ✅」。

| # | 维度 | 级别 | 位置 | 问题 | 依据（调用点/数据流/文案原文） | 建议 |
|:--|:-----|:-----|:-----|:-----|:------------------------------|:-----|
| 1 | P-B | P1 | `ios/en.lproj/InfoPlist.strings:10` | 相机说明只写扫码，新增 Photo ID 拍照未覆盖 | `photo_id_upload_page.dart:185` 调用相机 | 说明补充"拍摄鸟类照片用于识别"，同步全部语种 |
| 2 | P-C | 🔴 | `edit_species_page.dart:47` | 视频使用授权默认勾选 | `_consented = true` 随提交上报 `consent` | 改为默认不勾选，未勾选不使用视频 |
</content>
</invoke>
