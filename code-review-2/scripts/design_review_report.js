"use strict";

const dimensions = [
  ["requirements", "设计范围与需求"], ["content", "内容、双语与品牌"],
  ["visual", "版式与视觉"], ["production", "源文件、导出与印前"],
  ["approval", "版本审批与结论"],
];
function renderDesign(result, report, section, ciAssessmentSummary = []) {
  // Reviewed text cannot close the trusted evidence disclosure or forge a summary.
  const escapeDisclosureTags = (value) => value.replace(/<\/?(?:details|summary)\b[^>]*>/gi,
    (tag) => tag.replace(/</g, "&lt;").replace(/>/g, "&gt;"));
  const safeSection = (value) => escapeDisclosureTags(section(value));
  const list = (values) => values.length ? values.map((value, index) => `${index + 1}. ${safeSection(value)}`).join("\n") : "无";
  const stageNames = { concept: "概念讨论", "design-review": "设计评审", "prepress-handoff": "印前交付" };
  const statusNames = { PASS: "已核对", FAIL: "需要修改", NEEDS_HUMAN: "还需确认", NOT_CHECKED: "尚未核对" };
  const conclusionNames = {
    "通过": "本阶段已检查的内容符合要求。",
    "有条件通过": "本阶段可以继续推进，请一并处理下方建议。",
    "不通过": "请先修改下方必须改的问题，再继续本阶段交付。",
    "审查未完成": "目前还不能给出完整结论，请先补齐下方材料或确认。",
  };
  const ciAssessmentEnabled = ciAssessmentSummary.length > 0;
  const reviewStatus = ciAssessmentEnabled && result.ci_assessment?.required_review_complete === false
    ? result.should_pass ? "partial" : "incomplete"
    : result.conclusion === "审查未完成" ? "incomplete" : "complete";
  const body = [`**本次结论：${conclusionNames[result.conclusion]}**`,
    `本次评审处于「${stageNames[report.stage]}」阶段。`,
    "本结论仅覆盖本阶段设计审查；印刷、量产或发送供应商仍需对应版本的授权。", ""];
  if (result.red_lines.length) body.push("**这次先处理这些问题**", list(result.red_lines), "");
  if (ciAssessmentSummary.length) body.push(...ciAssessmentSummary.map(escapeDisclosureTags), "");
  for (const [index, [key, title]] of dimensions.entries()) {
    const item = report.dimensions[key];
    body.push(`### ${index + 1}. ${title}`, `**${statusNames[item.status]}${item.required ? "" : "（本阶段非必需，见说明）"}**`,
      safeSection(item.summary));
    for (const finding of report.findings.filter((f) => f.dimension === key)) {
      const action = finding.blocking ? "必须改" : item.status === "NEEDS_HUMAN" ? "还需确认" : finding.severity === "P3" ? "建议" : "需修改";
      body.push(`#### ${action}：${safeSection(finding.path)} · ${safeSection(finding.location)}`,
        `- **看到的问题**：${safeSection(finding.actual)}`,
        `- **为什么要处理**：${safeSection(finding.impact)}`,
        `- **怎么改**：${safeSection(finding.fix)}`,
        `- **由谁判断什么**：${safeSection(finding.human_action)}`,
        "<details>", "<summary>对照要求与依据</summary>", "",
        `- **应达到的要求**：${safeSection(finding.expected)}`,
        `- **要求来源**：${safeSection(finding.source)}`,
        `- **机器记录**：${finding.severity}；blocking=${finding.blocking}`, "", "</details>");
    }
    body.push("<details>", "<summary>查看本项核查记录</summary>", "",
      `- **检查状态**: ${item.status}`, `- **证据**: ${list(item.evidence)}`, "", "</details>", "");
  }
  if ((result.incomplete_reasons || []).length) body.push("**还需补齐或确认**", list(result.incomplete_reasons), "");
  if (result.suggestions.length) body.push("**其他建议**", list(result.suggestions), "");
  body.push("<details>", "<summary>审查范围、版本与技术记录</summary>", "", safeSection(result.scope));
  if (result.review_profile === "mixed") body.push("#### 相关技术附录", safeSection(report.technical_appendix), "");
  body.push(`- **审查状态**: ${reviewStatus}`,
    `- **结论**: ${result.conclusion}`, `- **是否应通过**: ${result.should_pass ? "是" : "否"}`,
    `- **红线问题**: ${list(result.red_lines)}`,
    "- **放行记录**: manufacturing_release=false。",
    "- **发布方式**: CI 按结构化结果生成并发布本评论。", "", "</details>",
    `<!-- code-review-profile:${result.review_profile} -->`, "");
  return body.join("\n");
}
module.exports = { renderDesign };
