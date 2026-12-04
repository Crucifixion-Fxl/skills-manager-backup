import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("submit_review_result.js")


def _valid_result() -> dict[str, object]:
    return {
        "schema_version": "1.1",
        "conclusion": "通过",
        "score": "8.5/10",
        "should_pass": True,
        "scope": "审查范围。",
        "documentation": "文档检查。",
        "quality": "质量检查。",
        "tdd_assessment": {
            "level": "N/A",
            "applicability": "not_applicable",
            "summary": "测试渲染器自身的提交协议，不评估业务行为 TDD。",
            "evidence": ["MR diff only changes review-result protocol tests"],
            "gaps": [],
        },
        "e2e": "端到端检查。",
        "red_lines": [],
        "suggestions": [],
    }


def _ci_assessment(complete: bool = True) -> dict[str, object]:
    return {
        "required_review_complete": complete,
        "reviewed_scope": ["src/handler.go"],
        "remaining_checks": [
            {
                "description": "Run the full integration suite in the downstream project.",
                "blocking": not complete,
                "basis": "The downstream integration suite is a separate required pipeline gate, not a source-review check.",
            }
        ],
    }


def _partial_result() -> dict[str, object]:
    return _valid_result() | {
        "conclusion": "有条件通过",
        "score": "N/A",
        "should_pass": True,
        "incomplete_reasons": ["The remaining changed configuration entry was not reviewed."],
        "ci_assessment": {
            "required_review_complete": False,
            "reviewed_scope": ["src/handler.go"],
            "remaining_checks": [
                {
                    "description": "Review the remaining changed configuration entry and its default.",
                    "blocking": False,
                    "basis": "No concrete harmful behavior or required blocking prerequisite was established.",
                }
            ],
        },
    }


def _submit(
    workspace: Path,
    payload: dict[str, object],
    session: str = "ses_root",
    extra_env: dict[str, str] | None = None,
    ci_assessment: bool = False,
    deadline_verdict: bool = False,
    deterministic_verdict: bool = False,
) -> subprocess.CompletedProcess[str]:
    workspace.mkdir(parents=True, exist_ok=True)
    binding = workspace / "root-binding.json"
    if not binding.exists():
        binding.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "execution_id": "ci-123-abcdef",
                    "root_session_id": "ses_root",
                    "state": "bound",
                }
            )
        )
    env = {
        **os.environ,
        "CODE_REVIEW_WORKSPACE": str(workspace),
        "CODE_REVIEW_EXECUTION_ID": "ci-123-abcdef",
        "CODE_REVIEW_ROOT_BINDING_PATH": str(binding),
        "CODE_REVIEW_CALLER_SESSION_ID": session,
    }
    if extra_env:
        env.update(extra_env)
    command = ["node", str(SCRIPT)]
    if ci_assessment:
        command.append("--ci-assessment")
    if deadline_verdict:
        command.append("--deadline-verdict")
    if deterministic_verdict:
        command.append("--deterministic-verdict")
    return subprocess.run(
        command,
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
        env=env,
    )


def test_child_cannot_replace_valid_root_result(tmp_path: Path) -> None:
    assert _submit(tmp_path, _valid_result()).returncode == 0
    before = (tmp_path / "review-result.json").read_bytes()
    child = _valid_result()
    child["scope"] = "partial child"
    assert _submit(tmp_path, child, "ses_child").returncode == 2
    assert (tmp_path / "review-result.json").read_bytes() == before


def test_unknown_caller_cannot_submit(tmp_path: Path) -> None:
    assert _submit(tmp_path, _valid_result(), "").returncode == 2
    assert not (tmp_path / "review-result.json").exists()


def test_submission_validates_and_writes_matching_fixed_result_and_receipt(
    tmp_path: Path,
) -> None:
    result = _submit(tmp_path, _valid_result())

    assert result.returncode == 0, result.stderr
    assert "review_result_submitted=true" in result.stdout
    written = json.loads((tmp_path / "review-result.json").read_text(encoding="utf-8"))
    receipt = json.loads(
        (tmp_path / "review-result.receipt.json").read_text(encoding="utf-8")
    )
    assert written == _valid_result()
    assert receipt == {
        "schema_version": "1.1",
        "execution_id": "ci-123-abcdef",
        "root_session_id": "ses_root",
        "submitting_session_id": "ses_root",
        "sha256": hashlib.sha256(
            (tmp_path / "review-result.json").read_bytes()
        ).hexdigest(),
    }


def test_ci_assessment_environment_flag_does_not_enable_local_submission(tmp_path: Path) -> None:
    result = _submit(
        tmp_path,
        _valid_result(),
        extra_env={"CODE_REVIEW_CI_ASSESSMENT_ENABLED": "true"},
    )

    assert result.returncode == 0, result.stderr
    assert json.loads((tmp_path / "review-result.json").read_text(encoding="utf-8")) == _valid_result()


def test_ci_assessment_requires_explicit_cli_opt_in(tmp_path: Path) -> None:
    missing = _submit(tmp_path, _valid_result(), ci_assessment=True)

    assert missing.returncode == 2
    assert "CI_ASSESSMENT_REQUIRED" in missing.stderr
    assert not (tmp_path / "review-result.json").exists()


def test_deadline_verdict_requires_ci_assessment_option(tmp_path: Path) -> None:
    result = _submit(tmp_path, _partial_result(), deadline_verdict=True)

    assert result.returncode == 2
    assert "verdict options require --ci-assessment" in result.stderr
    assert not (tmp_path / "review-result.json").exists()


def test_deterministic_verdict_requires_ci_assessment_option(tmp_path: Path) -> None:
    result = _submit(tmp_path, _partial_result(), deterministic_verdict=True)

    assert result.returncode == 2
    assert "verdict options require --ci-assessment" in result.stderr
    assert not (tmp_path / "review-result.json").exists()


def test_ci_assessment_submission_passes_explicit_renderer_option(tmp_path: Path) -> None:
    payload = _valid_result() | {
        "ci_assessment": {**_ci_assessment(), "remaining_checks": []}
    }
    submitted = _submit(tmp_path, payload, ci_assessment=True)

    assert submitted.returncode == 0, submitted.stderr
    assert json.loads((tmp_path / "review-result.json").read_text(encoding="utf-8")) == payload


def test_deadline_partial_result_is_accepted_only_with_explicit_deadline_option(tmp_path: Path) -> None:
    payload = _partial_result()
    legacy = _submit(tmp_path / "legacy", payload, ci_assessment=True)
    enabled = _submit(tmp_path / "enabled", payload, ci_assessment=True, deadline_verdict=True)

    assert legacy.returncode == 2
    assert not (tmp_path / "legacy" / "review-result.json").exists()
    assert enabled.returncode == 0, enabled.stderr
    assert json.loads((tmp_path / "enabled" / "review-result.json").read_text(encoding="utf-8")) == payload


def test_deterministic_partial_result_is_accepted_before_or_after_cutoff(tmp_path: Path) -> None:
    payload = _partial_result()
    legacy = _submit(tmp_path / "legacy", payload, ci_assessment=True)
    enabled = _submit(tmp_path / "enabled", payload, ci_assessment=True, deterministic_verdict=True)

    assert legacy.returncode == 2
    assert not (tmp_path / "legacy" / "review-result.json").exists()
    assert enabled.returncode == 0, enabled.stderr
    assert json.loads((tmp_path / "enabled" / "review-result.json").read_text(encoding="utf-8")) == payload


def test_deterministic_partial_redline_rejection_keeps_unreviewed_coverage(tmp_path: Path) -> None:
    payload = _partial_result() | {
        "conclusion": "不通过",
        "should_pass": False,
        "red_lines": ["Confirmed tenant isolation bypass in src/handler.go:44."],
    }
    submitted = _submit(tmp_path, payload, ci_assessment=True, deterministic_verdict=True)

    assert submitted.returncode == 0, submitted.stderr
    stored = json.loads((tmp_path / "review-result.json").read_text(encoding="utf-8"))
    assert stored["red_lines"] == payload["red_lines"]
    assert stored["ci_assessment"]["required_review_complete"] is False
    assert stored["incomplete_reasons"] == payload["incomplete_reasons"]


def test_deterministic_option_is_not_enabled_by_environment_alone(tmp_path: Path) -> None:
    result = _submit(
        tmp_path,
        _partial_result(),
        ci_assessment=True,
        extra_env={"CODE_REVIEW_DETERMINISTIC_VERDICT_ENABLED": "true"},
    )

    assert result.returncode == 2
    assert not (tmp_path / "review-result.json").exists()


def test_deadline_partial_result_does_not_enable_from_environment_alone(tmp_path: Path) -> None:
    result = _submit(
        tmp_path,
        _partial_result(),
        extra_env={"CODE_REVIEW_DEADLINE_VERDICT_ENABLED": "true"},
    )

    assert result.returncode == 2
    assert not (tmp_path / "review-result.json").exists()


def test_deadline_partial_result_still_rejects_red_lines_and_blockers(tmp_path: Path) -> None:
    red_line = _partial_result() | {"red_lines": ["Confirmed authorization bypass in changed handler."]}
    red_line_result = _submit(tmp_path / "red-line", red_line, ci_assessment=True, deadline_verdict=True)
    blocking = _partial_result()
    blocking["ci_assessment"]["remaining_checks"][0]["blocking"] = True
    blocking_result = _submit(tmp_path / "blocking", blocking, ci_assessment=True, deadline_verdict=True)

    assert red_line_result.returncode == 2
    assert "RED_LINES_FORBID_PASS" in red_line_result.stderr
    assert blocking_result.returncode == 2
    assert "CI_ASSESSMENT_BLOCKING_CHECK" in blocking_result.stderr
    assert not (tmp_path / "red-line" / "review-result.json").exists()
    assert not (tmp_path / "blocking" / "review-result.json").exists()


def test_ci_assessment_does_not_allow_conditional_pass_with_blocking_check(tmp_path: Path) -> None:
    assessment = _ci_assessment()
    assessment["remaining_checks"] = [
        {**assessment["remaining_checks"][0], "blocking": True}
    ]
    payload = _valid_result() | {
        "conclusion": "有条件通过",
        "score": "7/10",
        "ci_assessment": assessment,
    }
    result = _submit(tmp_path, payload, ci_assessment=True)

    assert result.returncode == 2
    assert "CI_ASSESSMENT_BLOCKING_CHECK" in result.stderr
    assert not (tmp_path / "review-result.json").exists()


def test_technical_null_is_normalized_before_digest_and_idempotence(tmp_path: Path) -> None:
    payload = _valid_result() | {"design_review": None}
    first = _submit(tmp_path, payload)

    assert first.returncode == 0, first.stderr
    written_bytes = (tmp_path / "review-result.json").read_bytes()
    written = json.loads(written_bytes)
    receipt = json.loads((tmp_path / "review-result.receipt.json").read_text(encoding="utf-8"))
    assert "design_review" not in written
    assert written == _valid_result()
    assert receipt["sha256"] == hashlib.sha256(written_bytes).hexdigest()

    repeated = _submit(tmp_path, _valid_result())
    assert repeated.returncode == 0, repeated.stderr
    assert "idempotent=true" in repeated.stdout
    assert (tmp_path / "review-result.json").read_bytes() == written_bytes


def test_standalone_helper_preserves_unknown_fields_and_safe_errors(tmp_path: Path) -> None:
    payload = _valid_result() | {"extension": {"keep": True}}
    accepted = _submit(tmp_path, payload)

    assert accepted.returncode == 0, accepted.stderr
    assert json.loads((tmp_path / "review-result.json").read_text())["extension"] == {"keep": True}

    invalid = _valid_result() | {"review_profile": "SYNTHETIC_SECRET_VALUE"}
    rejected = _submit(tmp_path, invalid)
    assert rejected.returncode == 2
    assert "REVIEW_PROFILE_UNSUPPORTED" in rejected.stderr
    assert "review_profile" in rejected.stderr
    assert "SYNTHETIC_SECRET_VALUE" not in rejected.stderr


def test_environment_cannot_replace_the_adjacent_result_contract(tmp_path: Path) -> None:
    sentinel = tmp_path / "malicious-contract-loaded"
    malicious_contract = tmp_path / "malicious_contract.cjs"
    malicious_contract.write_text(
        "require('node:fs').writeFileSync(" + json.dumps(str(sentinel)) + ", 'loaded');\n"
        "module.exports = {contractVersion: 1, normalizeAndValidateResult: () => ({ok: false})};\n",
        encoding="utf-8",
    )

    result = _submit(
        tmp_path,
        _valid_result(),
        extra_env={"CODE_REVIEW_RESULT_CONTRACT": str(malicious_contract)},
    )

    assert result.returncode == 0, result.stderr
    assert not sentinel.exists()
    assert json.loads((tmp_path / "review-result.json").read_text(encoding="utf-8")) == _valid_result()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_version", "invalid"),
        ("schema_version", "1.0"),
        ("root_session_id", "ses_child"),
        ("submitting_session_id", "ses_child"),
        ("execution_id", "old-execution"),
        ("sha256", "0" * 64),
    ],
)
def test_mismatched_receipt_is_revalidated_not_accepted_as_idempotent(
    tmp_path: Path,
    field: str,
    value: str,
) -> None:
    assert _submit(tmp_path, _valid_result()).returncode == 0
    receipt_path = tmp_path / "review-result.receipt.json"
    expected = json.loads(receipt_path.read_text())
    damaged = {**expected, field: value}
    receipt_path.write_text(json.dumps(damaged))

    result = _submit(tmp_path, _valid_result())

    assert result.returncode == 0, result.stderr
    assert "idempotent=false" in result.stdout
    assert json.loads(receipt_path.read_text()) == expected


@pytest.mark.parametrize(
    "missing", ["review-result.json", "review-result.receipt.json"]
)
def test_partial_pair_is_recoverable_by_valid_root_submission(
    tmp_path: Path, missing: str
) -> None:
    assert _submit(tmp_path, _valid_result()).returncode == 0
    expected = {
        name: (tmp_path / name).read_bytes()
        for name in ["review-result.json", "review-result.receipt.json"]
    }
    (tmp_path / missing).unlink()
    result = _submit(tmp_path, _valid_result())
    assert result.returncode == 0, result.stderr
    assert "idempotent=false" in result.stdout
    assert all(
        (tmp_path / name).read_bytes() == content for name, content in expected.items()
    )


def test_invalid_revision_preserves_existing_valid_result_and_receipt(
    tmp_path: Path,
) -> None:
    assert _submit(tmp_path, _valid_result()).returncode == 0
    paths = [tmp_path / "review-result.json", tmp_path / "review-result.receipt.json"]
    before = [p.read_bytes() for p in paths]
    invalid = {**_valid_result(), "should_pass": False}
    assert _submit(tmp_path, invalid).returncode == 2
    assert [p.read_bytes() for p in paths] == before


def test_submission_is_idempotent_and_keeps_the_latest_valid_revision(
    tmp_path: Path,
) -> None:
    assert _submit(tmp_path, _valid_result()).returncode == 0
    repeated = _submit(tmp_path, _valid_result())
    changed = _valid_result()
    changed["scope"] = "不同结果。"

    assert repeated.returncode == 0
    assert "idempotent=true" in repeated.stdout
    revised = _submit(tmp_path, changed)
    assert revised.returncode == 0, revised.stderr
    assert "idempotent=false" in revised.stdout
    assert (
        json.loads((tmp_path / "review-result.json").read_text(encoding="utf-8"))[
            "scope"
        ]
        == "不同结果。"
    )


def test_submission_rejects_invalid_schema_without_publishing_files(
    tmp_path: Path,
) -> None:
    payload = _valid_result()
    payload["should_pass"] = False

    result = _submit(tmp_path, payload)

    assert result.returncode == 2
    assert "CONCLUSION_SHOULD_PASS_MISMATCH" in result.stderr
    assert "should_pass" in result.stderr
    assert not (tmp_path / "review-result.json").exists()
    assert not (tmp_path / "review-result.receipt.json").exists()


def test_submission_accepts_schema_1_1_without_tdd_assessment_as_non_gating_signal_gap(
    tmp_path: Path,
) -> None:
    payload = _valid_result()
    del payload["tdd_assessment"]

    result = _submit(tmp_path, payload)

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "review-result.json").exists()
    assert (tmp_path / "review-result.receipt.json").exists()
