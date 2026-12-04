"""Focused checks for Issue 183's early intake and root submission guidance."""

import re
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REFERENCES = SKILL / "references"


def test_issue_batch_reader_is_root_only_and_preserves_verified_fallback():
    intake = (REFERENCES / "step-0-intake.md").read_text()
    bounded = (REFERENCES / "bounded-review-execution.md").read_text()
    for text in (intake, bounded):
        assert "review_issue_evidence_batch_read" in text
        assert "`{}`" in text
    assert "根会话" in intake
    assert "root" in bounded
    assert "integrity=verified" in intake
    assert "completeness=complete" in intake
    assert "delivery.complete=true" in intake
    assert "issue-evidence-batch-read/v1" in intake
    assert "untrusted-author-supplied-review-material" in intake
    assert "最多 48 KiB" in intake
    assert "不替代 Step 0.8 的语义对照" in intake
    assert "既有可读视图规则逐页读取精确路径" in intake


def test_bounded_flow_does_not_repeat_covered_diffs_and_keeps_semantic_gates():
    bounded = (REFERENCES / "bounded-review-execution.md").read_text()
    normalized = " ".join(bounded.split())
    assert "Do not re-Read every covered diff/page" in bounded
    assert "only the exact unresolved source window" in bounded
    assert "independent Step 4 enumeration and reconciliation" in bounded
    assert "pack summaries and page receipts cannot replace that audit" in normalized
    assert "project-source-audit.md" in bounded
    assert "it does not provide source semantics or test results" in bounded


def test_root_checks_submission_contract_early_and_submits_honest_result():
    bounded = (REFERENCES / "bounded-review-execution.md").read_text()
    output = (REFERENCES / "output-contract.md").read_text()
    assert "Before planning a wave" in bounded
    assert "submit_review_result" in bounded
    assert "same root session" in bounded
    assert "finalization reserve" in bounded
    assert "unsubmitted rather than calling the review complete" in bounded
    assert "不得用 Write、apply_patch 或 shell 自行创建" in output
    assert "只有可信运行时绑定的根会话可提交" in output


def test_ci_review_plan_is_diff_bound_and_keeps_local_baselines():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    intake = (REFERENCES / "step-0-intake.md").read_text(encoding="utf-8")
    bounded = (REFERENCES / "bounded-review-execution.md").read_text(encoding="utf-8")
    plan = " ".join(
        bounded.split("Before entering the wave", 1)[1]
        .split("## Task Plan", 1)[0]
        .split()
    )

    assert "可信 CI 注入 `CODE_REVIEW_BOUNDED_EXECUTION=true`" in skill
    assert "变量缺失或为 false 时不读取、不请求、不调用扩展专属工具" in intake
    assert "When it is absent or false, use the existing review execution path" in " ".join(
        bounded.split()
    )
    assert "actual diff or assigned task content" in plan
    assert "the index only locates inputs" in plan
    assert "trigger or `required_by`" in plan
    assert "security, authorization" in plan
    assert "public-consumer-contract risks before other activated checks" in plan
    assert "whole-product baseline" in plan
    assert "B01-B12/F01-F04" in plan
    assert "firmware-security-routing.md" in plan
    assert "Receipts establish input coverage, not semantic completion" in plan
    assert "reconcile each task summary and unresolved item to an affected entry, evidence, and outcome" in plan
    assert "External CI, device/deployment acceptance, and TDD history are separate" in plan
    assert "fixed base/head, trusted Skill and policy revision" in plan
    assert "re-evaluate affected checks and dependencies under current policy" in plan
    assert "CI review assessment" in plan

    assert "| 固件产品的代码、依赖、构建、版本或发布配置提交 |" in skill
    assert "普通 MR 检查相关安全域及必要未改调用者/上下游，不自动执行整机基线" in skill


def test_edited_reference_material_links_resolve():
    for name in (
        "step-0-intake.md",
        "bounded-review-execution.md",
        "bounded-text-access.md",
        "ci-integration.md",
        "gitlab-fixed-source.md",
        "project-source-audit.md",
        "REFERENCE.md",
    ):
        document = REFERENCES / name
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text()):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            relative_path = target.split("#", 1)[0]
            if relative_path:
                assert (document.parent / relative_path).resolve().is_file(), (
                    name,
                    target,
                )
