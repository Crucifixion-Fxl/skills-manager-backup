"use strict";

import { array, boolean, enum as zodEnum, number, object, string, union, unknown } from "zod";

const z = { array, boolean, enum: zodEnum, number, object, string, union, unknown };

const contractVersion = 1;
const ciAssessmentCapability = "ci-review-assessment/v1";
const deadlineVerdictCapability = "deadline-review-verdict/v1";
const deterministicVerdictCapability = "deterministic-review-verdict/v1";
const designDimensions = ["requirements", "content", "visual", "production", "approval"];
const designStatuses = ["PASS", "FAIL", "NEEDS_HUMAN", "NOT_CHECKED"];
const conclusions = ["通过", "有条件通过", "不通过", "审查未完成"];
const technicalProfile = "technical";
const designScoreRule = { profiles: ["design", "mixed"], requiredScore: "N/A" };
const scoreRuleDescription = `${technicalProfile}: N/A or a 0-10 score with at most one decimal; numeric values remain compatible; `
  + `${designScoreRule.profiles.join(" and ")}: ${designScoreRule.requiredScore} only; numeric code scores are invalid.`;

const conclusionPasses = new Map([
  ["通过", true],
  ["有条件通过", true],
  ["不通过", false],
  ["审查未完成", false],
]);

const messages = {
  RESULT_ROOT_INVALID: "root must be an object",
  SCHEMA_VERSION_UNSUPPORTED: "schema_version must be 1.0 or 1.1",
  CONCLUSION_UNSUPPORTED: "conclusion is not supported",
  SHOULD_PASS_INVALID: "should_pass must be boolean",
  CONCLUSION_SHOULD_PASS_MISMATCH: "conclusion and should_pass are inconsistent",
  SCORE_INVALID: "score must be N/A or a 0.0-10.0 /10 value",
  INCOMPLETE_SCORE_INVALID: "incomplete review must use score N/A",
  TEXT_REQUIRED: "must be a non-empty string",
  TEXT_ARRAY_INVALID: "red_lines and suggestions must be arrays",
  TEXT_ARRAY_ENTRY_INVALID: "entries must be non-empty strings",
  REJECTION_REQUIRES_RED_LINES: "a rejected review requires red_lines",
  RED_LINES_FORBID_PASS: "red_lines require should_pass=false",
  INCOMPLETE_REASONS_INVALID: "incomplete_reasons must be an array of non-empty strings",
  INCOMPLETE_REASONS_REQUIRE_INCOMPLETE: "incomplete_reasons require conclusion=审查未完成",
  REVIEW_PROFILE_UNSUPPORTED: "review_profile is unsupported",
  TECHNICAL_DESIGN_REVIEW_FORBIDDEN: "technical profile cannot hide design_review",
  DESIGN_SCHEMA_VERSION_INVALID: "design profile requires schema 1.1",
  DESIGN_SCORE_INVALID: `${designScoreRule.profiles.join("/")} profiles require score ${designScoreRule.requiredScore}, not a code score`,
  DESIGN_REVIEW_REQUIRED: "design_review and dimensions are required",
  DESIGN_STAGE_UNSUPPORTED: "design stage is unsupported",
  DESIGN_DIMENSION_UNKNOWN: "unknown design dimension",
  DESIGN_DIMENSION_INVALID: "invalid design dimension",
  DESIGN_EVIDENCE_INVALID: "design_review dimensions evidence is invalid",
  DESIGN_EVIDENCE_TOO_MANY: "design_review dimensions evidence contains too many entries",
  DESIGN_FINDINGS_INVALID: "design findings must be a bounded array",
  DESIGN_FINDING_INVALID: "invalid design finding",
  DESIGN_STATUS_REQUIRES_EVIDENCE: "design status needs evidence",
  REQUIRED_DESIGN_FAILURE_FORBIDS_PASS: "required failed design dimension cannot pass",
  REQUIRED_DESIGN_CHECK_INCOMPLETE: "required unchecked design dimension requires incomplete conclusion",
  P0_DESIGN_FINDING_MUST_BLOCK: "P0 cannot be nonblocking",
  BLOCKING_DESIGN_FINDING_REQUIRES_REJECTION: "blocking finding requires rejection and red_lines",
  MIXED_TECHNICAL_APPENDIX_REQUIRED: "mixed profile requires relevant technical_appendix",
  DESIGN_TECHNICAL_APPENDIX_FORBIDDEN: "design profile cannot hide a technical appendix",
  INCOMPLETE_DESIGN_REASONS_REQUIRED: "incomplete design review requires specific reasons",
  CI_ASSESSMENT_REQUIRED: "ci_assessment is required when CI assessment is enabled",
  CI_ASSESSMENT_INVALID: "ci_assessment is invalid",
  CI_ASSESSMENT_REVIEWED_SCOPE_REQUIRED: "a complete CI assessment requires reviewed_scope",
  CI_ASSESSMENT_COMPLETION_MISMATCH: "CI assessment completion and conclusion are inconsistent",
  CI_ASSESSMENT_INCOMPLETE_REASONS_REQUIRED: "an incomplete CI assessment requires incomplete_reasons",
  CI_ASSESSMENT_BLOCKING_CHECK: "a blocking remaining check cannot be reported as review complete or passing",
  CI_ASSESSMENT_CONDITIONAL_REQUIRED: "a passing review with remaining checks must use 有条件通过",
  DEADLINE_PARTIAL_SCORE_REQUIRED: "a partial conditional pass must use score N/A",
  DEADLINE_PARTIAL_CHECKS_REQUIRED: "a partial conditional pass must disclose its remaining checks",
  DETERMINISTIC_PARTIAL_SCORE_REQUIRED: "a partial deterministic verdict must use score N/A",
  DETERMINISTIC_PARTIAL_CHECKS_REQUIRED: "a partial deterministic verdict must disclose its remaining checks",
  DETERMINISTIC_NONBLOCKING_INCOMPLETE: "a reviewed non-blocking gap must use a partial conditional verdict",
  DETERMINISTIC_BLOCKER_PROOF_REQUIRED: "a deterministic blocking check requires complete impact and clearance evidence",
};

const contractCodes = new Set(Object.keys(messages));

function nonEmptyString(schema, description, maxLength, errorCode = "TEXT_REQUIRED") {
  let value = schema.string()
    .min(1, { message: errorCode })
    .regex(/[^\s\u0085]/u, { message: errorCode });
  if (maxLength !== undefined) {
    value = value.max(maxLength)
      .refine((text) => text.length <= maxLength, { message: errorCode });
  }
  return value.describe(description);
}

function validationOptionsFrom(options = {}) {
  if (!options || typeof options !== "object" || Array.isArray(options)) {
    throw new TypeError("validation options must be an object");
  }
  if (options.ciAssessmentEnabled !== undefined && typeof options.ciAssessmentEnabled !== "boolean") {
    throw new TypeError("ciAssessmentEnabled must be an explicit boolean");
  }
  if (options.deadlineVerdictEnabled !== undefined && typeof options.deadlineVerdictEnabled !== "boolean") {
    throw new TypeError("deadlineVerdictEnabled must be an explicit boolean");
  }
  if (options.deterministicVerdictEnabled !== undefined && typeof options.deterministicVerdictEnabled !== "boolean") {
    throw new TypeError("deterministicVerdictEnabled must be an explicit boolean");
  }
  const ciAssessmentEnabled = options.ciAssessmentEnabled === true;
  const deadlineVerdictEnabled = options.deadlineVerdictEnabled === true;
  const deterministicVerdictEnabled = options.deterministicVerdictEnabled === true;
  if (deadlineVerdictEnabled && !ciAssessmentEnabled) {
    throw new TypeError("deadlineVerdictEnabled requires ciAssessmentEnabled=true");
  }
  if (deterministicVerdictEnabled && !ciAssessmentEnabled) {
    throw new TypeError("deterministicVerdictEnabled requires ciAssessmentEnabled=true");
  }
  return { ciAssessmentEnabled, deadlineVerdictEnabled, deterministicVerdictEnabled };
}

function ciAssessmentSchema(schema, options = {}) {
  const { deadlineVerdictEnabled = false, deterministicVerdictEnabled = false } = options;
  const reviewedScope = nonEmptyString(schema, "A concrete source, behavior, or review area covered by this CI review.", 500, "CI_ASSESSMENT_INVALID");
  const blockerProof = deterministicVerdictEnabled ? {
    changed_path: nonEmptyString(schema, "A path changed in the fixed current diff that creates this unresolved risk.", 500, "CI_ASSESSMENT_INVALID").optional(),
    unresolved_question: nonEmptyString(schema, "The specific correctness or security question about the changed behavior.", 1000, "CI_ASSESSMENT_INVALID").optional(),
    required_by: nonEmptyString(schema, "The concrete requirement or review gate and its trusted source.", 1000, "CI_ASSESSMENT_INVALID").optional(),
    fixed_evidence: nonEmptyString(schema, "Fixed evidence identity and the observed facts that connect the changed path to the risk.", 2000, "CI_ASSESSMENT_INVALID").optional(),
    clearance_condition: nonEmptyString(schema, "The specific fixed evidence and outcome that would clear this check.", 1000, "CI_ASSESSMENT_INVALID").optional(),
    stage: schema.enum(["source_semantics", "current_security", "l3_release", "product_baseline"])
      .describe("Review stage for this blocking gap." ).optional(),
  } : {};
  const remainingCheck = schema.object({
    description: nonEmptyString(schema, "For a blocking check, state the pending verification and concrete clearance condition; otherwise state the remaining check, up to 1000 UTF-16 code units.", 1000, "CI_ASSESSMENT_INVALID"),
    blocking: schema.boolean().describe("Whether this remaining check prevents a passing review."),
    basis: nonEmptyString(schema, "For a blocking check, explain why the work is required; otherwise explain why it is non-blocking or out of scope, up to 2000 UTF-16 code units.", 2000, "CI_ASSESSMENT_INVALID"),
    ...blockerProof,
  }).strict().describe("A bounded remaining review check with its blocking status and justification.");
  return schema.object({
    required_review_complete: schema.boolean().describe("Whether all necessary review work for the trusted scope is complete."
      + (deadlineVerdictEnabled || deterministicVerdictEnabled ? " Keep false when coverage is incomplete, including a partial conditional result." : "")),
    reviewed_scope: schema.array(reviewedScope).max(100)
      .describe("At most 100 concrete reviewed source, behavior, or review areas."
        + (deadlineVerdictEnabled || deterministicVerdictEnabled ? " A partial conditional result requires at least one area actually reviewed." : "")),
    remaining_checks: schema.array(remainingCheck).max(50)
      .describe("At most 50 remaining checks; a passing result may contain only justified non-blocking checks."
        + (deadlineVerdictEnabled ? " A deadline partial result must list every unreviewed scope as non-blocking and include at least one item." : "")
        + (deterministicVerdictEnabled ? " A partial conditional result is available at any review stage; blocking items require all structured impact and clearance fields." : "")),
  }).strict().describe("CI-only review completion assessment."
    + (deadlineVerdictEnabled ? " Deadline partial passes retain incomplete_reasons, use score N/A, and require no red_lines or blocking checks." : "")
    + (deterministicVerdictEnabled ? " Partial conditional passes retain incomplete_reasons, use score N/A, and require no red_lines or blocking checks." : ""));
}

function designDimension(schema) {
  return schema.object({
    status: schema.enum(designStatuses).describe("Observed status of this design dimension."),
    required: schema.boolean().describe("Whether this dimension is required in the current review stage."),
    summary: nonEmptyString(schema, "A concise design-dimension summary, up to 16000 UTF-16 code units.", 16000, "DESIGN_DIMENSION_INVALID"),
    evidence: schema.array(nonEmptyString(schema, "Located evidence, up to 16000 UTF-16 code units.", 16000, "DESIGN_EVIDENCE_INVALID"))
      .max(30)
      .describe("At most 30 non-empty evidence strings."),
  }).passthrough().describe("A single design review dimension.");
}

function designFinding(schema) {
  return schema.object({
    dimension: schema.enum(designDimensions).describe("Design dimension this finding belongs to."),
    path: nonEmptyString(schema, "Affected file or artifact path, up to 16000 UTF-16 code units.", 16000, "DESIGN_FINDING_INVALID"),
    location: nonEmptyString(schema, "Precise page, section, or source location.", 16000, "DESIGN_FINDING_INVALID"),
    actual: nonEmptyString(schema, "What the reviewed artifact currently contains.", 16000, "DESIGN_FINDING_INVALID"),
    expected: nonEmptyString(schema, "The requirement or expected state.", 16000, "DESIGN_FINDING_INVALID"),
    source: nonEmptyString(schema, "Source for the requirement or expected state.", 16000, "DESIGN_FINDING_INVALID"),
    severity: schema.enum(["P0", "P1", "P2", "P3"]).describe("Finding severity."),
    blocking: schema.boolean().describe("Whether this finding prevents a passing conclusion."),
    impact: nonEmptyString(schema, "Why this finding matters.", 16000, "DESIGN_FINDING_INVALID"),
    fix: nonEmptyString(schema, "Concrete correction or next action.", 16000, "DESIGN_FINDING_INVALID"),
    human_action: nonEmptyString(schema, "Human decision or action still required.", 16000, "DESIGN_FINDING_INVALID"),
  }).passthrough().describe("A located, actionable design finding.");
}

function designReview(schema) {
  const dimensions = Object.fromEntries(designDimensions.map((key) => [key, designDimension(schema)]));
  return schema.object({
    stage: schema.enum(["concept", "design-review", "prepress-handoff"])
      .describe("Design review stage."),
    dimensions: schema.object(dimensions).strict()
      .describe("The five required design review dimensions."),
    findings: schema.array(designFinding(schema)).max(100)
      .describe("At most 100 structured design findings."),
    technical_appendix: schema.string().max(16000)
      .refine((text) => text.length <= 16000, { message: "maximum length exceeded" })
      .optional()
      .describe("Required for mixed reviews; prohibited for pure design reviews."),
  }).passthrough().describe("Structured design review details.");
}

function createToolArgs(schema, options = {}) {
  if (!schema || typeof schema.object !== "function" || typeof schema.string !== "function") {
    throw new TypeError("createToolArgs requires the SDK Zod namespace");
  }
  const { ciAssessmentEnabled, deadlineVerdictEnabled, deterministicVerdictEnabled } = validationOptionsFrom(options);

  const args = {
    schema_version: schema.enum(["1.0", "1.1"])
      .describe("Result schema version. New submissions use 1.1; 1.0 remains readable for rolling upgrades."),
    conclusion: schema.enum(conclusions).describe("Final review conclusion."),
    score: schema.union([
      schema.number().min(0).max(10).multipleOf(0.1)
        .refine((value) => Number.isFinite(value) && Number.isInteger(value * 10)),
      schema.string().regex(/^(?:[0-9](?:\.[0-9])?|10(?:\.0)?)\/10$|^N\/A$/),
    ]).describe(`Score rules by review_profile: ${scoreRuleDescription}`
      + (deadlineVerdictEnabled || deterministicVerdictEnabled ? " A partial conditional CI pass must use N/A, not an estimated full-review score." : "")),
    should_pass: schema.boolean()
      .describe("True for 通过 or 有条件通过; false for 不通过 or 审查未完成."
        + (deadlineVerdictEnabled ? " An incomplete CI assessment may conditionally pass only under the deadline verdict rules." : "")
        + (deterministicVerdictEnabled ? " An evidence-based partial conditional result is available before or after the review cutoff." : "")),
    scope: nonEmptyString(schema, "Files, revisions, and scope covered by this review."),
    documentation: nonEmptyString(schema, "Documentation and policy findings."),
    quality: nonEmptyString(schema, "Implementation quality and risk findings."),
    tdd_assessment: schema.unknown().optional()
      .describe("Optional non-gating TDD observation; invalid values degrade to UNVERIFIED during rendering."),
    e2e: nonEmptyString(schema, "End-to-end consistency and validation findings."),
    red_lines: schema.array(nonEmptyString(schema, "A non-empty blocking finding.", undefined, "TEXT_ARRAY_ENTRY_INVALID"))
      .describe("Confirmed blocking findings; a non-empty list forces should_pass=false."
        + (deadlineVerdictEnabled || deterministicVerdictEnabled ? " Include confirmed findings only; assess uncertain candidates through non-blocking disclosures or a proven blocking remaining check." : "")),
    incomplete_reasons: schema.array(nonEmptyString(schema, "A specific incomplete-review reason.", undefined, "INCOMPLETE_REASONS_INVALID")).optional()
      .describe("Specific reasons the review is incomplete."
        + (deadlineVerdictEnabled ? " A deadline conditional pass retains these coverage gaps." : "")
        + (deterministicVerdictEnabled ? " A partial conditional pass retains these coverage gaps at any review stage." : "")),
    suggestions: schema.array(nonEmptyString(schema, "A non-empty non-blocking suggestion.", undefined, "TEXT_ARRAY_ENTRY_INVALID"))
      .describe("Non-blocking suggestions."),
    review_profile: schema.enum([technicalProfile, ...designScoreRule.profiles]).optional()
      .describe(`Review profile; omitted means ${technicalProfile}. ${scoreRuleDescription}`),
    design_review: designReview(schema).nullable().optional()
      .describe("Required for design and mixed profiles. Only technical null is normalized to omission."),
  };
  if (ciAssessmentEnabled) args.ci_assessment = ciAssessmentSchema(schema, { deadlineVerdictEnabled, deterministicVerdictEnabled });
  return args;
}

function addIssue(ctx, code, field) {
  const path = field === "$" ? [] : field.split(".");
  ctx.addIssue({ code: "custom", path, message: code });
}

function crossFieldRules(result, ctx, options = {}) {
  if (!conclusionPasses.has(result.conclusion) || typeof result.should_pass !== "boolean" || !Array.isArray(result.red_lines)) {
    return;
  }
  if (result.should_pass !== conclusionPasses.get(result.conclusion)) {
    addIssue(ctx, "CONCLUSION_SHOULD_PASS_MISMATCH", "should_pass");
  }
  const normalizedScore = typeof result.score === "number" ? `${result.score}/10` : result.score;
  if (result.conclusion === "审查未完成" && normalizedScore !== "N/A") {
    addIssue(ctx, "INCOMPLETE_SCORE_INVALID", "score");
  }
  if (result.conclusion === "不通过" && result.red_lines.length === 0) {
    addIssue(ctx, "REJECTION_REQUIRES_RED_LINES", "red_lines");
  }
  if (result.red_lines.length > 0 && result.should_pass) {
    addIssue(ctx, "RED_LINES_FORBID_PASS", "red_lines");
  }
  const incompleteReasons = Array.isArray(result.incomplete_reasons) ? result.incomplete_reasons : [];
  const deterministicVerdictEnabled = options.deterministicVerdictEnabled === true;
  const partialConditionalVerdict = (options.deadlineVerdictEnabled === true || deterministicVerdictEnabled)
    && result.ci_assessment?.required_review_complete === false
    && result.conclusion === "有条件通过"
    && result.should_pass === true;
  const partialRedLineRejection = deterministicVerdictEnabled
    && result.ci_assessment?.required_review_complete === false
    && result.conclusion === "不通过"
    && result.should_pass === false
    && result.red_lines.length > 0;
  if (incompleteReasons.length > 0 && result.conclusion !== "审查未完成" && !partialConditionalVerdict && !partialRedLineRejection) {
    addIssue(ctx, "INCOMPLETE_REASONS_REQUIRE_INCOMPLETE", "incomplete_reasons");
  }

  if (options.ciAssessmentEnabled === true && result.ci_assessment && typeof result.ci_assessment === "object") {
    const assessment = result.ci_assessment;
    const reviewIncomplete = result.conclusion === "审查未完成";
    if ((assessment.required_review_complete || partialConditionalVerdict) && assessment.reviewed_scope.length === 0) {
      addIssue(ctx, "CI_ASSESSMENT_REVIEWED_SCOPE_REQUIRED", "ci_assessment.reviewed_scope");
    }
    const partialReviewVerdict = partialConditionalVerdict || partialRedLineRejection;
    if (!partialReviewVerdict && assessment.required_review_complete === reviewIncomplete) {
      addIssue(ctx, "CI_ASSESSMENT_COMPLETION_MISMATCH", "ci_assessment.required_review_complete");
    }
    if (!assessment.required_review_complete && incompleteReasons.length === 0) {
      addIssue(ctx, "CI_ASSESSMENT_INCOMPLETE_REASONS_REQUIRED", "incomplete_reasons");
    }
    if (assessment.remaining_checks.some((check) => check.blocking)
      && (assessment.required_review_complete || result.should_pass)) {
      addIssue(ctx, "CI_ASSESSMENT_BLOCKING_CHECK", "ci_assessment.remaining_checks");
    }
    if (deterministicVerdictEnabled && assessment.remaining_checks.some((check) => check.blocking
      && ["changed_path", "unresolved_question", "required_by", "fixed_evidence", "clearance_condition", "stage"]
        .some((field) => typeof check[field] !== "string" || !check[field].trim()))) {
      addIssue(ctx, "DETERMINISTIC_BLOCKER_PROOF_REQUIRED", "ci_assessment.remaining_checks");
    }
    if (result.conclusion === "通过" && assessment.remaining_checks.length > 0) {
      addIssue(ctx, "CI_ASSESSMENT_CONDITIONAL_REQUIRED", "ci_assessment.remaining_checks");
    }
    if (partialConditionalVerdict && normalizedScore !== "N/A") {
      addIssue(ctx, deterministicVerdictEnabled ? "DETERMINISTIC_PARTIAL_SCORE_REQUIRED" : "DEADLINE_PARTIAL_SCORE_REQUIRED", "score");
    }
    if (partialConditionalVerdict && assessment.remaining_checks.length === 0) {
      addIssue(ctx, deterministicVerdictEnabled ? "DETERMINISTIC_PARTIAL_CHECKS_REQUIRED" : "DEADLINE_PARTIAL_CHECKS_REQUIRED", "ci_assessment.remaining_checks");
    }
    if (partialRedLineRejection && normalizedScore !== "N/A") {
      addIssue(ctx, "DETERMINISTIC_PARTIAL_SCORE_REQUIRED", "score");
    }
    if (deterministicVerdictEnabled && !assessment.required_review_complete
      && assessment.reviewed_scope.length > 0
      && result.conclusion === "审查未完成"
      && !assessment.remaining_checks.some((check) => check.blocking)
      && result.red_lines.length === 0) {
      addIssue(ctx, "DETERMINISTIC_NONBLOCKING_INCOMPLETE", "conclusion");
    }
  }

  const profile = result.review_profile === undefined ? "technical" : result.review_profile;
  if (!["technical", "design", "mixed"].includes(profile)) return;
  if (profile === "technical") {
    if (result.design_review !== undefined) {
      addIssue(ctx, "TECHNICAL_DESIGN_REVIEW_FORBIDDEN", "design_review");
    }
    return;
  }
  if (result.schema_version !== "1.1") {
    addIssue(ctx, "DESIGN_SCHEMA_VERSION_INVALID", "schema_version");
    return;
  }
  if (designScoreRule.profiles.includes(profile) && result.score !== designScoreRule.requiredScore) {
    addIssue(ctx, "DESIGN_SCORE_INVALID", "score");
    return;
  }
  if (result.design_review === undefined || result.design_review === null) {
    addIssue(ctx, "DESIGN_REVIEW_REQUIRED", "design_review");
    return;
  }

  const report = result.design_review;
  if (!report || typeof report !== "object" || Array.isArray(report)
    || !report.dimensions || typeof report.dimensions !== "object" || Array.isArray(report.dimensions)
    || !Array.isArray(report.findings)) return;
  for (const key of designDimensions) {
    const item = report.dimensions[key];
    if (!item || typeof item !== "object" || Array.isArray(item) || !Array.isArray(item.evidence)) return;
    if (["PASS", "FAIL"].includes(item.status) && item.evidence.length === 0) {
      addIssue(ctx, "DESIGN_STATUS_REQUIRES_EVIDENCE", `design_review.dimensions.${key}.evidence`);
    }
    if (item.required && item.status === "FAIL" && result.should_pass) {
      addIssue(ctx, "REQUIRED_DESIGN_FAILURE_FORBIDS_PASS", `design_review.dimensions.${key}.status`);
    }
    if (item.required && ["NOT_CHECKED", "NEEDS_HUMAN"].includes(item.status)
      && result.conclusion !== "审查未完成" && !partialConditionalVerdict && !partialRedLineRejection) {
      addIssue(ctx, "REQUIRED_DESIGN_CHECK_INCOMPLETE", `design_review.dimensions.${key}.status`);
    }
  }
  report.findings.forEach((finding, index) => {
    if (!finding || typeof finding !== "object" || Array.isArray(finding)) return;
    if (finding.severity === "P0" && !finding.blocking) {
      addIssue(ctx, "P0_DESIGN_FINDING_MUST_BLOCK", `design_review.findings.${index}.blocking`);
    }
    if (finding.blocking && (result.should_pass || result.red_lines.length === 0)) {
      addIssue(ctx, "BLOCKING_DESIGN_FINDING_REQUIRES_REJECTION", `design_review.findings.${index}.blocking`);
    }
  });
  if (profile === "mixed" && (
    typeof report.technical_appendix !== "string"
    || !report.technical_appendix.trim()
    || report.technical_appendix.length > 16000
  )) {
    addIssue(ctx, "MIXED_TECHNICAL_APPENDIX_REQUIRED", "design_review.technical_appendix");
  }
  if (profile === "design" && report.technical_appendix !== undefined) {
    addIssue(ctx, "DESIGN_TECHNICAL_APPENDIX_FORBIDDEN", "design_review.technical_appendix");
  }
  if (result.conclusion === "审查未完成" && incompleteReasons.length === 0) {
    addIssue(ctx, "INCOMPLETE_DESIGN_REASONS_REQUIRED", "incomplete_reasons");
  }

}

function createResultSchema(schema, options = {}) {
  const validationOptions = validationOptionsFrom(options);
  return schema.object(createToolArgs(schema, options))
    .superRefine((result, ctx) => crossFieldRules(result, ctx, validationOptions));
}

const standaloneResultSchema = createResultSchema(z);
const standaloneCiAssessmentResultSchema = createResultSchema(z, { ciAssessmentEnabled: true });
const standaloneDeadlineVerdictResultSchema = createResultSchema(z, {
  ciAssessmentEnabled: true,
  deadlineVerdictEnabled: true,
});
const standaloneDeterministicVerdictResultSchema = createResultSchema(z, {
  ciAssessmentEnabled: true,
  deterministicVerdictEnabled: true,
});

const topLevelFields = new Set([
  "schema_version", "conclusion", "score", "should_pass", "scope", "documentation", "quality",
  "tdd_assessment", "e2e", "red_lines", "incomplete_reasons", "suggestions", "review_profile", "design_review", "ci_assessment",
]);
const dimensionFields = new Set(["status", "required", "summary", "evidence"]);
const findingFieldsAllowed = new Set([
  "dimension", "path", "location", "actual", "expected", "source", "severity", "blocking", "impact", "fix", "human_action",
]);

function isArrayIndex(segment) {
  return typeof segment === "string" && /^(?:0|[1-9][0-9]{0,2})$/.test(segment);
}

function safeFieldPath(path) {
  if (path.length === 0) return "$";
  const parts = path.map(String);
  if (!topLevelFields.has(parts[0])) return "$";
  if (parts[0] === "ci_assessment") {
    if (parts.length === 1) return "ci_assessment";
    if (["required_review_complete", "reviewed_scope", "remaining_checks"].includes(parts[1])) {
      return `ci_assessment.${parts[1]}`;
    }
    return "ci_assessment";
  }
  if (parts[0] !== "design_review") return parts[0];
  if (parts.length === 1) return "design_review";
  if (parts[1] === "stage" || parts[1] === "technical_appendix") return `design_review.${parts[1]}`;
  if (parts[1] === "dimensions") {
    if (parts.length === 2) return "design_review.dimensions";
    if (!designDimensions.includes(parts[2])) return "design_review.dimensions";
    if (parts.length === 3) return `design_review.dimensions.${parts[2]}`;
    if (parts[3] === "status" || parts[3] === "required" || parts[3] === "summary" || parts[3] === "evidence") {
      return `design_review.dimensions.${parts[2]}.${parts[3]}`;
    }
    return `design_review.dimensions.${parts[2]}`;
  }
  if (parts[1] === "findings") {
    if (parts.length === 2) return "design_review.findings";
    if (!isArrayIndex(parts[2])) return "design_review.findings";
    if (parts.length === 3) return `design_review.findings.${parts[2]}`;
    if (findingFieldsAllowed.has(parts[3])) return `design_review.findings.${parts[2]}.${parts[3]}`;
    return `design_review.findings.${parts[2]}`;
  }
  return "design_review";
}

function errorForIssue(issue, input) {
  const field = safeFieldPath(issue.path);
  if (contractCodes.has(issue.message)) return { code: issue.message, field };
  if (field === "ci_assessment") {
    return {
      code: input.ci_assessment === undefined ? "CI_ASSESSMENT_REQUIRED" : "CI_ASSESSMENT_INVALID",
      field,
    };
  }
  if (field.startsWith("ci_assessment.")) return { code: "CI_ASSESSMENT_INVALID", field };
  if (field === "schema_version") return { code: "SCHEMA_VERSION_UNSUPPORTED", field };
  if (field === "conclusion") return { code: "CONCLUSION_UNSUPPORTED", field };
  if (field === "score") return { code: "SCORE_INVALID", field };
  if (field === "should_pass") return { code: "SHOULD_PASS_INVALID", field };
  if (field === "red_lines" || field === "suggestions") {
    const code = issue.path.length > 1 ? "TEXT_ARRAY_ENTRY_INVALID" : "TEXT_ARRAY_INVALID";
    return { code, field };
  }
  if (field === "incomplete_reasons") return { code: "INCOMPLETE_REASONS_INVALID", field };
  if (field === "review_profile") return { code: "REVIEW_PROFILE_UNSUPPORTED", field };
  if (field === "design_review.stage") return { code: "DESIGN_STAGE_UNSUPPORTED", field };
  if (field === "design_review.dimensions") {
    const code = issue.code === "unrecognized_keys" ? "DESIGN_DIMENSION_UNKNOWN" : "DESIGN_REVIEW_REQUIRED";
    return { code, field };
  }
  if (field.startsWith("design_review.dimensions.")) {
    const parts = field.split(".");
    const dimension = parts[2];
    if (parts[3] === "evidence") {
      const code = issue.code === "too_big" && issue.maximum === 30
        ? "DESIGN_EVIDENCE_TOO_MANY"
        : "DESIGN_EVIDENCE_INVALID";
      return { code, field };
    }
    return { code: "DESIGN_DIMENSION_INVALID", field: `design_review.dimensions.${dimension}` };
  }
  if (field === "design_review.findings" || field.startsWith("design_review.findings.")) {
    const code = issue.code === "too_big" || issue.code === "invalid_type" && field === "design_review.findings"
      ? "DESIGN_FINDINGS_INVALID"
      : "DESIGN_FINDING_INVALID";
    return { code, field: field === "design_review.findings" ? field : field.split(".").slice(0, 3).join(".") };
  }
  if (field === "design_review.technical_appendix") {
    const code = input.review_profile === "design" ? "DESIGN_TECHNICAL_APPENDIX_FORBIDDEN" : "MIXED_TECHNICAL_APPENDIX_REQUIRED";
    return { code, field };
  }
  if (field === "design_review") return { code: "DESIGN_REVIEW_REQUIRED", field };
  if (["scope", "documentation", "quality", "e2e"].includes(field)) return { code: "TEXT_REQUIRED", field };
  return { code: "RESULT_FIELD_INVALID", field };
}

function normalizeAndValidateResult(input, options = {}) {
  const validationOptions = validationOptionsFrom(options);
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    return { ok: false, error: { code: "RESULT_ROOT_INVALID", field: "$" } };
  }

  let candidate = input;
  const profile = input.review_profile === undefined ? "technical" : input.review_profile;
  if (profile === "technical" && input.design_review === null) {
    candidate = { ...input };
    delete candidate.design_review;
  }

  const schema = validationOptions.deadlineVerdictEnabled
    ? validationOptions.deterministicVerdictEnabled
      ? standaloneDeterministicVerdictResultSchema
      : standaloneDeadlineVerdictResultSchema
    : validationOptions.deterministicVerdictEnabled
      ? standaloneDeterministicVerdictResultSchema
    : validationOptions.ciAssessmentEnabled
      ? standaloneCiAssessmentResultSchema
      : standaloneResultSchema;
  const parsed = schema.safeParse(candidate);
  if (!parsed.success) {
    const issue = parsed.error.issues[0];
    return { ok: false, error: errorForIssue(issue, candidate) };
  }
  return { ok: true, result: candidate };
}

export {
  contractVersion,
  ciAssessmentCapability,
  deadlineVerdictCapability,
  deterministicVerdictCapability,
  createToolArgs,
  normalizeAndValidateResult,
};
