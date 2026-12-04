"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const esbuildZod = require("zod");
const standaloneContract = require("./review_result_contract.cjs");

const sdkPluginRoot = path.join(__dirname, "sdk-compat", "node_modules", "@opencode-ai", "plugin");
const sdkZodPackage = path.join(__dirname, "sdk-compat", "node_modules", "zod", "package.json");
if (!fs.existsSync(sdkZodPackage) || !fs.existsSync(sdkPluginRoot)) {
  throw new Error("install the SDK compatibility fixture with npm ci --prefix sdk-compat");
}

const fixture = (name) => JSON.parse(fs.readFileSync(path.join(__dirname, "..", "evals", "design-comment", `${name}.json`), "utf8"));
const clone = (value) => JSON.parse(JSON.stringify(value));
const sdkZodVersion = JSON.parse(fs.readFileSync(sdkZodPackage, "utf8")).version;
const standaloneZodVersion = JSON.parse(fs.readFileSync(require.resolve("zod/package.json"), "utf8")).version;

async function main() {
  assert.equal(sdkZodVersion, "4.1.8");
  assert.equal(standaloneZodVersion, "4.6.7");

  const { tool } = await import(pathToFileURL(path.join(sdkPluginRoot, "dist", "tool.js")).href);
  const sdkZod = tool.schema;
  const { createToolArgs } = standaloneContract;
  const sdkShape = sdkZod.object(createToolArgs(sdkZod));
  const standaloneShape = esbuildZod.object(createToolArgs(esbuildZod));
  assert.equal(Object.hasOwn(sdkShape.shape, "ci_assessment"), false, "legacy tool schema omits CI assessment");
  const ciAssessmentShape = sdkZod.object(createToolArgs(sdkZod, { ciAssessmentEnabled: true }));
  assert.equal(Object.hasOwn(ciAssessmentShape.shape, "ci_assessment"), true, "opt-in tool schema requires CI assessment");
  const deadlineVerdictShape = sdkZod.object(createToolArgs(sdkZod, {
    ciAssessmentEnabled: true,
    deadlineVerdictEnabled: true,
  }));
  assert.equal(Object.hasOwn(deadlineVerdictShape.shape, "ci_assessment"), true, "deadline mode reuses CI assessment shape");
  const deadlineSchema = sdkZod.toJSONSchema(deadlineVerdictShape);
  assert.match(
    deadlineSchema.properties.ci_assessment.properties.remaining_checks.description,
    /must list every unreviewed scope as non-blocking/,
  );
  assert.match(deadlineSchema.properties.red_lines.description, /include confirmed findings only/i);
  assert.doesNotMatch(sdkZod.toJSONSchema(ciAssessmentShape).properties.red_lines.description, /P0 uncertain candidates/);
  assert.throws(
    () => createToolArgs(sdkZod, { deadlineVerdictEnabled: true }),
    /deadlineVerdictEnabled requires ciAssessmentEnabled=true/,
  );
  const deterministicVerdictShape = sdkZod.object(createToolArgs(sdkZod, {
    ciAssessmentEnabled: true,
    deterministicVerdictEnabled: true,
  }));
  assert.equal(Object.hasOwn(deterministicVerdictShape.shape, "ci_assessment"), true);
  const deterministicSchema = sdkZod.toJSONSchema(deterministicVerdictShape);
  assert.match(
    deterministicSchema.properties.ci_assessment.properties.remaining_checks.description,
    /at any review stage/,
  );
  assert.match(deterministicSchema.properties.incomplete_reasons.description, /retains these coverage gaps at any review stage/);
  assert.match(deterministicSchema.properties.score.description, /partial conditional CI pass must use N\/A/);
  assert.deepEqual(
    Object.keys(deterministicSchema.properties.ci_assessment.properties.remaining_checks.items.properties).sort(),
    ["basis", "blocking", "changed_path", "clearance_condition", "description", "fixed_evidence", "required_by", "stage", "unresolved_question"].sort(),
  );
  assert.throws(
    () => createToolArgs(sdkZod, { deterministicVerdictEnabled: true }),
    /deterministicVerdictEnabled requires ciAssessmentEnabled=true/,
  );
  const ciAssessmentJsonSchema = sdkZod.toJSONSchema(ciAssessmentShape);
  const remainingCheckProperties = ciAssessmentJsonSchema.properties.ci_assessment.properties.remaining_checks.items.properties;
  assert.match(remainingCheckProperties.description.description, /pending verification and concrete clearance condition/);
  assert.match(remainingCheckProperties.basis.description, /why the work is required/);
  assert.throws(() => createToolArgs(sdkZod, { ciAssessmentEnabled: "true" }), /ciAssessmentEnabled must be an explicit boolean/);
  const sdkJsonSchema = sdkZod.toJSONSchema(sdkShape);
  const descriptionChecks = [
    sdkJsonSchema.properties.score.description,
    sdkJsonSchema.properties.review_profile.description,
  ];
  for (const description of descriptionChecks) {
    assert.match(description, /technical: N\/A or a 0-10 score/);
    assert.match(description, /design and mixed: N\/A only; numeric code scores are invalid/);
  }
  const technical = fixture("technical");
  const design = fixture("design-candidate");
  const completeAssessment = {
    required_review_complete: true,
    reviewed_scope: ["src/handler.go", "authorization and error handling"],
    remaining_checks: [{
      description: "Run the full integration suite in the downstream project.",
      blocking: false,
      basis: "The reviewed change is isolated, and downstream integration execution remains a separate pipeline gate.",
    }],
  };
  const completePassAssessment = { ...completeAssessment, remaining_checks: [] };
  const incompleteAssessment = {
    required_review_complete: false,
    reviewed_scope: ["src/handler.go"],
    remaining_checks: [{
      description: "Read the authorization helper and its call sites.",
      blocking: true,
      basis: "The changed access path cannot be confirmed until the required helper and callers are read.",
    }],
  };
  const partialAssessment = {
    required_review_complete: false,
    reviewed_scope: ["src/handler.go"],
    remaining_checks: [{
      description: "Read the remaining changed config entry and confirm its default before treating the review as complete.",
      blocking: false,
      basis: "This is an unreviewed coverage item; no concrete harmful behavior or required blocking prerequisite has been established.",
    }],
  };
  const finding = {
    dimension: "content",
    path: "leaflet.pdf",
    location: "page 1",
    actual: "Current label",
    expected: "Required label",
    source: "Brief revision 2",
    severity: "P2",
    blocking: false,
    impact: "The label is unclear.",
    fix: "Use the required label.",
    human_action: "none",
  };
  const setEvidence = (result, value) => {
    result.design_review.dimensions.requirements.evidence = value;
    return result;
  };
  const cases = [
    { name: "technical default profile", input: technical, structural: true, full: true },
    { name: "explicit technical profile", input: { ...technical, review_profile: "technical" }, structural: true, full: true },
    { name: "technical null design normalization", input: { ...technical, design_review: null }, structural: true, full: true, normalizedField: "design_review" },
    { name: "technical empty design object rejection", input: { ...technical, design_review: {} }, structural: false, full: false },
    { name: "design null rejected by full contract", input: { ...clone(design), design_review: null }, structural: true, full: false, expectedDifference: "full-contract" },
    { name: "mixed null rejected by full contract", input: { ...clone(design), review_profile: "mixed", design_review: null }, structural: true, full: false, expectedDifference: "full-contract" },
    { name: "design N/A score accepted", input: design, structural: true, full: true },
    { name: "mixed N/A score accepted", input: { ...clone(design), review_profile: "mixed", design_review: { ...design.design_review, technical_appendix: "Verified technical review." } }, structural: true, full: true },
    { name: "design numeric score passes SDK structure but fails full contract", input: { ...clone(design), score: 8.5 }, structural: true, full: false, expectedDifference: "full-contract", expectedErrorCode: "DESIGN_SCORE_INVALID" },
    { name: "mixed numeric score passes SDK structure but fails full contract", input: { ...clone(design), review_profile: "mixed", score: 8.5, design_review: { ...design.design_review, technical_appendix: "Verified technical review." } }, structural: true, full: false, expectedDifference: "full-contract", expectedErrorCode: "DESIGN_SCORE_INVALID" },
    { name: "mixed appendix at UTF-16 limit", input: { ...clone(design), review_profile: "mixed", design_review: { ...design.design_review, technical_appendix: "😀".repeat(8000) } }, structural: true, full: true },
    { name: "mixed appendix beyond UTF-16 limit", input: { ...clone(design), review_profile: "mixed", design_review: { ...design.design_review, technical_appendix: "😀".repeat(8001) } }, structural: false, full: false },
    { name: "numeric score lower boundary", input: { ...technical, score: 0.1 }, structural: true, full: true },
    { name: "numeric score upper boundary", input: { ...technical, score: 10.0 }, structural: true, full: true },
    { name: "numeric score precision rejection", input: { ...technical, score: 8.25 }, structural: false, full: false },
    { name: "Unicode string at UTF-16 limit", input: setEvidence(clone(design), ["😀".repeat(8000)]), structural: true, full: true },
    { name: "Unicode string beyond UTF-16 limit", input: setEvidence(clone(design), ["😀".repeat(8001)]), structural: false, full: false },
    { name: "evidence array at maximum", input: setEvidence(clone(design), Array(30).fill("located evidence")), structural: true, full: true },
    { name: "evidence array beyond maximum", input: setEvidence(clone(design), Array(31).fill("located evidence")), structural: false, full: false },
    { name: "findings array at maximum", input: { ...clone(design), design_review: { ...design.design_review, findings: Array(100).fill(finding) } }, structural: true, full: true },
    { name: "findings array beyond maximum", input: { ...clone(design), design_review: { ...design.design_review, findings: Array(101).fill(finding) } }, structural: false, full: false },
    { name: "unbounded red_lines array", input: { ...technical, conclusion: "不通过", should_pass: false, red_lines: Array(128).fill("blocking finding") }, structural: true, full: true },
    { name: "unbounded suggestions array", input: { ...technical, suggestions: Array(128).fill("suggestion") }, structural: true, full: true },
    { name: "unbounded incomplete_reasons array", input: { ...technical, conclusion: "审查未完成", score: "N/A", should_pass: false, incomplete_reasons: Array(128).fill("specific reason") }, structural: true, full: true },
    { name: "unknown nested design field", input: { ...clone(design), design_review: { ...design.design_review, dimensions: { ...design.design_review.dimensions, requirements: { ...design.design_review.dimensions.requirements, extension: true } } } }, structural: true, full: true },
    { name: "unknown top-level field preservation", input: { ...technical, extension: { keep: true } }, structural: true, full: true, unknownTopLevel: true },
    { name: "unsupported profile rejection", input: { ...technical, review_profile: "skip" }, structural: false, full: false },
    { name: "cross-field verdict mismatch", input: { ...technical, should_pass: false }, structural: true, full: false, expectedDifference: "full-contract" },
  ];

  for (const testCase of cases) {
    const sdk = sdkShape.safeParse(testCase.input);
    const standalone = standaloneShape.safeParse(testCase.input);
    assert.equal(sdk.success, testCase.structural, `SDK structural result: ${testCase.name}`);
    assert.equal(standalone.success, testCase.structural, `standalone structural result: ${testCase.name}`);

    const full = standaloneContract.normalizeAndValidateResult(testCase.input);
    assert.equal(full.ok, testCase.full, `full contract result: ${testCase.name}`);
    if (testCase.expectedErrorCode) {
      assert.equal(full.error.code, testCase.expectedErrorCode, `full contract error: ${testCase.name}`);
    }
    if (testCase.expectedDifference === "full-contract") {
      assert.equal(sdk.success, true, `${testCase.name} is accepted by structural SDK validation`);
      assert.equal(full.ok, false, `${testCase.name} is rejected by full cross-field validation`);
    }
    if (testCase.normalizedField) {
      assert.equal(full.ok, true);
      assert.equal(Object.hasOwn(full.result, testCase.normalizedField), false, `${testCase.name} removes normalized null`);
    }
    if (testCase.unknownTopLevel) {
      assert.equal(Object.hasOwn(sdk.data, "extension"), false, "SDK object parsing strips unknown root fields");
      assert.deepEqual(full.result.extension, { keep: true }, "full contract normalization preserves unknown root fields");
    }
  }

  const ciCases = [
    {
      name: "complete CI pass with no remaining checks",
      input: { ...technical, ci_assessment: completePassAssessment },
      structural: true,
      full: true,
    },
    {
      name: "existing conditional conclusion remains valid with complete CI assessment",
      input: { ...technical, conclusion: "有条件通过", score: "7/10", ci_assessment: completeAssessment },
      structural: true,
      full: true,
    },
    {
      name: "passing result with a non-blocking remaining check requires conditional conclusion",
      input: { ...technical, ci_assessment: completeAssessment },
      structural: true,
      full: false,
      expectedErrorCode: "CI_ASSESSMENT_CONDITIONAL_REQUIRED",
    },
    {
      name: "rejected complete review may retain non-blocking follow-up checks",
      input: {
        ...technical,
        conclusion: "不通过",
        score: "4/10",
        should_pass: false,
        red_lines: ["Confirmed blocking security issue."],
        ci_assessment: completeAssessment,
      },
      structural: true,
      full: true,
    },
    {
      name: "rejected complete review cannot claim completion with blocking remaining work",
      input: {
        ...technical,
        conclusion: "不通过",
        score: "4/10",
        should_pass: false,
        red_lines: ["Confirmed blocking security issue."],
        ci_assessment: {
          ...completeAssessment,
          remaining_checks: [{ ...completeAssessment.remaining_checks[0], blocking: true }],
        },
      },
      structural: true,
      full: false,
      expectedErrorCode: "CI_ASSESSMENT_BLOCKING_CHECK",
    },
    {
      name: "missing CI assessment is rejected only when explicitly enabled",
      input: technical,
      structural: false,
      full: false,
      expectedErrorCode: "CI_ASSESSMENT_REQUIRED",
    },
    {
      name: "conditional conclusion cannot retain a blocking remaining check",
      input: {
        ...technical,
        conclusion: "有条件通过",
        score: "7/10",
        ci_assessment: {
          ...completeAssessment,
          remaining_checks: [{ ...completeAssessment.remaining_checks[0], blocking: true }],
        },
      },
      structural: true,
      full: false,
      expectedErrorCode: "CI_ASSESSMENT_BLOCKING_CHECK",
    },
    {
      name: "unread required source remains incomplete under CI assessment",
      input: {
        ...technical,
        conclusion: "审查未完成",
        score: "N/A",
        should_pass: false,
        incomplete_reasons: ["Authorization helper and direct callers remain unread."],
        ci_assessment: incompleteAssessment,
      },
      structural: true,
      full: true,
    },
    {
      name: "incomplete CI assessment requires an incomplete conclusion",
      input: {
        ...technical,
        ci_assessment: incompleteAssessment,
      },
      structural: true,
      full: false,
      expectedErrorCode: "CI_ASSESSMENT_COMPLETION_MISMATCH",
    },
    {
      name: "incomplete CI review requires specific incomplete reasons",
      input: {
        ...technical,
        conclusion: "审查未完成",
        score: "N/A",
        should_pass: false,
        incomplete_reasons: [],
        ci_assessment: incompleteAssessment,
      },
      structural: true,
      full: false,
      expectedErrorCode: "CI_ASSESSMENT_INCOMPLETE_REASONS_REQUIRED",
    },
    {
      name: "complete CI assessment requires a reviewed scope",
      input: { ...technical, ci_assessment: { ...completeAssessment, reviewed_scope: [] } },
      structural: true,
      full: false,
      expectedErrorCode: "CI_ASSESSMENT_REVIEWED_SCOPE_REQUIRED",
    },
    {
      name: "concise Chinese basis is accepted when it explains the independent gate",
      input: {
        ...technical,
        conclusion: "有条件通过",
        score: "7/10",
        ci_assessment: {
          ...completeAssessment,
          remaining_checks: [{
            description: "运行下游集成测试。",
            blocking: false,
            basis: "独立下游 CI 门禁",
          }],
        },
      },
      structural: true,
      full: true,
    },
  ];

  for (const testCase of ciCases) {
    const sdk = ciAssessmentShape.safeParse(testCase.input);
    assert.equal(sdk.success, testCase.structural, `CI SDK structural result: ${testCase.name}`);
    const legacy = standaloneContract.normalizeAndValidateResult(testCase.input);
    if (testCase.name === "missing CI assessment is rejected only when explicitly enabled") {
      assert.equal(legacy.ok, true, "omitted option keeps legacy validation behavior");
    }
    const full = standaloneContract.normalizeAndValidateResult(testCase.input, { ciAssessmentEnabled: true });
    assert.equal(full.ok, testCase.full, `CI full contract result: ${testCase.name}`);
    if (testCase.expectedErrorCode) {
      assert.equal(full.error.code, testCase.expectedErrorCode, `CI full contract error: ${testCase.name}`);
    }
  }

  const deadlineOptions = { ciAssessmentEnabled: true, deadlineVerdictEnabled: true };
  const deterministicOptions = { ciAssessmentEnabled: true, deterministicVerdictEnabled: true };
  const partialPass = {
    ...technical,
    conclusion: "有条件通过",
    score: "N/A",
    should_pass: true,
    incomplete_reasons: ["The remaining changed configuration entry was not reviewed before the trusted review cutoff."],
    ci_assessment: partialAssessment,
  };

  const partialDesignResult = (profile, status) => {
    const designReview = clone(design.design_review);
    designReview.dimensions.visual = {
      ...designReview.dimensions.visual,
      status,
      evidence: status === "PASS" ? designReview.dimensions.visual.evidence : [],
      summary: "Visual verification remains incomplete at the trusted deadline.",
    };
    if (profile === "mixed") {
      designReview.technical_appendix = "The reviewed technical behavior remains separately documented.";
    }
    return {
      ...clone(design),
      conclusion: "有条件通过",
      score: "N/A",
      should_pass: true,
      incomplete_reasons: ["The required visual dimension remains unverified at the trusted review cutoff."],
      review_profile: profile,
      design_review: designReview,
      ci_assessment: partialAssessment,
    };
  };

  for (const profile of ["design", "mixed"]) {
    for (const status of ["NOT_CHECKED", "NEEDS_HUMAN"]) {
      const input = partialDesignResult(profile, status);
      assert.equal(standaloneContract.normalizeAndValidateResult(input, deadlineOptions).ok, true,
        `deadline partial ${profile} result accepts required ${status} coverage`);
      assert.equal(standaloneContract.normalizeAndValidateResult(input, { ciAssessmentEnabled: true }).ok, false,
        `legacy CI mode rejects required ${status} coverage in a passing ${profile} result`);
      assert.equal(standaloneContract.normalizeAndValidateResult(input).ok, false,
        `legacy mode rejects required ${status} coverage in a passing ${profile} result`);
    }
  }

  for (const profile of ["design", "mixed"]) {
    const requiredFailure = partialDesignResult(profile, "FAIL");
    requiredFailure.design_review.dimensions.visual.evidence = ["Visual mismatch at page 2."];
    const failureResult = standaloneContract.normalizeAndValidateResult(requiredFailure, deadlineOptions);
    assert.equal(failureResult.ok, false, `deadline partial ${profile} result rejects required FAIL`);
    assert.equal(failureResult.error.code, "REQUIRED_DESIGN_FAILURE_FORBIDS_PASS");

    const blockingFinding = partialDesignResult(profile, "PASS");
    blockingFinding.design_review.findings = [{
      dimension: "visual",
      path: "leaflet.pdf",
      location: "page 2",
      actual: "Required warning is absent.",
      expected: "Warning appears next to the setup step.",
      source: "Approved brief revision 3",
      severity: "P1",
      blocking: true,
      impact: "Users may miss a required safety warning.",
      fix: "Restore the warning in the exported layout.",
      human_action: "none",
    }];
    const blockingResult = standaloneContract.normalizeAndValidateResult(blockingFinding, deadlineOptions);
    assert.equal(blockingResult.ok, false, `deadline partial ${profile} result rejects a blocking finding`);
    assert.equal(blockingResult.error.code, "BLOCKING_DESIGN_FINDING_REQUIRES_REJECTION");
  }

  assert.equal(standaloneContract.normalizeAndValidateResult(partialPass, { ciAssessmentEnabled: true }).ok, false,
    "old CI assessment mode keeps rejecting incomplete passing results");
  assert.equal(standaloneContract.normalizeAndValidateResult(partialPass, deadlineOptions).ok, true,
    "deadline mode accepts the canonical partial conditional result");
  assert.equal(standaloneContract.normalizeAndValidateResult(partialPass, deterministicOptions).ok, true,
    "deterministic verdict mode accepts a truthful partial conditional result before or after cutoff");
  assert.equal(standaloneContract.normalizeAndValidateResult(partialPass).ok, false,
    "local default keeps the legacy result schema");
  assert.equal(standaloneContract.normalizeAndValidateResult(partialPass, { ciAssessmentEnabled: true }).ok, false,
    "legacy CI assessment remains unchanged without the deterministic capability");

  const unconfirmedP0Candidate = {
    ...partialPass,
    ci_assessment: {
      ...partialAssessment,
      remaining_checks: [{
        description: "P0 uncertain candidate: the remaining branch has not been reviewed.",
        blocking: false,
        basis: "Fixed evidence does not establish a direct impact on this change or a required blocking prerequisite.",
      }],
    },
  };
  assert.equal(standaloneContract.normalizeAndValidateResult(unconfirmedP0Candidate, deadlineOptions).ok, true,
    "an unconfirmed P0 candidate without a concrete direct-impact basis remains a non-blocking disclosure");
  assert.equal(standaloneContract.normalizeAndValidateResult(unconfirmedP0Candidate, deterministicOptions).ok, true,
    "an unconfirmed candidate remains non-blocking under the new capability");

  const blockerProof = {
    changed_path: "src/handler.go",
    unresolved_question: "Can the changed handler return another tenant's record when tenant_id is empty?",
    required_by: "Tenant isolation requirement in docs/security/tenant-boundary.md §3.",
    fixed_evidence: "base 1234567:src/handler.go:41 and head 89abcde:src/handler.go:44 now pass the request tenant into lookup without validation.",
    clearance_condition: "Read the fixed tenant resolver and confirm empty tenant IDs are rejected before lookup.",
    stage: "source_semantics",
  };
  const deterministicBlocking = {
    ...partialPass,
    conclusion: "审查未完成",
    should_pass: false,
    ci_assessment: {
      ...incompleteAssessment,
      remaining_checks: [{
        description: "Verify the changed handler's tenant resolution and clear the gap only after empty tenant IDs are rejected.",
        blocking: true,
        basis: "The fixed changed path reaches a tenant-scoped lookup, but the required tenant boundary is not established.",
        ...blockerProof,
      }],
    },
  };
  assert.equal(standaloneContract.normalizeAndValidateResult(deterministicBlocking, deterministicOptions).ok, true,
    "a deterministic blocker with fixed causal and clearance evidence remains blocking");

  const rejectedDeadlineCases = [
    {
      name: "red line cannot pass",
      input: { ...partialPass, red_lines: ["Confirmed authorization bypass in the changed handler."] },
      error: "RED_LINES_FORBID_PASS",
    },
    {
      name: "deterministic blocking remaining check cannot pass",
      input: {
        ...partialPass,
        ci_assessment: {
          ...partialAssessment,
          remaining_checks: [{ ...partialAssessment.remaining_checks[0], blocking: true }],
        },
      },
      error: "CI_ASSESSMENT_BLOCKING_CHECK",
    },
    {
      name: "concrete P0 impact and clearance check cannot pass",
      input: {
        ...partialPass,
        ci_assessment: {
          ...partialAssessment,
          remaining_checks: [{
            description: "Changed authorize() now accepts an empty tenant ID; read the fixed caller path and confirm the access is tenant-scoped before clearing this risk.",
            blocking: true,
            basis: "The changed authorization path may expose cross-tenant records; verify the fixed caller implementation against the access-control requirement.",
          }],
        },
      },
      error: "CI_ASSESSMENT_BLOCKING_CHECK",
    },
    {
      name: "empty actual reviewed scope cannot pass",
      input: { ...partialPass, ci_assessment: { ...partialAssessment, reviewed_scope: [] } },
      error: "CI_ASSESSMENT_REVIEWED_SCOPE_REQUIRED",
    },
    {
      name: "empty remaining checks cannot hide partial coverage",
      input: { ...partialPass, ci_assessment: { ...partialAssessment, remaining_checks: [] } },
      error: "DEADLINE_PARTIAL_CHECKS_REQUIRED",
    },
    {
      name: "partial conditional result cannot report a full score",
      input: { ...partialPass, score: "8/10" },
      error: "DEADLINE_PARTIAL_SCORE_REQUIRED",
    },
    {
      name: "partial result keeps a specific incomplete reason",
      input: { ...partialPass, incomplete_reasons: [] },
      error: "CI_ASSESSMENT_INCOMPLETE_REASONS_REQUIRED",
    },
  ];
  for (const testCase of rejectedDeadlineCases) {
    const result = standaloneContract.normalizeAndValidateResult(testCase.input, deadlineOptions);
    assert.equal(result.ok, false, `deadline result must reject: ${testCase.name}`);
    assert.equal(result.error.code, testCase.error, `deadline result error: ${testCase.name}`);
  }

  const deterministicCases = [
    {
      name: "blocker flag without structured proof is rejected",
      input: deterministicBlocking,
      mutate: (input) => { delete input.ci_assessment.remaining_checks[0].fixed_evidence; },
      error: "DETERMINISTIC_BLOCKER_PROOF_REQUIRED",
    },
    {
      name: "partial conditional cannot hide a proven blocker",
      input: { ...partialPass, ci_assessment: deterministicBlocking.ci_assessment },
      error: "CI_ASSESSMENT_BLOCKING_CHECK",
    },
    {
      name: "ordinary incomplete coverage must use a conditional result",
      input: {
        ...partialPass,
        conclusion: "审查未完成",
        should_pass: false,
      },
      error: "DETERMINISTIC_NONBLOCKING_INCOMPLETE",
    },
    {
      name: "partial confirmed red line rejects without losing incomplete coverage",
      input: {
        ...partialPass,
        conclusion: "不通过",
        should_pass: false,
        red_lines: ["Confirmed tenant isolation bypass in src/handler.go:44."],
      },
      expected: true,
    },
    {
      name: "partial rejection keeps N/A score",
      input: {
        ...partialPass,
        conclusion: "不通过",
        score: "7/10",
        should_pass: false,
        red_lines: ["Confirmed tenant isolation bypass in src/handler.go:44."],
      },
      error: "DETERMINISTIC_PARTIAL_SCORE_REQUIRED",
    },
  ];
  for (const testCase of deterministicCases) {
    const input = clone(testCase.input);
    if (testCase.mutate) testCase.mutate(input);
    const result = standaloneContract.normalizeAndValidateResult(input, deterministicOptions);
    assert.equal(result.ok, testCase.expected === true, `deterministic verdict result: ${testCase.name}`);
    if (testCase.error) assert.equal(result.error.code, testCase.error, `deterministic verdict error: ${testCase.name}`);
    if (testCase.expected) {
      assert.equal(result.result.ci_assessment.required_review_complete, false);
      assert.notEqual(result.result.red_lines.length, 0);
      assert.equal(result.result.should_pass, false);
    }
  }

  const combinedVerdictOptions = { ...deadlineOptions, deterministicVerdictEnabled: true };
  const combinedUnprovedBlocker = clone(deterministicBlocking);
  delete combinedUnprovedBlocker.ci_assessment.remaining_checks[0].fixed_evidence;
  const combinedVerdict = standaloneContract.normalizeAndValidateResult(combinedUnprovedBlocker, combinedVerdictOptions);
  assert.equal(combinedVerdict.ok, false, "legacy deadline option cannot bypass deterministic blocker proof");
  assert.equal(combinedVerdict.error.code, "DETERMINISTIC_BLOCKER_PROOF_REQUIRED");

  for (const profile of ["design", "mixed"]) {
    const partial = partialDesignResult(profile, "NOT_CHECKED");
    assert.equal(standaloneContract.normalizeAndValidateResult(partial, deterministicOptions).ok, true,
      `deterministic mode accepts truthful partial ${profile} coverage before cutoff`);
    const nonBlockingP0Finding = partialDesignResult(profile, "PASS");
    nonBlockingP0Finding.design_review.findings = [{ ...finding, severity: "P0", blocking: false }];
    const rejectedP0 = standaloneContract.normalizeAndValidateResult(nonBlockingP0Finding, deterministicOptions);
    assert.equal(rejectedP0.ok, false, `a P0 ${profile} finding cannot be marked non-blocking without confidence semantics`);
    assert.equal(rejectedP0.error.code, "P0_DESIGN_FINDING_MUST_BLOCK");
  }

  assert.equal(standaloneContract.ciAssessmentCapability, "ci-review-assessment/v1");
  assert.equal(standaloneContract.deadlineVerdictCapability, "deadline-review-verdict/v1");
  assert.equal(standaloneContract.deterministicVerdictCapability, "deterministic-review-verdict/v1");
  assert.throws(
    () => standaloneContract.normalizeAndValidateResult(technical, { ciAssessmentEnabled: "true" }),
    /ciAssessmentEnabled must be an explicit boolean/,
  );
  assert.throws(
    () => standaloneContract.normalizeAndValidateResult(technical, { deadlineVerdictEnabled: "true" }),
    /deadlineVerdictEnabled must be an explicit boolean/,
  );
  assert.throws(
    () => standaloneContract.normalizeAndValidateResult(technical, { deterministicVerdictEnabled: "true" }),
    /deterministicVerdictEnabled must be an explicit boolean/,
  );

  console.log(`review_result_contract_parity=passed sdk_zod=${sdkZodVersion} standalone_zod=${standaloneZodVersion} cases=${cases.length + ciCases.length + 4 + rejectedDeadlineCases.length + deterministicCases.length + 1}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
