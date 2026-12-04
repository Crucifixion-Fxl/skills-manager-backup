# Issue 21 — Lock OpenAPI so Research list and Idea summary accept Admin detail URLs

## 背景

Issue 18 已要求 Agent 原样展示 `idea_detail_url` / `research_detail_url` /
`voc_detail_url`，但当时把 OpenAPI 快照更新排除在范围外。生产 Personal API 现已在
研究列表和 Idea 结果汇总中返回这些字段。Skill 契约仍是 `additionalProperties: false`
的旧快照，线上读回触发 `invalid_response_schema`，Agent 无法核验问卷是否仍在收集、
最新答卷数和报告发布状态。

## 范围

- 把 bundled `project-control-plane.openapi.json` 锁定到 audiences `master`
  `7cee40903d97e275a67f0bfaf91429f5e6715d5f`
- 合同测试锁住 list / summary 响应里的 Admin 详情 URL 字段，证明带这些字段的生产形状
  能通过校验
- 未声明字段继续 fail-closed

不在范围：Hermes skill mirror、Audience 后端再改字段、v1/v2 历史契约、发送/排期。

## 依赖

- Relates to https://gitlab.addx.ai/lli/user-research-skill/-/issues/21
- Follows https://gitlab.addx.ai/lli/user-research-skill/-/issues/18
- 本仓库无 staging 晋级分支；同类 Skill 契约 hotfix 直接合入 `main`

## 验收

- `GET .../research` 与 `GET .../ideas/{id}/research-summary` 的生产形状（含
  `research_detail_url` / `idea_detail_url`）通过 `validate_operation_response`
- OpenAPI `ResearchBinding` / `IdeaResearchSummary` / VOC 发现与 native run 声明对应
  详情 URL 字段
- `update_source_lock.py --check` 与 unittest 全绿

## 相关文档

- Issue: https://gitlab.addx.ai/lli/user-research-skill/-/issues/21
- `contracts/project-control-plane.openapi.json`
- `scripts/update_source_lock.py`
- `tests/test_contracts.py`
