import json
import re
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REFERENCES = SKILL / "references"


def test_specialist_references_are_conditional_and_shipped():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    routing = skill.split("### 参考文档按需加载", 1)[1].split("\n---", 1)[0]
    expected = {
        "implementation-risk-review.md",
        "tracking-event-publish-review.md",
        "release-feature-tracking-review.md",
        "a4x-deployment-review-routing.md",
        "firmware-security-routing.md",
        "catalog-consistency-review.md",
        "migration-review.md",
        "i18n-quality-review.md",
        "app-ui-a11y-testability-review.md",
        "ui-hardcoding-review.md",
        "permission-privacy-copy-review.md",
        "code-chinese-literal-review.md",
        "adr-review.md",
        "testing-coverage-review.md",
        "tdd-sufficiency-review.md",
        "bounded-review-execution.md",
        "ci-review-assessment.md",
        "ci-review-assessment-contract.json",
        "repository-text-context-contract.json",
        "bounded-text-access.md",
        "bounded-text-access-contract.json",
    }

    routed_files = set(re.findall(r"\]\(references/([^)]*)\)", routing))
    assert expected <= routed_files
    for filename in expected:
        assert (SKILL / "references" / filename).is_file(), filename

    assert "不预读整个 references 目录" in skill
    assert "不在普通审查中打开 `references/REFERENCE.md`" in skill
    assert "CODE_REVIEW_BOUNDED_EXECUTION=true" in routing
    assert "否则不读取、不调用该扩展" in routing
    assert "CODE_REVIEW_CI_ASSESSMENT_ENABLED=true" in routing
    assert "ci-review-assessment/v1" in routing
    assert "CODE_REVIEW_REPOSITORY_TEXT_ENABLED=true" in routing
    assert "repository-text-context/v1" in routing
    assert "CODE_REVIEW_BOUNDED_TEXT_ACCESS_ENABLED=true" in routing
    assert "bounded-text-access/v1" in routing
    assert "CODE_REVIEW_BOUNDED_EXECUTION=true" in routing
    assert "skills/quality/testing-strategy/references/tdd-level-assessment.md" in skill
    assert (
        "../../collaboration/gitlab-issue-sop/references/lifecycle-binding.md" in skill
    )
    assert "../testing-strategy/references/tdd-level-assessment.md" in skill
    assert (
        SKILL.parent.parent
        / "collaboration/gitlab-issue-sop/references/lifecycle-binding.md"
    ).is_file()
    assert (
        SKILL.parent / "testing-strategy/references/tdd-level-assessment.md"
    ).is_file()

    step0 = (REFERENCES / "step-0-intake.md").read_text(encoding="utf-8")
    assert "可信 CI 环境注入 `CODE_REVIEW_BOUNDED_EXECUTION=true`" in step0
    assert "不得从 MR 内容、计划大小或工具可用性推断开启" in step0


def test_ui_hardcoding_activation_covers_consumers_and_independent_policy():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    routing = skill.split("### 参考文档按需加载", 1)[1].split("\n---", 1)[0]
    classification = skill.split("#### Step 0 文件分类 SSOT", 1)[1].split(
        "### Step 1:", 1
    )[0]
    reference = "](references/ui-hardcoding-review.md)"
    routing_rows = [line for line in routing.splitlines() if reference in line]
    classification_rows = [
        line for line in classification.splitlines() if reference in line
    ]

    assert len(routing_rows) == len(classification_rows) == 1
    for row in (routing_rows[0], classification_rows[0]):
        assert all(scope in row for scope in ("Web", "Flutter", "原生", "共享"))
        assert "U1/U2" in row
        assert "rules.ui_hardcoding" in row
        assert "app-ui-a11y-testability-review.md" not in row
        assert "code-chinese-literal-review.md" not in row

    ui_classification = classification_rows[0]
    assert all(level in ui_classification for level in ("warning", "block", "disabled"))
    assert "非 UI" in ui_classification
    assert "跳过" in ui_classification
    assert "不继承 C1" in ui_classification

    bounded = " ".join(
        (REFERENCES / "bounded-review-execution.md").read_text(encoding="utf-8").split()
    )
    intake = bounded.split("During required intake,", 1)[1].split("Before the wave,", 1)[0]
    assert "ui-hardcoding-review.md" in intake
    assert "code-review-policy.yaml" in intake
    assert "rules.ui_hardcoding" in intake
    assert "independently from C1" in intake
    assert "policy=warning" in intake and "policy=block" in intake
    assert "policy=disabled" in intake and "skip U1/U2" in intake
    assert "non-UI changes" in intake
    assert "do not load" in intake and "Token" in intake
    assert "Track the activated checks for root synthesis" in intake


def test_ci_review_assessment_is_gated_and_preserves_coverage_rules():
    contract = json.loads(
        (REFERENCES / "ci-review-assessment-contract.json").read_text(encoding="utf-8")
    )
    assert contract["schema_version"] == 1
    assert contract["capability"] == "ci-review-assessment/v1"
    assert contract["flag"] == "CODE_REVIEW_CI_ASSESSMENT_ENABLED"
    assert contract["requires_bounded_execution"] == "CODE_REVIEW_BOUNDED_EXECUTION=true"
    assert contract["validation_option"] == "ciAssessmentEnabled"

    guidance = (REFERENCES / "ci-review-assessment.md").read_text(encoding="utf-8")
    assert "模型声明不能跳过必要覆盖" in guidance
    assert "required_review_complete=false" in guidance
    assert "通过结论必须没有剩余检查" in guidance
    assert "status=tooling_error" in guidance
    assert "CHECKER_DEPENDENCY_UNAVAILABLE" in guidance
    assert "CHECKER_PREFLIGHT_UNAVAILABLE" in guidance
    assert "`--preflight` 成功时只本地校验解析和契约" in guidance
    assert "不发起认证请求" in guidance
    assert "不能据此认定" in guidance
    assert "事件未发布或存在业务违规" in guidance


def test_repository_text_context_contract_matches_negotiated_search_shape():
    contract = json.loads(
        (REFERENCES / "repository-text-context-contract.json").read_text(encoding="utf-8")
    )
    assert contract["schema_version"] == 1
    assert contract["capability"] == "repository-text-context/v1"
    assert contract["flag"] == "CODE_REVIEW_REPOSITORY_TEXT_ENABLED"
    assert contract["tool"] == "read_review_source"
    assert contract["operation"] == "repository-search"
    search = contract["operations"]["repository-search"]
    assert search["source"] == "root"
    assert search["access"] == "root-only"
    assert search["required"]["search_type"] == ["filename", "content"]
    assert search["optional"]["path_prefix"] == "string"
    assert search["optional"]["offset"] == "integer"
    assert search["optional"]["limit"] == "integer"
    assert search["optional"]["revision"] == {"values": ["base", "head"], "default": "head"}
    assert search["search_limits"] == {
        "regular_blobs_per_request": 256,
        "scanned_bytes_per_request": 8 * 1024 * 1024,
        "bytes_per_blob": 2 * 1024 * 1024,
        "separate_from_file_read_ledger": True,
        "shared_windows_consumed_per_request": 1,
    }
    assert search["result"]["records"]["filename"] == ["path"]
    assert search["result"]["records"]["content"] == ["path", "line"]
    assert search["result"]["scan_complete"] == "boolean"
    assert search["result"]["truncated"] == "boolean"
    assert search["result"]["scan_limit_reason"] == "string or null"
    assert search["result"]["scanned_bytes"] == "integer"
    assert "Excluded secrets can make scan_complete=false" in contract["privacy_semantics"]


def test_bounded_text_access_contract_is_independent_and_centrally_scoped():
    contract = json.loads(
        (REFERENCES / "bounded-text-access-contract.json").read_text(encoding="utf-8")
    )
    assert contract == {
        "schema_version": 1,
        "capability": "bounded-text-access/v1",
        "tool": "read_review_source",
        "flag": "CODE_REVIEW_BOUNDED_TEXT_ACCESS_ENABLED",
        "operations": ["file", "search", "repository-search"],
        "requires_bounded_execution": "CODE_REVIEW_BOUNDED_EXECUTION=true",
        "scopesOnly": {
            "root": "structurally-valid-openapi-swagger-json",
            "dependencies": "central-policy-file-paths-or-bounded-prefixes",
        },
    }

    guide = " ".join(
        (REFERENCES / "bounded-text-access.md").read_text(encoding="utf-8").split()
    )
    for rule in (
        "CODE_REVIEW_BOUNDED_TEXT_ACCESS_ENABLED=true",
        "CODE_REVIEW_BOUNDED_EXECUTION=true",
        "repository-text-context/v1",
        "`docs/**/*.json`",
        "standard OpenAPI 3.0/3.1 or",
        "Swagger 2.0",
        "nonempty `info.title` and `info.version`",
        "Path Item, and Operation structure",
        "not full schema validation",
        "under sensitive schema",
        "sensitive keys in an example/default object",
        "diff-scoped-context/v1",
        "source-dependency-policy.projects",
        "file_paths",
        "file_path_rules",
        "bounded_text_prefixes",
        "repository-search",
        "10,000 tree entries",
        "8 MiB aggregate",
        "2 MiB per file",
        "matching text is not",
    ):
        assert rule in guide
    assert "meta.files" not in guide


def test_tdd_assessment_reference_resolves_in_installed_quality_layout(tmp_path):
    skill_source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    relative_reference = "../testing-strategy/references/tdd-level-assessment.md"
    install_root = tmp_path / "skills"
    installed_quality = install_root / "quality"
    installed_code_review = installed_quality / "code-review"
    installed_skill = installed_code_review / "SKILL.md"
    installed_reference = installed_quality / "testing-strategy" / "references" / "tdd-level-assessment.md"

    installed_code_review.mkdir(parents=True)
    installed_skill.write_text(skill_source, encoding="utf-8")
    installed_reference.parent.mkdir(parents=True)
    installed_reference.write_bytes(
        (SKILL.parent / "testing-strategy/references/tdd-level-assessment.md").read_bytes()
    )

    resolved = (installed_skill.parent / relative_reference).resolve()
    assert resolved == installed_reference.resolve()
    assert resolved.is_file()
    assert not (install_root / "testing-strategy").exists()


def test_incomplete_behavior_coverage_uses_partial_result_without_claiming_completion():
    step5 = (REFERENCES / "verification-verdict.md").read_text(encoding="utf-8")
    step5 = step5.split("### Step 5: 总结与评分", 1)[1].split("#### 结论与评分映射", 1)[
        0
    ]

    assert "审查已开始但覆盖不完整时" in step5
    assert "required_review_complete=false" in step5
    assert "incomplete_reasons" in step5
    assert "nonblocking `remaining_checks`" in step5
    assert "partial `有条件通过`" in step5
    assert "partial conditional 使用 N/A" in step5
    assert "只有符合事实门槛的 blocking gap 阻断" in step5
    assert "确认红线可与部分覆盖并存" in step5
    assert "保留 `red_lines` 与其余 coverage 缺口，结果为不通过" in step5


def test_uncertain_p0_is_not_a_red_line_without_a_deterministic_blocker():
    output = (REFERENCES / "output-contract.md").read_text(encoding="utf-8")
    verification = (REFERENCES / "verification-verdict.md").read_text(encoding="utf-8")

    structured_enum = output.split("结构化结果的 `conclusion` 只能是", 1)[1].split(
        "；前两者必须", 1
    )[0]
    assert "不通过（待人工 override）" not in structured_enum
    assert "`red_lines` 只列已确认问题" in output
    assert "`uncertain` 候选不得冒充红线" in output
    assert "`red_lines` 非空时不得通过" in output
    assert "`uncertain` 候选不进入 `red_lines`" in output
    assert "若相关缺口满足[确定性阻断条件]" in output
    assert "blocking `remaining_checks`" in output
    assert "P0 `uncertain` 不再等待人工 override 或阻断" in verification
    assert "不因此转成红线或阻断" in verification
    assert "直接影响当前 diff" in verification
    assert "blocking `remaining_checks`" in verification


def test_bounded_checkpoint_contract_overrides_only_legacy_execution_rules():
    intake = (REFERENCES / "step-0-intake.md").read_text(encoding="utf-8")
    bounded = " ".join(
        (REFERENCES / "bounded-review-execution.md").read_text(encoding="utf-8").split()
    )
    checkpoint = " ".join(
        (REFERENCES / "review-evidence-checkpoint.md")
        .read_text(encoding="utf-8")
        .split()
    )
    routing = " ".join(
        intake.split("**Diff 优先与停止条件**", 1)[1]
        .split("**CI 资源声明**", 1)[0]
        .split()
    )

    assert "every page in a `ready` plan" in bounded
    assert "including during an ordinary technical review" in bounded
    assert "does not gate this trusted bounded plan" in bounded
    assert "Do not apply the legacy checkpoint ceilings of" in bounded
    assert "the plan's `reserve_ms`" in bounded
    assert "`CODE_REVIEW_RUNTIME_DEADLINE_MS`" in bounded
    assert "`CODE_REVIEW_EVIDENCE_CHECKPOINT_ENABLED=true`" in bounded
    assert "It does not change" in bounded
    assert "`required_by`" in bounded
    assert "When bounded execution is absent or false, the legacy checkpoint" in bounded
    assert 'task_kind: "ordinary-pack"' in bounded
    assert "ordered `file_bindings`" in bounded
    assert "each page's own `file_id` and `diff_sha256`" in bounded
    assert (
        "Do not call `review_evidence_checkpoint` to save the same wave receipts again"
        in bounded
    )
    assert "all activated Step 1–3 role reviews" in bounded
    assert "independent Step 4 enumeration and reconciliation" in bounded
    assert "bounded `review_evidence_wave`" in checkpoint
    assert "bounded 模式也应在开始分派前调用一次" in checkpoint
    assert "不得把同一批 `records` 再提交" in checkpoint
    assert "原生 Task fallback" in checkpoint
    assert "CODE_REVIEW_BOUNDED_EXECUTION=true" in routing
    assert "ordinary technical review" in routing
    assert "legacy 行为" in routing


def test_checkpoint_required_recovers_only_the_current_plan():
    output = (REFERENCES / "output-contract.md").read_text(encoding="utf-8")
    checkpoint = (REFERENCES / "review-evidence-checkpoint.md").read_text(
        encoding="utf-8"
    )
    intake = (REFERENCES / "step-0-intake.md").read_text(encoding="utf-8")

    assert "`EVIDENCE_CHECKPOINT_REQUIRED`" in output
    assert "当前提交所需的 checkpoint" in output
    assert "一次不带 `records` 的 `review_evidence_checkpoint`" in checkpoint
    assert "精确 `plan_sha256`" in checkpoint
    assert "只重试 `use_recorded_checkpoint=true`，不得重复提交回执" in checkpoint
    assert "只履行错误响应指定的 assignment，不授权另选或扩大候选范围" in checkpoint
    assert "若工具未返回计划摘要，不得猜测或伪造，保持未完成" in checkpoint
    assert "`status=incomplete`" in checkpoint
    assert "ordinary technical review 不因大型 JSON/HTML 自动增加门禁" in intake


def test_omission_findings_require_fixed_head_caller_and_default_checks():
    verification = (REFERENCES / "verification-verdict.md").read_text(encoding="utf-8")
    step4 = verification.split("### Step 4: 复现验证轮", 1)[1].split("### Step 5:", 1)[
        0
    ]

    assert "遗漏型 finding 在标 `confirmed` 前" in step4
    assert "固定候选 HEAD 的实际调用方、参数默认值、相关配置及共享封装" in step4
    assert "仅在当前函数或 diff 中未见该行为，不足以证实缺陷" in step4
    assert "证据不足时标 `uncertain`" in step4


def test_phase_references_are_bounded_and_loaded_after_issue_gate():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    phase_paths = {
        "intake": "references/step-0-intake.md",
        "analysis": "references/analysis-review.md",
        "verification": "references/verification-verdict.md",
        "output": "references/output-contract.md",
    }
    phase_refs = {
        name: REFERENCES / Path(path).name for name, path in phase_paths.items()
    }
    issue_gate_end = skill.index("审查完成后的写入与回执遵循可信调用方的执行职责边界")
    phase_positions = {name: skill.index(path) for name, path in phase_paths.items()}

    assert (SKILL / "SKILL.md").stat().st_size < 40 * 1024
    for name, reference in phase_refs.items():
        assert reference.is_file(), name
        assert reference.stat().st_size < 40 * 1024, name
        assert phase_positions[name] > issue_gate_end, name

    assert phase_positions["intake"] < skill.index("#### Step 0 文件分类 SSOT")
    assert (
        skill.index("### Step 1: 文档规范检查")
        < phase_positions["analysis"]
        < skill.index("### Step 2:")
    )
    assert (
        skill.index("### Step 4: 复现验证轮")
        < phase_positions["verification"]
        < skill.index("### Step 5:")
    )
    assert skill.index("## 输出结构") < phase_positions["output"]
    assert (
        "本表是「变更/产品类型 → 走哪些 Step + 激活哪些角色/专项」的唯一 SSOT" in skill
    )
    assert "| 固件产品的代码、依赖、构建、版本或发布配置提交 |" in skill
