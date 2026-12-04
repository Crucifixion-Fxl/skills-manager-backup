#!/usr/bin/env node
/*
 * Render the model-owned review-result.json into the one Markdown shape that
 * the GitLab gate accepts. This is deliberately dependency-free: CI ships
 * Node but not Python/jq.
 */
"use strict";

const fs = require("node:fs");
const { ciAssessmentCapability, deadlineVerdictCapability, deterministicVerdictCapability, normalizeAndValidateResult } = require("./review_result_contract.cjs");

const cliArgs = process.argv.slice(2);
const input = cliArgs[0];
const output = cliArgs[1];
const optionArgs = cliArgs.slice(2);
const allowedOptions = new Set(["--ci-assessment", "--deadline-verdict", "--deterministic-verdict"]);
if (!input || !output || optionArgs.some((arg) => !allowedOptions.has(arg))
  || new Set(optionArgs).size !== optionArgs.length) {
  console.error("Usage: render_review_result.js <review-result.json> <review-body.md> [--ci-assessment] [--deadline-verdict] [--deterministic-verdict]");
  process.exit(2);
}
const ciAssessmentEnabled = optionArgs.includes("--ci-assessment");
const deadlineVerdictEnabled = optionArgs.includes("--deadline-verdict");
const deterministicVerdictEnabled = optionArgs.includes("--deterministic-verdict");
if ((deadlineVerdictEnabled || deterministicVerdictEnabled) && !ciAssessmentEnabled) {
  console.error("ERROR: invalid code-review result: [VERDICT_REQUIRES_CI_ASSESSMENT] ci_assessment");
  process.exit(2);
}

function fail(error) {
  console.error(`ERROR: invalid code-review result: [${error.code}] ${error.field}`);
  process.exit(2);
}

if (ciAssessmentEnabled && ciAssessmentCapability !== "ci-review-assessment/v1") {
  fail({ code: "CI_ASSESSMENT_CAPABILITY_UNAVAILABLE", field: "ci_assessment" });
}
if (deadlineVerdictEnabled && deadlineVerdictCapability !== "deadline-review-verdict/v1") {
  fail({ code: "DEADLINE_VERDICT_CAPABILITY_UNAVAILABLE", field: "ci_assessment" });
}
if (deterministicVerdictEnabled && deterministicVerdictCapability !== "deterministic-review-verdict/v1") {
  fail({ code: "DETERMINISTIC_VERDICT_CAPABILITY_UNAVAILABLE", field: "ci_assessment" });
}

let inputResult;
try {
  inputResult = JSON.parse(fs.readFileSync(input, "utf8"));
} catch (_) {
  fail({ code: "RESULT_JSON_INVALID", field: "$" });
}

const validation = normalizeAndValidateResult(inputResult, { ciAssessmentEnabled, deadlineVerdictEnabled, deterministicVerdictEnabled });
if (!validation.ok) fail(validation.error);
const result = validation.result;
const normalizedScore = typeof result.score === "number" ? `${result.score}/10` : result.score;
const incompleteReasons = result.incomplete_reasons === undefined ? [] : result.incomplete_reasons;
const usesDesignFields = result.review_profile !== undefined && result.review_profile !== "technical";
const reviewStatus = ciAssessmentEnabled && !result.ci_assessment.required_review_complete
  ? result.should_pass ? "partial" : "incomplete"
  : result.conclusion === "审查未完成" ? "incomplete" : "complete";
let designReport = null;
let renderDesign;
if (usesDesignFields) {
  const design = require("./design_review_report.js");
  designReport = result.design_review;
  renderDesign = design.renderDesign;
}

const allowedTddLevels = new Set(["T0", "T1", "T2", "T3", "T4", "N/A", "UNVERIFIED"]);
const allowedTddApplicability = new Set(["applicable", "not_applicable", "unknown"]);
const blockerStageLabels = new Map([
  ["source_semantics", "源码语义"],
  ["current_security", "当前安全/配置"],
  ["l3_release", "部署后 L3 验收"],
  ["product_baseline", "整机/整产品基线"],
]);
const maxTddSummaryChars = 2000;
const maxTddListItems = 20;
const maxTddItemChars = 1000;

function unverifiedTddAssessment(reason) {
  return {
    level: "UNVERIFIED",
    applicability: "unknown",
    summary: "TDD assessment 未能形成可信等级；Review 仍按非门禁方式继续。",
    evidence: [],
    gaps: [reason],
  };
}

function isTextArray(values) {
  return Array.isArray(values)
    && values.length <= maxTddListItems
    && values.every(
      (value) => typeof value === "string" && value.trim() && value.length <= maxTddItemChars,
    );
}

function normalizeTddAssessment() {
  if (result.tdd_assessment === undefined) {
    const reason = result.schema_version === "1.0"
      ? "legacy schema 1.0 result 未提供 TDD assessment。"
      : "schema 1.1 result 未提供 tdd_assessment。";
    return unverifiedTddAssessment(reason);
  }

  const assessment = result.tdd_assessment;
  if (!assessment || typeof assessment !== "object" || Array.isArray(assessment)) {
    return unverifiedTddAssessment("tdd_assessment 不是 object。");
  }
  if (!allowedTddLevels.has(assessment.level)) {
    return unverifiedTddAssessment("tdd_assessment.level 不受支持。");
  }
  if (!allowedTddApplicability.has(assessment.applicability)) {
    return unverifiedTddAssessment("tdd_assessment.applicability 不受支持。");
  }
  if (
    typeof assessment.summary !== "string"
    || !assessment.summary.trim()
    || assessment.summary.length > maxTddSummaryChars
  ) {
    return unverifiedTddAssessment("tdd_assessment.summary 缺失或超限。");
  }
  if (!isTextArray(assessment.evidence) || !isTextArray(assessment.gaps)) {
    return unverifiedTddAssessment("tdd_assessment evidence/gaps 格式无效。");
  }
  if (assessment.level !== "UNVERIFIED" && assessment.evidence.length === 0) {
    return unverifiedTddAssessment(`TDD level ${assessment.level} 缺少可定位 evidence。`);
  }
  if (assessment.level === "N/A" && assessment.applicability !== "not_applicable") {
    return unverifiedTddAssessment("TDD level N/A 与 applicability 不一致。");
  }
  if (assessment.applicability === "not_applicable" && assessment.level !== "N/A") {
    return unverifiedTddAssessment("applicability=not_applicable 与 TDD level 不一致。");
  }
  if (assessment.level === "UNVERIFIED" && assessment.applicability === "not_applicable") {
    return unverifiedTddAssessment("TDD level UNVERIFIED 不能对应 applicability=not_applicable。");
  }
  if (assessment.applicability === "unknown" && assessment.level !== "UNVERIFIED") {
    return unverifiedTddAssessment("applicability=unknown 与 TDD level 不一致。");
  }
  if (/^T[0-4]$/.test(assessment.level) && assessment.applicability !== "applicable") {
    return unverifiedTddAssessment(`TDD level ${assessment.level} 与 applicability 不一致。`);
  }
  return {
    level: assessment.level,
    applicability: assessment.applicability,
    summary: assessment.summary.trim(),
    evidence: assessment.evidence.map((value) => value.trim()),
    gaps: assessment.gaps.map((value) => value.trim()),
  };
}

const tddAssessment = normalizeTddAssessment();
const tddSignal = Buffer.from(JSON.stringify(tddAssessment), "utf8").toString("base64url");

function safeSection(value) {
  // Agent text remains Markdown, but cannot create a sixth top-level heading.
  const lineSeparator = ciAssessmentEnabled ? /\r\n?|\n/ : "\n";
  return value
    .trim()
    .replace(/<!--\s*code-review-tdd-assessment\s*:/gi, "&lt;!-- code-review-tdd-assessment:")
    .replace(/<!--\s*code-review-profile\s*:/gi, "&lt;!-- code-review-profile:")
    .replace(/^[ \t]{0,3}#{1,6}(\s+)/gm, "####$1")
    // Match the summary parser's whitespace, including vertical tabs and form feeds.
    // Process each line separately so whitespace cannot consume another line's prefix.
    .split(lineSeparator)
    .map((line) => {
      const legacySafeLine = line.replace(/^([\s\u0085]*[-*]?[\s\u0085]*\**(?:结论|评分|是否应通过|红线问题|建议改进)\**[\s\u0085]*[:：])/, "> $1");
      if (!ciAssessmentEnabled) return legacySafeLine;
      return legacySafeLine
        .replace(/^([\s\u0085]*[-*]?[\s\u0085]*\**(?:必要审查完整|阻断性审查缺口)\**[\s\u0085]*[:：])/, "> $1")
        .replace(/^([\s\u0085]*[-*]?[\s\u0085]*\*\*CI 审查完整性\*\*(?:[\s\u0085]*[:：]|[\s\u0085]*$))/, "> $1");
    })
    .join("\n");
}

function list(values) {
  if (values.length === 0) return "无";
  return values.map((value, index) => `${index + 1}. ${safeSection(value)}`).join("\n");
}

function detailList(label, values) {
  if (values.length === 0) return `- **${label}**: 无`;
  return [
    `- **${label}**:`,
    ...values.map((value, index) => `  ${index + 1}. ${safeSection(value)}`),
  ].join("\n");
}

const tddSection = [
  "**TDD Level（观测项，不参与门禁）**",
  `- **Level**: ${tddAssessment.level}`,
  `- **适用性**: ${tddAssessment.applicability}`,
  `- **摘要**: ${safeSection(tddAssessment.summary)}`,
  detailList("证据", tddAssessment.evidence),
  detailList("缺口", tddAssessment.gaps),
].join("\n");

function renderCiAssessmentSummary(assessment) {
  const blockingChecks = assessment.remaining_checks.filter((check) => check.blocking);
  const lines = [
    "**CI 审查完整性**",
    `- **必要审查完整**: ${assessment.required_review_complete ? "是" : "否"}`,
    blockingChecks.length > 0
      ? `- **阻断性审查缺口**: ${blockingChecks.length} 项`
      : assessment.required_review_complete
        ? "- **阻断性审查缺口**: 0 项（必要审查完整）"
        : "- **阻断性审查缺口**: 未细化（审查仍未完成；当前没有阻断明细，不表示缺口为零）",
  ];
  if (blockingChecks.length > 0) {
    lines.push(...blockingChecks.map((check, index) => {
      const proof = check.changed_path === undefined ? "" : [
        `变更路径：${check.changed_path}`,
        `未决问题：${check.unresolved_question}`,
        `required_by：${check.required_by}`,
        `固定证据：${check.fixed_evidence}`,
        `解除条件：${check.clearance_condition}`,
        `阶段：${blockerStageLabels.get(check.stage) || check.stage}`,
      ].map(safeSection).join("；");
      return `  ${index + 1}. 待核验事项及解除条件：${safeSection(check.description)}；必要性依据：${safeSection(check.basis)}`
        + (proof ? `；阻断证据：${proof}` : "");
    }));
  }
  if (result.conclusion === "审查未完成") {
    lines.push(result.red_lines.length === 0
      ? "- **说明**: 红线问题“无”仅表示当前未确认红线，不代表必要审查完整。"
      : "- **说明**: 红线发现与必要审查缺口分别记录，可以并存。");
  }
  return lines;
}

const ciAssessmentSummary = ciAssessmentEnabled ? renderCiAssessmentSummary(result.ci_assessment) : [];
const body = designReport ? renderDesign(result, designReport, safeSection, ciAssessmentSummary) : [
  "### 1. 范围（Scope）",
  safeSection(result.scope),
  "",
  "### 2. 文档规范",
  safeSection(result.documentation),
  "",
  "### 3. 内容质量",
  safeSection(result.quality),
  "",
  tddSection,
  "",
  "### 4. 端到端一致性",
  safeSection(result.e2e),
  "",
  "### 5. 总结",
  `- **审查状态**: ${reviewStatus}`,
  `- **结论**: ${result.conclusion}`,
  `- **评分**: ${normalizedScore}`,
  `- **是否应通过**: ${result.should_pass ? "是" : result.conclusion === "审查未完成" ? "否（审查未完成，暂不可合并）" : "否"}`,
  `- **TDD Level（观测项，不参与门禁）**: ${tddAssessment.level}`,
  `- **红线问题**: ${list(result.red_lines)}`,
  `- **未完成原因**: ${list(incompleteReasons)}`,
  ...(ciAssessmentSummary.length > 0 ? ["", ...ciAssessmentSummary] : []),
  `- **建议改进**: ${list(result.suggestions)}`,
  "- **执行方式**: CI 在 Agent 退出后按结构化结果确定性渲染并发布本评论。",
  "",
  `<!-- code-review-tdd-assessment:v1 ${tddSignal} -->`,
  "",
].join("\n");

function renderCiAssessmentFooter(assessment) {
  const nonBlockingChecks = assessment.remaining_checks.filter((check) => !check.blocking);
  const remainingChecks = nonBlockingChecks.length === 0
    ? assessment.required_review_complete && assessment.remaining_checks.length === 0
      ? "- **尚余检查**: 无"
      : "- **非阻断尚余检查**: 无"
    : [
        "- **非阻断尚余检查**:",
        ...nonBlockingChecks.map((check, index) =>
          `  ${index + 1}. ${safeSection(check.description)}；依据：${safeSection(check.basis)}`),
      ].join("\n");
  return [
    "#### CI 审查评估",
    detailList("已审查范围", assessment.reviewed_scope),
    remainingChecks,
  ].join("\n");
}

const renderedBody = ciAssessmentEnabled
  ? `${body.trimEnd()}\n\n${renderCiAssessmentFooter(result.ci_assessment)}\n`
  : body;
fs.writeFileSync(output, renderedBody, "utf8");
console.log(`rendered_review_body=${output}`);
