"""Black-box policy tests: reviewer evidence is input; no author attestations."""

import copy
import json
import subprocess
import sys
import shutil
from pathlib import Path

import pytest
import yaml
import jsonschema

SKILL = Path(__file__).resolve().parents[1]
GATE = SKILL / "scripts/cross_repository_source_gate.py"
HEAD = "b27aa781c3858835b067c02cb6012b3f249b0df4"


def evidence(path, line, observation):
    return dict(path=path, line=line, root_head=HEAD, observation=observation)


def finding(identifier="algo", **overrides):
    item = dict(
        id=identifier,
        status="confirmed",
        dependency_project="ALGO/hcwm/devicealgokit",
        active=True,
        consumption="implementation_source",
        origin="existing",
        configuration="GS001, including host tests",
        acquisition_evidence=[evidence(".gitmodules", 4, "declares external source")],
        consumption_evidence=[
            evidence("apps/soc/CMakeLists.txt", 2832, "compiles external .cpp")
        ],
        remediation="Consume the producer's versioned host and target libraries",
    )
    item.update(overrides)
    return item


def review(*items, **overrides):
    data = dict(
        schema_version=1,
        root_project="SYS/launch_monitor",
        root_head=HEAD,
        change_kind="code",
        scan_complete=True,
        limitations=[],
        findings=list(items),
    )
    data.update(overrides)
    return data


def run_gate(tmp_path, payload, at):
    source = tmp_path / "review.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(GATE), "--input", str(source), "--review-at", at],
        text=True, capture_output=True, check=False,
    )
    return result.returncode, json.loads(result.stdout)


@pytest.mark.parametrize("at,code,level", [
    ("2026-11-16T00:00:00+08:00", 0, "warning"),
    ("2026-12-16T00:00:00+08:00", 0, "warning"),
    ("2026-12-20T00:00:00+08:00", 0, "warning"),
    ("2026-12-20T23:59:59+08:00", 0, "warning"),
    ("2026-12-20T15:59:59Z", 0, "warning"),
    ("2026-12-21T00:00:00+08:00", 1, "block"),
    ("2026-12-20T16:00:00Z", 1, "block"),
    ("2027-01-01T00:00:00+08:00", 1, "block"),
])
def test_grace_and_exact_inclusive_boundary(tmp_path, at, code, level):
    exit_code, result = run_gate(tmp_path, review(finding()), at)
    assert exit_code == code
    assert result["level"] == level
    assert result["findings"][0]["level"] == level
    assert result["blocking"] == (code == 1)
    assert result["scan_complete"] is True


@pytest.mark.parametrize("name,path,observation", [
    ("sdk", "scripts/build/rk3576_rtk8711/a4x_sdk_build.sh", "calls SDK build.sh"),
    ("bspbox", "scripts/build/rk3576_rtk8711/soc/build_bspbox.sh", "builds BSPBox"),
    ("nexus-source-package", "apps/soc/CMakeLists.txt", "add_subdirectory compiles package"),
    ("gtest-fallback", "apps/mcu_daemon/CMakeLists.txt", "FetchContent when system GTest missing"),
    ("bazel-source-archive", "BUILD.bazel", "cc_library.srcs compiles HTTP source archive"),
])
def test_acquisition_method_and_conditional_tests_do_not_exempt_source(tmp_path, name, path, observation):
    item = finding(name, consumption_evidence=[evidence(path, 44, observation)])
    code, result = run_gate(tmp_path, review(item), "2026-12-21T00:00:00+08:00")
    assert code == 1
    assert result["findings"][0]["id"] == name


@pytest.mark.parametrize("consumption", ["prebuilt", "public_interface", "ci_template", "same_repository"])
def test_confirmed_non_source_consumption_does_not_block(tmp_path, consumption):
    code, result = run_gate(tmp_path, review(finding(consumption=consumption)), "2026-12-21T00:00:00+08:00")
    assert code == 0
    assert result["blocking"] is False
    assert result["findings"][0]["level"] == "none"


@pytest.mark.parametrize("overrides", [dict(status="uncertain"), dict(active=None), dict(consumption="unknown")])
def test_unknown_never_becomes_red_line_or_complete(tmp_path, overrides):
    code, result = run_gate(tmp_path, review(finding(**overrides)), "2026-12-21T00:00:00+08:00")
    assert code == 0
    assert result["blocking"] is False
    assert result["scan_complete"] is False
    assert result["limitations"]


def test_pure_documentation_reports_without_forcing_migration(tmp_path):
    code, result = run_gate(tmp_path, review(finding(), change_kind="documentation"), "2026-12-21T00:00:00+08:00")
    assert code == 0
    assert result["findings"][0]["level"] == "warning"


def test_unknown_change_kind_does_not_claim_applicability(tmp_path):
    code, result = run_gate(tmp_path, review(finding(), change_kind="unknown"), "2026-12-21T00:00:00+08:00")
    assert code == 0
    assert result["scan_complete"] is False


def test_confirmed_inactive_dependency_is_not_a_violation(tmp_path):
    code, result = run_gate(tmp_path, review(finding(active=False)), "2026-12-21T00:00:00+08:00")
    assert code == 0
    assert result["level"] == "none"


def test_complete_empty_scan_is_distinct_from_unknown(tmp_path):
    code, result = run_gate(tmp_path, review(), "2026-12-21T00:00:00+08:00")
    assert code == 0
    assert result["scan_complete"] is True
    assert result["level"] == "none"


@pytest.mark.parametrize("bad_policy", ["rules: [", "{}", "rules: null", "non-string-timestamp"])
def test_invalid_packaged_policy_is_execution_error(tmp_path, bad_policy):
    scripts = tmp_path / "scripts"
    references = tmp_path / "references"
    scripts.mkdir()
    references.mkdir()
    shutil.copyfile(GATE, scripts / GATE.name)
    if bad_policy == "non-string-timestamp":
        data = yaml.safe_load((SKILL / "references/code-review-policy.yaml").read_text())
        data["rules"]["cross_repository_source"]["blocking_from"] = 20261216
        bad_policy = yaml.safe_dump(data)
    (references / "code-review-policy.yaml").write_text(bad_policy)
    source = tmp_path / "review.json"
    source.write_text(json.dumps(review(finding())))
    result = subprocess.run([sys.executable, str(scripts / GATE.name), "--input", str(source)],
                            text=True, capture_output=True, check=False)
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "input_error"


def test_confirmed_redline_survives_other_coverage_gaps(tmp_path):
    data = review(finding(), finding("other", status="uncertain"), scan_complete=False, limitations=["Nested SDK not read"])
    code, result = run_gate(tmp_path, data, "2026-12-21T00:00:00+08:00")
    assert code == 1
    assert result["scan_complete"] is False
    assert "Nested SDK not read" in result["limitations"]


@pytest.mark.parametrize("mutation", [
    lambda x: x.pop("root_head"),
    lambda x: x.update(scan_complete="true"),
    lambda x: x.update(policy={"blocking_from": "2099-01-01"}),
    lambda x: x["findings"][0]["consumption_evidence"][0].update(root_head="0" * 40),
    lambda x: x["findings"][0].update(acquisition_evidence=[]),
    lambda x: x["findings"][0].update(active="true"),
    lambda x: x["findings"][0].update(dependency_project="SYS/launch_monitor"),
    lambda x: x["findings"][0].update(exempt=True),
    lambda x: x["findings"].append(copy.deepcopy(x["findings"][0])),
])
def test_invalid_or_self_overriding_input_is_execution_error(tmp_path, mutation):
    data = review(finding())
    mutation(data)
    code, result = run_gate(tmp_path, data, "2026-12-21T00:00:00+08:00")
    assert code == 2
    assert result["status"] == "input_error"
    assert "blocking" not in result


def test_naive_timestamp_rejected(tmp_path):
    code, result = run_gate(tmp_path, review(finding()), "2026-12-21T00:00:00")
    assert code == 2
    assert result["status"] == "input_error"


def test_incomplete_scan_requires_explanation(tmp_path):
    code, result = run_gate(tmp_path, review(scan_complete=False), "2026-12-21T00:00:00+08:00")
    assert code == 2
    assert result["status"] == "input_error"


def test_packaged_policy_is_approved_and_schema_valid():
    policy = yaml.safe_load((SKILL / "references/code-review-policy.yaml").read_text())
    assert policy["rules"]["cross_repository_source"] == dict(
        scope="all-projects-code-changes",
        grace_started_at="2026-11-16T00:00:00+08:00",
        blocking_from="2026-12-21T00:00:00+08:00",
        review_timezone="Asia/Shanghai",
        grace_level="warning", enforcement_level="block",
        include_existing_active_dependencies=True, include_test_dependencies=True,
    )
    schema = json.loads((SKILL.parents[2] / ".config/schema/code_review.schema.json").read_text())
    jsonschema.validate(policy, schema)
    for key, value in [("include_test_dependencies", False), ("blocking_from", "2026-12-21"),
                       ("grace_level", "block"), ("scope", "sys-only")]:
        changed = copy.deepcopy(policy)
        changed["rules"]["cross_repository_source"][key] = value
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(changed, schema)


def test_review_routes_policy_without_granting_new_capabilities():
    for path in ["SKILL.md", "references/step-0-intake.md", "references/analysis-review.md",
                 "references/verification-verdict.md", "references/deterministic-review-verdict.md",
                 "references/dependency-integration-review.md", "references/diff-scoped-review.md"]:
        assert "cross-repository-source-dependency-review.md" in (SKILL / path).read_text()
    guide = (SKILL / "references/cross-repository-source-dependency-review.md").read_text()
    for term in ["rules.cross_repository_source", "2026-12-21", "可信", "Nexus", "Bazel",
                 "pre-existing", "FetchContent", "unknown", "不发现依赖", "禁止 Python"]:
        assert term in guide
