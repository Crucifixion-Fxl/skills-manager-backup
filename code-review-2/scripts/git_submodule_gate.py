# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml>=6", "tzdata; sys_platform == 'win32'"]
# ///
"""Calculate submodule policy levels from trusted reviewer evidence.

This is not a scanner or an attestation verifier. It never reads reviewed source,
initializes submodules, executes repository scripts, or accesses the network.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path, PurePosixPath
import sys
from zoneinfo import ZoneInfo

from cross_repository_source_gate import (
    POLICY_PATH, PROJECT, SHA, nonempty, require, timestamp, validate_evidence,
)


def relative_path(value):
    return (nonempty(value) and not PurePosixPath(value).is_absolute()
            and ".." not in PurePosixPath(value).parts
            and "\\" not in value and ":" not in value
            and not any(ord(char) < 32 for char in value))


def load_policy():
    import yaml

    try:
        data = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError("packaged policy is not valid YAML") from exc
    rule = data["rules"]["git_submodule"]
    expected = dict(
        scope="all-projects-code-changes", review_timezone="Asia/Shanghai",
        grace_level="warning", enforcement_level="block",
        include_existing_dependencies=True, include_test_dependencies=True,
        include_interface_and_prebuilt_dependencies=True,
    )
    require(isinstance(rule, dict) and set(rule) == set(expected) | {
        "grace_started_at", "blocking_from"}, "invalid packaged git_submodule policy fields")
    for key, value in expected.items():
        require(type(rule[key]) is type(value) and rule[key] == value,
                f"invalid packaged policy: {key}")
    start, end = timestamp(rule["grace_started_at"]), timestamp(rule["blocking_from"])
    require(start < end, "grace period must precede enforcement")
    for value in (start, end):
        require(value.utcoffset() == dt.timedelta(hours=8)
                and value.timetz().replace(tzinfo=None) == dt.time(),
                "policy boundaries must be midnight in Asia/Shanghai")
    return rule


def validate_input(data):
    require(isinstance(data, dict) and set(data) == {
        "schema_version", "root_project", "root_head", "change_kind",
        "scan_complete", "limitations", "findings"}, "invalid review fields")
    require(type(data["schema_version"]) is int and data["schema_version"] == 1,
            "schema_version must be 1")
    require(isinstance(data["root_project"], str) and PROJECT.fullmatch(data["root_project"]),
            "root_project required")
    require(isinstance(data["root_head"], str) and SHA.fullmatch(data["root_head"]),
            "root_head must be a full commit SHA")
    require(data["change_kind"] in ("code", "documentation", "unknown"), "invalid change_kind")
    require(type(data["scan_complete"]) is bool, "scan_complete must be boolean")
    require(isinstance(data["limitations"], list) and all(nonempty(x) for x in data["limitations"]),
            "invalid limitations")
    require(data["scan_complete"] == (not data["limitations"]),
            "scan_complete must match the absence of limitations")
    require(isinstance(data["findings"], list), "findings must be an array")
    ids = set()
    for item in data["findings"]:
        require(isinstance(item, dict) and set(item) == {
            "id", "status", "mechanism", "active", "dependency_project", "submodule_path",
            "origin", "configuration", "gitlink_evidence", "flow_evidence", "remediation",
        }, "invalid finding fields")
        require(nonempty(item["id"]) and item["id"] not in ids, "unique finding id required")
        ids.add(item["id"])
        require(item["status"] in ("confirmed", "uncertain"), "invalid finding status")
        require(item["mechanism"] in ("gitlink", "runtime_submodule", "not_submodule", "unknown"),
                "invalid submodule mechanism")
        require(item["active"] is None or type(item["active"]) is bool, "invalid active")
        require(nonempty(item["dependency_project"]), "dependency identity or unknown required")
        require(relative_path(item["submodule_path"]), "submodule_path must be root-relative")
        require(item["origin"] in ("new", "modified", "existing", "unknown"), "invalid origin")
        require(nonempty(item["configuration"]) and nonempty(item["remediation"]),
                "configuration and remediation required")
        validate_evidence(item["flow_evidence"], data["root_head"])
        require(isinstance(item["gitlink_evidence"], list), "gitlink_evidence must be an array")
        for entry in item["gitlink_evidence"]:
            require(isinstance(entry, dict) and set(entry) == {
                "path", "mode", "object_sha", "root_head"}, "invalid gitlink evidence fields")
            require(relative_path(entry["path"]) and entry["path"] == item["submodule_path"],
                    "gitlink path must match the finding")
            require(entry["mode"] == "160000" and isinstance(entry["object_sha"], str)
                    and SHA.fullmatch(entry["object_sha"]), "fixed gitlink mode and object SHA required")
            require(entry["root_head"] == data["root_head"], "gitlink must bind the reviewed root head")
        if item["gitlink_evidence"]:
            require(item["mechanism"] == "gitlink" and item["active"] is True,
                    "a retained gitlink cannot be classified as inactive or non-submodule")
        if item["status"] == "confirmed":
            require(item["mechanism"] != "unknown", "confirmed mechanism required")
            if item["mechanism"] == "gitlink":
                require(item["gitlink_evidence"] and item["active"] is True,
                        "confirmed retained submodule requires fixed gitlink evidence")
            else:
                require(item["flow_evidence"], "confirmed flow requires fixed file evidence")
                if item["mechanism"] == "runtime_submodule" and item["active"] is True:
                    require(len({(entry["path"], entry["line"])
                                 for entry in item["flow_evidence"]}) >= 2,
                            "active runtime submodules need acquisition and supported-call evidence")


def decide(data, rule, at):
    validate_input(data)
    phase = "enforced" if at >= timestamp(rule["blocking_from"]) else "grace"
    policy_level = rule["enforcement_level"] if phase == "enforced" else rule["grace_level"]
    limitations = list(data["limitations"])
    if data["change_kind"] == "unknown":
        limitations.append("Change applicability is unknown")
    findings = []
    for item in data["findings"]:
        unresolved = (item["status"] != "confirmed" or item["active"] is None
                      or item["mechanism"] == "unknown")
        level = "none"
        if unresolved:
            level = "warning"
            limitations.append(f"{item['id']}: submodule mechanism or applicability is unverified")
        elif item["active"] and item["mechanism"] in ("gitlink", "runtime_submodule"):
            level = policy_level if data["change_kind"] == "code" else "warning"
        findings.append(dict(item, rule_id="GIT-SUBMODULE", level=level))
    blocking = any(item["level"] == "block" for item in findings)
    return dict(
        status="evaluated", rule_id="GIT-SUBMODULE", root_project=data["root_project"],
        root_head=data["root_head"], review_at=at.astimezone(ZoneInfo(rule["review_timezone"])).isoformat(),
        blocking_from=rule["blocking_from"], phase=phase, policy_level=policy_level,
        level="block" if blocking else ("warning" if limitations or any(
            item["level"] == "warning" for item in findings) else "none"),
        blocking=blocking, scan_complete=data["scan_complete"] and not limitations,
        limitations=limitations, findings=findings,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="trusted reviewer facts; never an author attestation")
    parser.add_argument("--review-at", help="trusted runtime or boundary-test timestamp with UTC offset")
    args = parser.parse_args()
    try:
        rule = load_policy()
        at = timestamp(args.review_at) if args.review_at else dt.datetime.now(dt.timezone.utc)
        result = decide(json.loads(args.input.read_text(encoding="utf-8")), rule, at)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as exc:
        print(json.dumps(dict(status="input_error", error=str(exc)), ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["blocking"] else 0


if __name__ == "__main__":
    sys.exit(main())
