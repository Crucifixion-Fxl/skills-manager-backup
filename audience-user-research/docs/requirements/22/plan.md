# Issue 22 — Typeform 问卷发布与编辑页

## 背景

新建 Typeform 问卷默认私有；附着已有问卷不会改变源表单的公开状态，若源表单已发布，附着后仍公开。旧版 Personal API 只有 create/attach，Agent 会告诉用户 API 不支持发布。回读里的 `form_url` 是受访者页，Campaign 和个性化链接继续使用它，不能改成编辑页。

## 范围

- 审核 `POST /api/platform/v3/projects/{project_id}/research/{research_id}/journey/form/publish`
- 操作名 `personal_research_journey_form_publish`，action `forms.create`
- Agent 展示 API 返回的 `form_edit_url`，不把 `form_url` 当成编辑页，也不自行拼接 admin URL
- 用户确认要让受访者打开后才发布；成功才报告 `form_public=true`；发布不发送 Campaign
- bundled OpenAPI sha256 `c8b91579edb2b2ec5b014e1a10895516251fb703a42cfffb2aee46626d796b8f`

不在范围：发送 Campaign、新建线上问卷、Hermes / audiences 镜像。那些在本 MR 合入 `main` 之后由 audiences sync 汇入。

## 依赖

- Issue: https://gitlab.addx.ai/lli/user-research-skill/-/issues/22
- 本仓库无 staging 晋级分支；同类 Skill 契约直接合入 `main`
- OpenAPI 字节与即将合入 audiences 的生成文件相同。revision 仍是最近一次已审核 audiences commit `7cee40903d97e275a67f0bfaf91429f5e6715d5f`，因为含这份文件的 audiences commit 要等本 Skill 合入并 sync 之后才存在。绑定身份是 sha256。

## 验收

- 允许列表包含发布路径 `.../journey/form/publish`
- `SKILL.md` 与 `references/typeform-research.md` 要求展示 `form_edit_url` 并在确认后发布
- `update_source_lock.py --check`、operation registry check 与 unittest 全绿

## 相关文档

- `SKILL.md`
- `references/typeform-research.md`
- `references/platform-api.md`
- `references/errors-and-recovery.md`
- `contracts/project-control-plane.openapi.json`
