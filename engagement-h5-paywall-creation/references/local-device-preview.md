# 可选：真机本地 H5 预览

用于浏览器专项验收后的 App 内体验，可在 **H5 合入 staging 之前**完成。目标是页面还原、交互与商品配置；不需要产品先配置触点或 GrowthBook 实验。未选择该项时继续原有交付流程。

## 链路与适用范围

```text
Agent 构建 H5 候选
  → 将构建文件复制到目标 App 的私有目录
  → 打开已有 Debug/Inspector → H5 Paywall Preview
  → 输入候选 paywallId → Open local H5
  → App 临时启动手机内的 HTTP 服务
  → 原有 H5 容器加载 http://127.0.0.1:<动态端口>/
  → 沿当前账号和环境取得 runtime、商品与 Native 报价
  → 关闭预览，释放本次服务
```

这里的 localhost 在**手机内**。电脑不需持续运行 Vite/HTTP 服务，不用 `adb reverse`、局域网地址或服务器预览域名；H5 也不嵌进安装包。两端原理相同，仅文件传输工具和目录不同。商品/报价仍需联网，本地文件不等于离线业务。

| App | Android 入口与目录 | iOS 入口与目录 |
|---|---|---|
| VicoNature（VN） | 现有 Debug 菜单（D）→ H5 Paywall Preview；`files/PaywallPreview` | 现有 Inspector（蜘蛛图标）的调试工具或 Debug 页 → H5 Paywall Preview；`Documents/PaywallPreview` |
| KiwiBit（KB） | 同上，使用 KB 的安装包及私有目录 | 同上，使用 KB 的安装包及私有目录 |
| VicoHome（VH） | 同上；不假定具备与 iOS 相同的 Inspector 界面 | 同上，使用 VH 的安装包及私有目录 |

目录均相对于对应 App 数据容器。不混用三个 App 的 package name、Bundle ID、tenant 或候选。根据本次目标选择 App；单个 App 的页面通常验证该 App 双端，不要求每次跑满六组。

## 1. 确认宿主和候选

- **测试包先具备能力。** 记录 App、平台、版本/构建号、源码或打包来源、当前后端环境；核对安装包包含下方原生改动。源码已合入不代表手机已有新包。复用已安装可用包；只有宿主能力缺失时才准备相应测试包，不随每次 H5 变化重打包。
- **复用内部调试资格。** 支持 Staging 或 Prod 的内部调试包，普通非调试包无预览入口且实际预览路由拒绝调用。不要为显示入口修改全局环境、PE/testMode 网络规则或正式包限制。
- **设备可控制、容器可写。** Android 确认目标设备、ADB 授权及 `run-as` 可用；iOS 确认 Mac/Xcode 工具链、设备信任/开发条件，以及目标 App 数据容器可复制。iOS 的开发签名/描述文件用于安装、调试宿主或控机工具，不是每份 H5 重新打包的要求。失败先定位包资格、设备连接或传输权限，不临时改宿主实现。
- **账号与商品匹配当前环境。** 复用当前 App 登录，不因页面预览额外准备沙盒或支付账号。只有已授权任务的选品确实依赖设备/权益事实时，才按 [qatools](../../../quality/qatools/SKILL.md) 准备对应状态，不默认造设备或订阅。Prod 调试包仍请求真实 Prod 数据；本预览不执行真实付款。
- **构建真实实例。** 使用本次 Page/config/Controller 与已核对商品，不用静态演示页或 Mock Bridge 冒充。按目标 checkout 的现有命令构建；确认输出目录含根级 `index.html`、JS/CSS/素材与生成的 `instance-catalog.json`，目录包含目标 ID/tenant。记录源 SHA、未提交差异（如有）、文件清单和 SHA-256；同一页面双端使用同一候选。

## 2. 复制到手机

由 Agent 识别目标设备与实际 package/Bundle ID，填入下列变量；不要求产品手抄命令。先退出旧预览，再导入完整构建，避免读取复制中的文件。只操作预览专用目录，保留登录和其他 App 数据。

Android 使用 ADB 将构建内容送入目标 App 的 `files/PaywallPreview`。例如先打包输出目录内容，再在 App 身份下解包（变量必须来自已核实目标，`PREVIEW_ARCHIVE` 放在构建目录之外）：

```bash
COPYFILE_DISABLE=1 tar -C "$H5_DIST" -cf "$PREVIEW_ARCHIVE" .
adb -s "$ANDROID_SERIAL" shell run-as "$ANDROID_PACKAGE" mkdir -p files/PaywallPreview
adb -s "$ANDROID_SERIAL" exec-in run-as "$ANDROID_PACKAGE" tar -xf - -C files/PaywallPreview < "$PREVIEW_ARCHIVE"
```

iOS 用 Xcode `devicectl` 的 App 容器复制能力，将构建目录内容复制到 `Documents/PaywallPreview`；按本机 `--help` 核对参数：

```bash
xcrun devicectl device copy to \
  --device "$IOS_DEVICE" \
  --domain-type appDataContainer --domain-identifier "$IOS_BUNDLE_ID" \
  --source "$H5_DIST" --destination Documents/PaywallPreview
```

两端都回读目录并核对文件/hash：`index.html` 应直接位于 `PaywallPreview/`，不能多嵌一层 `dist/`；核对候选目录和所引用资源均已完整导入。如需要清理旧构建，只替换确认过的预览专用目录，不清 App 数据、不卸载账号。复制失败或校验不一致时先修复传输，不继续验收旧页面。

分别记录 Android/iOS **传输开始到复制/解包结束的耗时**、总字节数和文件数；构建、安装、校验、页面加载与报价耗时单独记录，不承诺固定秒数。改 H5 后重建、关闭旧预览、重新复制并再打开即可。

## 3. 从 Debug/Inspector 打开

1. 登录目标环境的测试账号，进入表中已有菜单，选择 **H5 Paywall Preview**。
2. 输入这份构建实际包含的 `paywallId`，点击 **Open local H5**。不填电脑 IP、端口或预览 URL；App 自行创建本次手机内服务。
3. 优先按可读控件名/稳定标识操作，切页后等待并重读控件树；工具不能读取时可用截图定位兜底。不要把每次工具异常扩成新的控机框架任务。
4. 确认实际打开的是目标 App 的本地候选：结合导入 hash、ID、页面内容，以及可获取的容器/日志证据核对。仅看到相似页面或按钮点击成功不算完成。需要诊断时读本次服务和路由结果，不导出账号、会话凭据或完整敏感 URL。

| 控件 | Android resource-id 后缀 | iOS accessibilityIdentifier |
|---|---|---|
| Paywall ID | `pay_preview_id_input` | `H5Preview_paywallID` |
| Open local H5 | `pay_preview_open_btn` | `H5Preview_openLocal` |
| Open deployed H5 | `pay_preview_deployed_btn` | `H5Preview_openDeployed` |
| 结果提示 | `pay_preview_status_text` | `H5Preview_status` |

**Open deployed H5** 是另一条验证路径，使用当前环境正常配置的 H5 地址。新 ID 尚未部署时不能用它验证本地候选；需要部署后复查时再按授权选择它，不将此步骤反过来作为本地预览的前置条件。

## 4. 只验本次页面，按需留证

- **还原与交互：** 对照已确认 Figma，体验头图清晰度/白边/裁切、字体、安全区、滚动与 CTA；验证本次设计的选品、All Plans/挽留及关闭等交互。浏览器多屏和 Figma 差异证据继续保留，真机一次预览不替代完整视觉验收。
- **商品展示：** 查看当前 App 自然显示的 ID/tenant、商品组、默认项、Product/Offer、周期、币种和试用/优惠，与本次配置一致。缺账号或商品条件时记录本次可选预览的缺口，不用 Mock 冒充真实展示；不因此阻断已满足模拟合入条件的页面。
- **支付边界：** 本步骤不点击购买去调起 provider、不输入支付凭据、不确认购买。任务已明确要求渠道调起或实际支付时，使用 [独立 E2E 流程](../../../quality/engagement-touchpoint-paywall-e2e/SKILL.md)，另行记录其范围和结果。
- **退出：** 关闭后能返回原 App 正常使用；预览 URL 只对本次打开生效。关闭/打开失败释放服务，进程结束使旧预览会话作废，之后使用需重新打开。基础能力已有测试证据可复用；只有改动宿主或发现异常时，才补失败恢复、重启、旧端口等专项回归，不要求每个页面重复跑。

需要录屏时，**先准备本地文件，从进入 Debug/Inspector 开始录手机屏幕**，包含输入 ID、打开本地页面、主要交互及关闭返回；不把渠道支付页纳入页面预览录屏要求。Android/iOS 分别提供视频；不录 Mac 桌面代替手机画面。

交付记录：App/平台/环境/构建、候选 SHA/hash、paywallId、复制耗时、页面/交互/商品展示结论、截图/视频及本次预览未验证项。未选或未执行预览用 `NOT_RUN`；已尝试且失败记录失败与原因。此路径绕过触点 evaluate，只证明候选在 App 内的表现，不证明触点命中、部署、实验生效、支付成功或数仓入库。

## 实现依据

以下 MR 已于 2026-11-11 合入，供核对宿主版本及源码；以实际安装包能力为准：

- VN/KB：Android [!1841](https://gitlab.addx.ai/SWCLIEN/g0-android/-/merge_requests/1841)、iOS [!1403](https://gitlab.addx.ai/SWCLIEN/g0-ios/-/merge_requests/1403)，目标 `release/nature_2026_10_15`。
- VH：Android [!1842](https://gitlab.addx.ai/SWCLIEN/g0-android/-/merge_requests/1842)、iOS [!1404](https://gitlab.addx.ai/SWCLIEN/g0-ios/-/merge_requests/1404)，目标 `release/VH_4.8.0`。
- Android 的 `H5PaywallPreviewActivity` / `H5PaywallLocalServer` 与 iOS 的 `H5PaywallPreviewViewController` / `H5PaywallLocalServer` 是路径和生命周期依据；[原生交付 Issue #203](https://gitlab.addx.ai/SWCLIEN/g0-android/-/issues/203)记录实现及验证证据。旧录屏只证明其记录版本，不冒充每个新安装包的验收结果。
