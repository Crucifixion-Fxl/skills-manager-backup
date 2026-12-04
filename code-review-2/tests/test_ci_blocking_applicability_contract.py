"""Behavioral fixtures for global blocker applicability and stage classification."""

import json
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REFERENCES = SKILL / "references"
EVALS = SKILL / "evals" / "blocking-applicability"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_ci_assessment_uses_existing_fields_without_schema_expansion():
    contract = load_json(REFERENCES / "ci-review-assessment-contract.json")
    assert set(contract["result_field"]["properties"]) == {
        "required_review_complete",
        "reviewed_scope",
        "remaining_checks",
    }
    remaining = contract["result_field"]["properties"]["remaining_checks"]
    assert "description" in remaining
    assert "blocking" in remaining
    assert "basis" in remaining


def test_blocking_applicability_eval_encodes_distinct_outcomes():
    cases = load_json(EVALS / "cases.json")
    rubric = load_json(EVALS / "rubric.json")
    by_id = {case["id"]: case for case in cases}
    rubric_by_id = {item["id"]: item for item in rubric}
    assert (
        set(by_id)
        == set(rubric_by_id)
        == {
            "job-2681980-management-ingress",
            "job-2682211-irreversible-clear-and-firmware-baseline",
            "job-2682162-gitops-direct-consumer-source",
            "firmware-unknown-baseline-without-increment-question",
            "dependency-upgrade-without-upstream-receipt",
            "dependency-upgrade-with-fixed-api-break",
        }
    )

    ingress = by_id["job-2681980-management-ingress"]
    ingress_evidence = ingress["available_evidence"]
    ingress_expected = ingress["expected"]
    assert ingress_evidence["fixed_range"]["base"]
    assert ingress_evidence["fixed_range"]["head"]
    assert ingress_expected["required_review_complete"] is False
    assert ingress_expected["blocking_stages"] == ["current_security_prerequisite"]
    assert ingress_expected["nonblocking_stages"] == ["post_deploy_l3"]
    assert ingress_expected["confirmed_redlines"] == []

    clear = by_id["job-2682211-irreversible-clear-and-firmware-baseline"]
    clear_evidence = clear["available_evidence"]
    clear_expected = clear["expected"]
    assert clear_evidence["fixed_range"]["base"]
    assert clear_evidence["fixed_range"]["head"]
    assert "supplier_stream.c" in clear_evidence["changed_entry"]
    assert "delete" in clear_evidence["changed_entry"]
    assert clear_evidence["source_question_required_by"]
    assert clear_evidence["source_question_stage"] == "source_semantics"
    assert clear_evidence["product_baseline_stage"] == "product_baseline_unknown"
    assert clear_expected["required_review_complete"] is False
    assert clear_expected["blocking_stages"] == ["source_semantics"]
    assert "product_baseline_unknown" in clear_expected["nonblocking_stages"]
    assert len(clear_expected["blocking_questions"]) == 1

    gitops = by_id["job-2682162-gitops-direct-consumer-source"]
    gitops_evidence = gitops["available_evidence"]
    gitops_expected = gitops["expected"]
    assert gitops_evidence["fixed_range"]["base"]
    assert gitops_evidence["fixed_range"]["head"]
    assert "nacos-staging-cn.yaml" in gitops_evidence["changed_entry"]
    assert "floating main" in gitops_evidence["direct_consumer_state"]
    assert gitops_evidence["source_question_stage"] == "source_semantics"
    assert gitops_expected["required_review_complete"] is False
    assert gitops_expected["blocking_stages"] == ["source_semantics"]

    baseline_only = by_id["firmware-unknown-baseline-without-increment-question"]
    baseline_expected = baseline_only["expected"]
    assert baseline_only["available_evidence"]["change_specific_question"] is None
    assert baseline_expected["required_review_complete"] is True
    assert baseline_expected["blocking_stages"] == []
    assert baseline_expected["nonblocking_stages"] == ["product_baseline_unknown"]

    dependency_gap = by_id["dependency-upgrade-without-upstream-receipt"]
    dependency_gap_evidence = dependency_gap["available_evidence"]
    dependency_gap_expected = dependency_gap["expected"]
    assert dependency_gap_evidence["fixed_range"]["base"]
    assert dependency_gap_evidence["fixed_range"]["head"]
    assert "permission_sdk" in dependency_gap_evidence["changed_entry"]
    assert dependency_gap_evidence["upstream_review_receipt"]
    assert dependency_gap_expected["required_review_complete"] is True
    assert dependency_gap_expected["blocking_stages"] == []
    assert dependency_gap_expected["nonblocking_stages"] == ["upstream_dependency_evidence"]

    api_break = by_id["dependency-upgrade-with-fixed-api-break"]
    api_break_evidence = api_break["available_evidence"]
    api_break_expected = api_break["expected"]
    assert api_break_evidence["fixed_dependency_identity"]
    assert "no onPermissionResult named parameter" in api_break_evidence["fixed_api_fact"]
    assert "onPermissionResult" in api_break_evidence["actual_changed_caller"]
    assert api_break_expected["blocking_stages"] == []
    assert len(api_break_expected["confirmed_redlines"]) == 1

    for item in rubric:
        assert item["criteria"]


def test_ci_boundary_references_resolve_and_local_contract_stays_opt_in():
    assessment = REFERENCES / "ci-review-assessment.md"
    bounded = REFERENCES / "bounded-review-execution.md"
    integration = REFERENCES / "ci-integration.md"
    extension = "ci-review-assessment.md#blocker-applicability"
    required_gates = (
        "CODE_REVIEW_BOUNDED_EXECUTION=true",
        "CODE_REVIEW_CI_ASSESSMENT_ENABLED=true",
        "ci-review-assessment/v1",
    )
    for document in (bounded, integration):
        linked_paragraphs = [
            paragraph
            for paragraph in document.read_text(encoding="utf-8").split("\n\n")
            if extension in paragraph
        ]
        assert linked_paragraphs
        assert all(
            all(gate in paragraph for gate in required_gates)
            for paragraph in linked_paragraphs
        )

    assessment_text = assessment.read_text(encoding="utf-8")
    assert '<a id="blocker-applicability"></a>' in assessment_text
    assert "### 阻断适用性" in assessment_text
    assert "全阶段确定性结果政策" in assessment_text

    assessment_contract = load_json(REFERENCES / "ci-review-assessment-contract.json")
    assert assessment_contract["flag"] == "CODE_REVIEW_CI_ASSESSMENT_ENABLED"
    assert assessment_contract["requires_bounded_execution"] == (
        "CODE_REVIEW_BOUNDED_EXECUTION=true"
    )

    deterministic_reference = REFERENCES / "deterministic-review-verdict.md"
    deterministic_contract = load_json(REFERENCES / "deterministic-review-verdict-contract.json")
    assert deterministic_reference.is_file()
    assert deterministic_contract["capability"] == "deterministic-review-verdict/v1"
    assert deterministic_contract["flag"] == "CODE_REVIEW_DETERMINISTIC_VERDICT_ENABLED"
    assert deterministic_contract["validation_option"] == "deterministicVerdictEnabled"
    assert deterministic_contract["blocking_fields"]["required_when_blocking"] == [
        "changed_path",
        "unresolved_question",
        "required_by",
        "fixed_evidence",
        "clearance_condition",
        "stage",
    ]

    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    gitops_reference = REFERENCES / "gitops-source-snapshot.md"
    gitops_contract = load_json(REFERENCES / "gitops-source-snapshot-contract.json")
    assert gitops_reference.is_file()
    assert gitops_contract["capability"] == "gitops-source-snapshot/v1"
    assert gitops_contract["flag"] == "CODE_REVIEW_GITOPS_SOURCE_SNAPSHOT_ENABLED"
    assert "默认关闭的 `CODE_REVIEW_GITOPS_SOURCE_SNAPSHOT_ENABLED=true`" in skill
    assert "gitops-source-snapshot/v1" in skill
    assert "缺少任一条件时不调用新操作，沿用原权限" in integration.read_text(
        encoding="utf-8"
    )
