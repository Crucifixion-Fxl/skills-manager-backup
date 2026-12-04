# ReportPortal 使用流程

## 开发证据与重复测试

- 开发期间需要临时保留的 ZIP 放到对应 GitLab Issue 附件，并在 Issue 中保留文件说明。ZIP 是临时证据，不等同于 ReportPortal 测试报告。
- 重复执行的测试通过兼容的测试框架/agent 上报到 ReportPortal，以 launch、test item、log 保存每次执行及其上下文。仅把必要诊断文件作为相关 log/item 的附件。
- Issue 中记录实际 ReportPortal launch 链接；在 launch description 或现有 runner 支持的 metadata 中记录 Issue ID/URL。获准写入后读回两侧链接；无法回读或结果未知时先对账，不盲目重放或新建重复 launch。
- ReportPortal 用于有测试执行上下文的结果、日志和附件，不是通用日志搜索服务。附件保存在对应 log/item 下供诊断或预览；附件二进制内容不会因此变成可搜索日志。

## 导入边界与保留

- 不把任意开发 ZIP 当作报告导入。官方 UI 导入的 ZIP 只是容器：必须包含与所选 JUnit 或 RobotFramework 插件匹配的结构化 XML；其他文件会跳过，格式不匹配的 XML 会被拒绝。先核对部署版本和项目已启用的插件。
- 写入生产 launch、导入或修改结果必须有本次明确授权，并按当前版本能力完成目标核验与写后回读；验证性写入只使用已授权的沙箱或 staging project。
- 承诺长期保留前，分别核验当前 GitLab Issue 附件策略和 ReportPortal 实例/项目对 launch、log、attachment 的有效保留设置。官方[Project Settings](https://reportportal.io/docs/configuration/ProjectSettings/)说明了分项保留设置，但页面可能新于 AddX 部署版本，不能替代运行时核验。

官方导入说明：[Import data to ReportPortal](https://reportportal.io/docs/log-data-in-reportportal/ImportDataToReportPortal/)、[Attachments Guide](https://reportportal.io/docs/developers-guides/AttachmentsGuide/)。
