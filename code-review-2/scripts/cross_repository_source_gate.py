# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml>=6"]
# ///
"""Apply packaged policy to reviewer-verified dependency evidence.

This is a level calculator, not a scanner or an evidence verifier. Only a trusted
reviewer may supply its input and review time; author JSON is not an attestation.
No repository code is executed and no network or source fetching is performed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path, PurePosixPath
from zoneinfo import ZoneInfo

POLICY_PATH = Path(__file__).resolve().parents[1] / "references/code-review-policy.yaml"
SHA = re.compile(r"[0-9a-f]{40}")
PROJECT = re.compile(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)+")
CONSUMPTIONS = {
    "implementation_source", "prebuilt", "public_interface", "ci_template",
    "same_repository", "unknown",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def timestamp(value):
    require(isinstance(value, str), "timestamp must be an ISO-8601 string")
    result = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(result.tzinfo is not None and result.utcoffset() is not None,
            "review timestamps must include a UTC offset")
    return result


def load_policy():
    import yaml

    try:
        data = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError("packaged policy is not valid YAML") from exc
    rule = data["rules"]["cross_repository_source"]
    expected = dict(
        scope="all-projects-code-changes", review_timezone="Asia/Shanghai",
        grace_level="warning", enforcement_level="block",
        include_existing_active_dependencies=True, include_test_dependencies=True,
    )
    require(set(rule) == set(expected) | {"grace_started_at", "blocking_from"},
            "invalid packaged cross_repository_source policy fields")
    for key, value in expected.items():
        require(type(rule[key]) is type(value) and rule[key] == value,
                f"invalid packaged policy: {key}")
    start, end = timestamp(rule["grace_started_at"]), timestamp(rule["blocking_from"])
    require(start < end, "grace period must precede enforcement")
    for value in (start, end):
        require(value.utcoffset() == dt.timedelta(hours=8) and
                value.timetz().replace(tzinfo=None) == dt.time(),
                "policy boundaries must be midnight in Asia/Shanghai")
    return rule


def validate_evidence(entries, head):
    require(isinstance(entries, list), "evidence must be an array")
    for entry in entries:
        require(isinstance(entry, dict) and set(entry) == {
            "path", "line", "root_head", "observation"}, "invalid evidence fields")
        path = entry["path"]
        require(nonempty(path) and not PurePosixPath(path).is_absolute() and
                ".." not in PurePosixPath(path).parts and "\\" not in path,
                "evidence path must be relative to the reviewed root")
        require(type(entry["line"]) is int and entry["line"] > 0,
                "evidence line must be a positive integer")
        require(entry["root_head"] == head, "evidence must bind the reviewed root head")
        require(nonempty(entry["observation"]), "evidence observation required")


def validate_input(data):
    fields = {"schema_version", "root_project", "root_head", "change_kind",
              "scan_complete", "limitations", "findings"}
    require(isinstance(data, dict) and set(data) == fields, "invalid review fields")
    require(type(data["schema_version"]) is int and data["schema_version"] == 1,
            "schema_version must be 1")
    require(isinstance(data["root_project"], str) and
            PROJECT.fullmatch(data["root_project"]), "root_project required")
    require(isinstance(data["root_head"], str) and SHA.fullmatch(data["root_head"]),
            "root_head must be a full commit SHA")
    require(data["change_kind"] in ("code", "documentation", "unknown"),
            "invalid change_kind")
    require(type(data["scan_complete"]) is bool, "scan_complete must be boolean")
    require(isinstance(data["limitations"], list) and
            all(nonempty(x) for x in data["limitations"]), "invalid limitations")
    require(data["scan_complete"] == (not data["limitations"]),
            "scan_complete must match the absence of limitations")
    require(isinstance(data["findings"], list), "findings must be an array")
    ids = set()
    for item in data["findings"]:
        require(isinstance(item, dict) and set(item) == {
            "id", "status", "dependency_project", "active", "consumption", "origin",
            "configuration", "acquisition_evidence", "consumption_evidence", "remediation",
        }, "invalid finding fields")
        require(nonempty(item["id"]) and item["id"] not in ids, "unique finding id required")
        ids.add(item["id"])
        require(item["status"] in ("confirmed", "uncertain"), "invalid finding status")
        require(item["active"] is None or type(item["active"]) is bool, "invalid active")
        require(item["consumption"] in CONSUMPTIONS, "invalid consumption")
        require(item["origin"] in ("new", "modified", "existing", "unknown"), "invalid origin")
        require(nonempty(item["configuration"]), "configuration required")
        require(nonempty(item["remediation"]), "remediation required")
        require(isinstance(item["dependency_project"], str) and
                (item["dependency_project"] == "unknown" or
                 PROJECT.fullmatch(item["dependency_project"])), "invalid dependency identity")
        for key in ("acquisition_evidence", "consumption_evidence"):
            validate_evidence(item[key], data["root_head"])
        if item["status"] == "confirmed":
            require(item["acquisition_evidence"] and item["consumption_evidence"],
                    "confirmed findings need acquisition and consumption evidence")
            require(item["dependency_project"] != "unknown", "confirmed identity required")
        if item["consumption"] == "implementation_source":
            require(item["dependency_project"].lower() != data["root_project"].lower(),
                    "same-repository source is not cross-repository source")


def decide(data, rule, at):
    validate_input(data)
    phase = "enforced" if at >= timestamp(rule["blocking_from"]) else "grace"
    policy_level = rule["enforcement_level"] if phase == "enforced" else rule["grace_level"]
    limitations = list(data["limitations"])
    if data["change_kind"] == "unknown":
        limitations.append("Change applicability is unknown")
    findings = []
    for item in data["findings"]:
        unresolved = (item["status"] != "confirmed" or item["active"] is None or
                      item["consumption"] == "unknown" or item["dependency_project"] == "unknown")
        confirmed_source = (not unresolved and item["active"] is True and
                            item["consumption"] == "implementation_source")
        level = "none"
        if unresolved:
            level = "warning"
            limitations.append(f"{item['id']}: dependency consumption is unverified")
        elif confirmed_source:
            level = policy_level if data["change_kind"] == "code" else "warning"
        findings.append(dict(item, rule_id="CROSS-REPO-SOURCE", level=level))
    blocking = any(item["level"] == "block" for item in findings)
    return dict(
        status="evaluated", rule_id="CROSS-REPO-SOURCE", root_project=data["root_project"],
        root_head=data["root_head"], review_at=at.astimezone(ZoneInfo(rule["review_timezone"])).isoformat(),
        blocking_from=rule["blocking_from"], phase=phase, policy_level=policy_level,
        level="block" if blocking else ("warning" if limitations or any(
            x["level"] == "warning" for x in findings) else "none"),
        blocking=blocking, scan_complete=data["scan_complete"] and not limitations,
        limitations=limitations, findings=findings,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="trusted reviewer evidence JSON; never author-supplied attestations")
    parser.add_argument("--review-at", help="trusted runtime timestamp with UTC offset; defaults to now")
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
