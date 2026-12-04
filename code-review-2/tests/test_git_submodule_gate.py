"""Submodule mechanism policy: fixed tree evidence, dates and false positives."""

import copy
import json
import subprocess
import sys
import shutil
from pathlib import Path

import jsonschema
import pytest
import yaml

SKILL = Path(__file__).resolve().parents[1]
GATE = SKILL / "scripts/git_submodule_gate.py"
HEAD = "a" * 40
DEPENDENCY = "b" * 40


def file_evidence(path="build.sh", **overrides):
    value = dict(path=path, line=12, root_head=HEAD,
                 observation="Supported build recursively initializes pinned submodules")
    value.update(overrides)
    return value


def finding(**overrides):
    value = dict(
        id="sdk", status="confirmed", mechanism="gitlink", active=True,
        dependency_project="unknown", submodule_path="vendor/sdk",
        origin="existing", configuration="default build and host tests",
        gitlink_evidence=[dict(path="vendor/sdk", mode="160000",
                               object_sha=DEPENDENCY, root_head=HEAD)],
        flow_evidence=[],
        remediation="Consume immutable Nexus artifacts through public interfaces",
    )
    value.update(overrides)
    return value


def review(*items, **overrides):
    value = dict(schema_version=1, root_project="SYS/consumer", root_head=HEAD,
                 change_kind="code", scan_complete=True, limitations=[], findings=list(items))
    value.update(overrides)
    return value


def run_gate(tmp_path, payload, at="2026-12-21T00:00:00+08:00"):
    assert GATE.is_file(), "Submodule policy calculator has not been implemented"
    source = tmp_path / "review.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    result = subprocess.run([sys.executable, str(GATE), "--input", str(source),
                             "--review-at", at], capture_output=True, text=True, check=False)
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
def test_inclusive_beijing_boundary(tmp_path, at, code, level):
    actual, result = run_gate(tmp_path, review(finding()), at)
    assert actual == code
    assert result["rule_id"] == "GIT-SUBMODULE"
    assert result["level"] == result["findings"][0]["level"] == level
    assert result["blocking"] == (code == 1)
    assert result["scan_complete"] is True


@pytest.mark.parametrize("configuration", [
    "implementation source", "public headers only", "prebuilt libraries only",
    "test data only", "CI disables automatic initialization; gitlink retained",
    "optional platform; gitlink retained", "self-repository submodule",
])
def test_gitlink_is_banned_independent_of_payload_or_default_initialization(tmp_path, configuration):
    code, result = run_gate(tmp_path, review(finding(configuration=configuration)))
    assert code == 1
    assert result["blocking"] is True


@pytest.mark.parametrize("origin", ["new", "modified", "existing", "unknown"])
def test_existing_and_unchanged_gitlinks_have_no_line_scope_exemption(tmp_path, origin):
    code, _ = run_gate(tmp_path, review(finding(origin=origin)))
    assert code == 1


def test_known_supported_runtime_submodule_flow_blocks(tmp_path):
    item = finding(mechanism="runtime_submodule", gitlink_evidence=[],
                   flow_evidence=[file_evidence("dependencies.lock"), file_evidence()])
    code, result = run_gate(tmp_path, review(item))
    assert code == 1
    assert result["scan_complete"] is True


@pytest.mark.parametrize("item", [
    finding(status="uncertain", mechanism="unknown", active=None, gitlink_evidence=[]),
    finding(status="uncertain", mechanism="unknown", gitlink_evidence=[],
            flow_evidence=[file_evidence(".gitmodules")]),
    finding(status="uncertain"),
])
def test_unknown_or_gitmodules_text_alone_is_not_a_redline(tmp_path, item):
    code, result = run_gate(tmp_path, review(item))
    assert code == 0
    assert result["blocking"] is False
    assert result["scan_complete"] is False
    assert result["limitations"]


@pytest.mark.parametrize("configuration", [
    "Comment or documentation example", "Unit-test fixture text",
    "Same-repository ordinary directory", "Nexus artifact without submodule",
    "No tracked submodule; unrelated .gitmodules content",
])
def test_confirmed_non_submodule_usage_is_allowed(tmp_path, configuration):
    item = finding(mechanism="not_submodule", gitlink_evidence=[],
                   flow_evidence=[file_evidence()], configuration=configuration)
    code, result = run_gate(tmp_path, review(item))
    assert code == 0
    assert result["level"] == "none"


def test_proven_removed_dependency_empty_head_scan_is_allowed(tmp_path):
    code, result = run_gate(tmp_path, review())
    assert code == 0
    assert result["scan_complete"] is True
    assert result["level"] == "none"


def test_proven_unreachable_runtime_flow_is_allowed(tmp_path):
    item = finding(mechanism="runtime_submodule", active=False, gitlink_evidence=[],
                   flow_evidence=[file_evidence(observation="Fixed head no longer calls this archived example")])
    code, result = run_gate(tmp_path, review(item))
    assert code == 0
    assert result["level"] == "none"


@pytest.mark.parametrize("change_kind,complete", [("documentation", True), ("unknown", False)])
def test_documentation_and_unknown_applicability_do_not_block(tmp_path, change_kind, complete):
    code, result = run_gate(tmp_path, review(finding(), change_kind=change_kind))
    assert code == 0
    assert result["level"] == "warning"
    assert result["scan_complete"] is complete


def test_confirmed_block_survives_other_unknowns(tmp_path):
    other = finding(id="nested", status="uncertain", mechanism="unknown",
                    active=None, gitlink_evidence=[])
    code, result = run_gate(tmp_path, review(finding(), other,
                                           scan_complete=False, limitations=["Nested tree unavailable"]))
    assert code == 1
    assert result["scan_complete"] is False


@pytest.mark.parametrize("mutate", [
    lambda x: x.update(root_head="short"),
    lambda x: x.update(policy={"blocking_from": "2099-01-01"}),
    lambda x: x.update(scan_complete="true"),
    lambda x: x.update(scan_complete=False),
    lambda x: x["findings"][0].update(exempt=True),
    lambda x: x["findings"][0].update(active=False),
    lambda x: x["findings"][0].update(gitlink_evidence=[]),
    lambda x: x["findings"][0].update(mechanism="not_submodule"),
    lambda x: x["findings"][0].update(submodule_path="../outside"),
    lambda x: x["findings"][0]["gitlink_evidence"][0].update(mode="100644"),
    lambda x: x["findings"][0]["gitlink_evidence"][0].update(root_head="c" * 40),
    lambda x: x["findings"][0]["gitlink_evidence"][0].update(object_sha="main"),
    lambda x: x["findings"][0]["gitlink_evidence"][0].update(path="other/path"),
    lambda x: x["findings"].append(copy.deepcopy(x["findings"][0])),
])
def test_invalid_or_self_overriding_input_is_error_not_a_policy_pass(tmp_path, mutate):
    payload = review(finding())
    mutate(payload)
    code, result = run_gate(tmp_path, payload)
    assert code == 2
    assert result["status"] == "input_error"
    assert "blocking" not in result


def test_timestamp_requires_offset(tmp_path):
    code, result = run_gate(tmp_path, review(finding()), "2026-12-21T00:00:00")
    assert code == 2
    assert result["status"] == "input_error"


def test_runtime_command_text_without_registration_chain_is_insufficient(tmp_path):
    item = finding(mechanism="runtime_submodule", gitlink_evidence=[],
                   flow_evidence=[file_evidence()])
    code, result = run_gate(tmp_path, review(item))
    assert code == 2
    assert result["status"] == "input_error"


def test_duplicate_flow_location_does_not_replace_two_fact_locations(tmp_path):
    item = finding(mechanism="runtime_submodule", gitlink_evidence=[],
                   flow_evidence=[file_evidence(), file_evidence()])
    code, _ = run_gate(tmp_path, review(item))
    assert code == 2


def test_real_fixed_git_tree_without_gitmodules_is_sufficient(tmp_path):
    repository = tmp_path / "fixed-root"
    repository.mkdir()

    def git(*args):
        return subprocess.run(["git", "-C", str(repository), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    git("update-index", "--add", "--cacheinfo", f"160000,{DEPENDENCY},vendor/sdk")
    git("-c", "user.name=Policy fixture", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture gitlink")
    head = git("rev-parse", "HEAD")
    tree = git("ls-tree", "-r", head)
    mode, object_type, object_sha, path = tree.split()
    assert object_type == "commit"
    assert not (repository / ".gitmodules").exists()
    item = finding(gitlink_evidence=[dict(path=path, mode=mode,
                                        object_sha=object_sha, root_head=head)])
    code, result = run_gate(tmp_path, review(item, root_head=head))
    assert code == 1
    assert result["root_head"] == head


@pytest.mark.parametrize("bad_policy", ["rules: [", "{}", "rules: null", "wrong-level"])
def test_invalid_packaged_policy_is_execution_error(tmp_path, bad_policy):
    scripts, references = tmp_path / "scripts", tmp_path / "references"
    scripts.mkdir()
    references.mkdir()
    for script in [GATE, SKILL / "scripts/cross_repository_source_gate.py"]:
        shutil.copyfile(script, scripts / script.name)
    if bad_policy == "wrong-level":
        policy = yaml.safe_load((SKILL / "references/code-review-policy.yaml").read_text(encoding="utf-8"))
        policy["rules"]["git_submodule"]["enforcement_level"] = "warning"
        bad_policy = yaml.safe_dump(policy)
    (references / "code-review-policy.yaml").write_text(bad_policy, encoding="utf-8")
    source = tmp_path / "review.json"
    source.write_text(json.dumps(review(finding())), encoding="utf-8")
    result = subprocess.run([sys.executable, str(scripts / GATE.name), "--input", str(source)],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "input_error"


def test_submodule_policy_is_loaded_by_all_review_stages():
    for path in ["SKILL.md", "references/step-0-intake.md", "references/analysis-review.md",
                 "references/verification-verdict.md", "references/deterministic-review-verdict.md",
                 "references/dependency-integration-review.md", "references/diff-scoped-review.md",
                 "references/cross-repository-source-dependency-review.md"]:
        assert "git-submodule-dependency-review.md" in (SKILL / path).read_text(encoding="utf-8")


def test_policy_and_schema_cover_all_submodule_dependency_contents():
    policy = yaml.safe_load((SKILL / "references/code-review-policy.yaml").read_text(encoding="utf-8"))
    assert policy["rules"]["git_submodule"] == dict(
        scope="all-projects-code-changes", grace_started_at="2026-11-16T00:00:00+08:00",
        blocking_from="2026-12-21T00:00:00+08:00", review_timezone="Asia/Shanghai",
        grace_level="warning", enforcement_level="block",
        include_existing_dependencies=True, include_test_dependencies=True,
        include_interface_and_prebuilt_dependencies=True,
    )
    schema = json.loads((SKILL.parents[2] / ".config/schema/code_review.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(policy, schema)
    for key, value in [("include_interface_and_prebuilt_dependencies", False),
                       ("blocking_from", "2026-12-21"), ("grace_level", "block")]:
        changed = copy.deepcopy(policy)
        changed["rules"]["git_submodule"][key] = value
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(changed, schema)
