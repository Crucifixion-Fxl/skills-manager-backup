# CS Workspace 邮件交办

用个人 CS Workspace 账号调用网页使用的 API。发件能力取决于该账号关联的发件邮箱。SMTP 使用 CS 已保存的发件配置，Microsoft OAuth 由发件人完成首次授权或过期后的重新授权。之后的模板、翻译、收件组、排期和进度操作都可走 API。

## 执行入口

以下命令在 Skill 根目录执行。凭据由环境注入，`whoami` 显示真实个人 CS 身份。

```bash
python3 scripts/cs_email.py whoami
python3 scripts/cs_email.py operations
python3 scripts/cs_email.py operation accounts
python3 scripts/cs_email.py operation templates --query brand=KB
python3 scripts/cs_email.py operation groups --query brand=KB
```

`operation oauth-refresh <发件账号ID> --apply` 只尝试续期指定账号。`operation oauth-status --apply` 会逐一尝试刷新账号列表中的 OAuth，成功时 CS 可能更新凭据。`can_send_email=false` 时检查返回原因，`AADSTS700082` 需要发件人在 [KB Operation](https://cs.addx.live/kb-operation) 的 Email Accounts 重新连接 Microsoft 邮箱。

## 立即发送或定时发送

从个人账号的列表解析实际 ID。以下为请求格式示例。

```json
{
  "campaign_key": "kb-2027-01-service-notice",
  "brand": "KB",
  "account_id": 1,
  "template_id": 3,
  "recipient_group_id": 5,
  "schedule": "utc",
  "at": "2027-01-12T10:30:00+08:00",
  "send_interval_seconds": 30,
  "max_daily_external": 2000
}
```

- `schedule: now` 省略 `at`，使用提交时刻开始发送，逐封遵循发送间隔。
- `schedule: utc` 输入带偏移或 `Z` 的 ISO 8601 日期时间，统一转换为 UTC 起点。
- `schedule: local` 输入不带偏移的日期时间，例如 `2027-01-12T10:30:00`。后端按每位收件人的时区排期，缺失时使用 `default_timezone`（默认 `America/Los_Angeles`）。如果收件人当地当天的时刻已过，后端移到当地次日。预览按排期起点估算顺延人数，并拒绝夏令时切换中重复或不存在的当地时刻。提交后可逐封核对实际排期。
- 默认按收件人语言选择模板。统一语言用 `fixed_locale`，并选择同品牌内名称唯一、只有目标语言正文且无译文的独立模板。各品牌模板和译文可通过 `templates`、`translations` 查询。
- 收件范围以显式收件人组为准。网页的任务级筛选和外发上限的服务端执行存在缺口。要筛选发送，先在实际成员中筛选，创建专用收件人组并回读核对，再用该组发。脚本显示按发件域名估算的外发人数，并保守地用全组人数校验单任务上限，超过时按日期分组排期。同日多个任务的总量由发件人统一控制。

```bash
python3 scripts/cs_email.py plan campaign.json
python3 scripts/cs_email.py submit campaign.json --expect '<plan 返回的 fingerprint>'
python3 scripts/cs_email.py progress '<任务 ID>'
```

预览读取实际成员、模板及附件元数据。OAuth 在提交时检查，SMTP 的连通性通过交办指定的内部测试收件人测试。创建后核对实际排队的发件账号、逐封收件人和要求统一的模板语言。发送器会在执行时读取模板、附件及联系人内容，定时任务结束前避免编辑它们。

`campaign_key` 是本次交办的稳定编号，重试沿用。CLI 在 `~/.local/state/cs-workspace/email/` 保存提交回执，同一机器和账号重复调用会返回已有任务或提示先对账。服务端幂等及跨机器防重需要平台支持。接口超时或 `verified=false` 时按任务列表与逐封进度核对并保留任务 ID。历史任务可能停在 `processing`，逐封 `sent`、`failed`、`cancelled` 才是实际终态，`sent` 表示 CS 记录已发送。

## 模板、译文和收件人组

`operations` 列出方法和路由。操作 JSON 用 `--body <文件>` 或 `--body -` 从 stdin 传入。创建、更新、翻译、删除等操作加 `--apply`。创建或恢复版本时 `editor_id` 由已验证的个人 CS 用户名填充。译文、版本等子资源命令先传父 ID，再传子 ID。

| 工作 | 调用方式 |
|---|---|
| 模板新增或修改 | `operation template-create --body template.json --apply` 或 `operation template-update <模板ID> --body patch.json --apply`。请求字段包含 `name`、`brand`、`locale`、`subject`、`body_html` 和可选 `description`。读取模板确认修改。 |
| 翻译预览 | `operation translate-one <模板ID> --body request.json --apply`，请求如 `{"target_locale":"fr-fr"}`。返回候选译文，创建译文用 `translation-create`，更新用 `translation-update <模板ID> <译文ID>`。 |
| 批量翻译并保存 | `operation translate-batch <模板ID> --body request.json --apply`，请求如 `{"target_locales":["fr-fr","ja-jp"]}`。逐项核对 `success`，接着通过 `operation translations <模板ID>` 回读。现有译文的修改通过独立更新路径。 |
| 版本和附件 | `template-versions`、`translation-versions` 查看列表。恢复、删除版本按入口传父 ID。附件和行内图用 `--upload <文件>`，附件下载用 `--download <文件>`。 |
| 导入和修改收件组 | 用 `group-create` 创建品牌对应的组。用 `recipients-add <组ID> --csv recipients.csv --apply` 上传含 `email` 表头的 CSV，或用 `--body` 传 JSON `{"recipients":[{"email":"test@example.com","locale":"fr-fr","timezone":"Europe/Paris"}]}`。写入后用 `recipients <组ID>` 回读。导入可能更新同品牌下的既有联系人，应使用交办中的姓名、语言和时区等信息。 |
| 邮件任务 | `tasks --query brand=KB` 和 `task-get <任务ID>` 查询。逐封明细用 `progress`，可用 `--csv <文件>` 导出。单封取消用 `message-cancel <任务ID> <逐封ID> --apply`，批量取消待发邮件用 `cancel-pending <任务ID> --apply`。删除整个任务用 `task-delete`，会移除任务及其进度记录。 |

具体字段及响应查 [线上 OpenAPI](https://cs.addx.live/api/v1/openapi.json)。用模板或收件人数据做回读时，结果仅向发起交办者展示所需范围。
