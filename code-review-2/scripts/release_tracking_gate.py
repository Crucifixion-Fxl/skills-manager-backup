# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml>=6"]
# ///
"""Decide whether [RELEASE-TRACK] applies to an MR and at what level.

The rules and the dashboard switch date live in references/code-review-policy.yaml
(rules.release_feature_tracking). This script only applies them; the decision table
in references/release-feature-tracking-review.md describes the same logic for
reviewers that cannot run Python (the main CI job).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

POLICY_PATH = Path(__file__).resolve().parents[1] / "references" / "code-review-policy.yaml"
TRI_STATE = ("true", "false", "unknown")


def load_policy(path: Path = POLICY_PATH) -> dict:
    """Return rules.release_feature_tracking; raise RuntimeError when unreadable."""
    try:
        import yaml  # PyYAML is optional for local runs.
    except ImportError as exc:
        raise RuntimeError("PyYAML is not installed") from exc
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        rule = data["rules"]["release_feature_tracking"]
        # Reject shape-valid but impossible dates such as 2026-02-31.
        dt.date.fromisoformat(str(rule["dashboard_blocking_from"]))
        return rule
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        raise RuntimeError(f"cannot read release_feature_tracking from {path}: {exc}") from exc


def today_in(timezone: str) -> dt.date:
    return dt.datetime.now(ZoneInfo(timezone)).date()


def classify_target(
    policy: dict,
    target_branch: str,
    *,
    default_branch: Optional[str],
    has_master_branch: str,
) -> tuple[str, str]:
    """Return (production, reason) where production is yes/no/unknown."""
    branches = policy["target_branches"]
    if target_branch in branches["exact"]:
        return "yes", f"exact: {target_branch}"
    for prefix in branches["prefixes"]:
        if target_branch.startswith(prefix):
            return "yes", f"prefix: {prefix}"
    if target_branch == "main" and branches["main_when_default_without_master"]:
        # Any known disqualifying fact wins before an unknown one.
        if default_branch is not None and default_branch != "main":
            return "no", "main is not the default branch"
        if has_master_branch == "true":
            return "no", "repository has a master branch; main is not the production line"
        if default_branch is None or has_master_branch == "unknown":
            return "unknown", "TARGET_PRODUCTION_UNKNOWN: main needs default branch and master existence"
        return "yes", "main is the default branch and there is no master"
    return "no", f"{target_branch} is not a production branch"


def classify_feature(policy: dict, issue_labels: list[str], mr_title: str) -> tuple[str, str]:
    """Return (feature, reason) where feature is yes/no/by_diff."""
    if policy["feature_issue_label"] in issue_labels:
        return "yes", f"issue label {policy['feature_issue_label']}"
    type_labels = [label for label in issue_labels if label.startswith(policy["issue_type_label_prefix"])]
    if type_labels:
        return "no", f"issue type label {type_labels[0]}"
    title = mr_title.strip()
    for prefix in policy["feature_title_prefixes"]:
        if title.startswith(prefix):
            return "yes", f"MR title prefix {prefix}"
    return "by_diff", "no type:: label and no feat title; judge by user-visible behavior in the diff"


def dashboard_level(policy: dict, review_date: dt.date) -> str:
    switch = dt.date.fromisoformat(policy["dashboard_blocking_from"])
    return "block" if review_date >= switch else policy["levels"]["dashboard"]


def internal_system(policy: dict, project_path: Optional[str]) -> bool:
    """Return True only for an exact listed internal-only project path.

    Only letter case is normalised; whitespace or any other variant never matches.
    """
    if not project_path:
        return False
    return project_path.lower() in policy.get("internal_system_projects", [])


def payment_evidence_decision(policy: dict, payment_context: dict) -> dict:
    """Classify one event using reviewer-verified scope and execution facts.

    This does not execute tests or authenticate the submitted evidence. It must
    never change the gate requirements for other events in the same MR.
    """
    if not isinstance(payment_context, dict):
        raise ValueError("payment evidence context must be an object")
    payment_policy = policy.get("payment_simulation")
    actual_evidence = {"mode": "test_environment", "status": "required"}
    if not payment_policy or payment_context.get("project_path") != payment_policy["project"]:
        return actual_evidence
    if payment_context.get("event_kind") not in payment_policy["event_kinds"]:
        return actual_evidence
    if (payment_context.get("existing_products_only") is not True
            or payment_context.get("shared_payment_flow_unchanged") is not True):
        return actual_evidence

    feature_paths = payment_context.get("feature_paths")
    if not isinstance(feature_paths, list) or not feature_paths:
        return actual_evidence
    for feature_path in feature_paths:
        if (not isinstance(feature_path, str)
                or not feature_path.startswith(payment_policy["path_prefix"])
                or "\\" in feature_path
                or any(part in ("", ".", "..") for part in feature_path.split("/"))
                or any(character.isspace() or ord(character) < 32 for character in feature_path)):
            return actual_evidence

    simulation = payment_context.get("simulation")
    simulation = simulation if isinstance(simulation, dict) else {}
    assertions = simulation.get("assertions")
    assertions = assertions if isinstance(assertions, dict) else {}
    failed_assertions = [name for name in payment_policy["required_assertions"]
                         if assertions.get(name) == "failed"]
    missing_assertions = [name for name in payment_policy["required_assertions"]
                          if assertions.get(name) not in ("passed", "failed")]
    evidence = simulation.get("evidence")
    if simulation.get("status") == "failed" or failed_assertions:
        simulation_status = "failed"
    elif (simulation.get("status") != "passed"
          or simulation.get("selected_by_ci") is not True
          or not isinstance(evidence, str) or not evidence.strip()
          or missing_assertions):
        simulation_status = "missing"
    else:
        simulation_status = "passed"
    return {
        "mode": "simulated_e2e",
        "status": simulation_status,
        "missing_assertions": missing_assertions,
        "failed_assertions": failed_assertions,
    }


def decide(
    policy: dict,
    *,
    target_branch: str,
    review_date: dt.date,
    default_branch: Optional[str] = None,
    has_master_branch: str = "unknown",
    issue_labels: list[str] | None = None,
    mr_title: str = "",
    payment_context: dict | None = None,
    project_path: Optional[str] = None,
) -> dict:
    if has_master_branch not in TRI_STATE:
        raise ValueError(f"has_master_branch must be one of {TRI_STATE}")
    production, target_reason = classify_target(
        policy, target_branch, default_branch=default_branch, has_master_branch=has_master_branch
    )
    feature, feature_reason = classify_feature(policy, issue_labels or [], mr_title)
    result = {
        "gate": "RELEASE-TRACK",
        "review_date": review_date.isoformat(),
        "dashboard_blocking_from": policy["dashboard_blocking_from"],
        "target_branch": target_branch,
        "production_target": production,
        "target_reason": target_reason,
        "feature": feature,
        "feature_reason": feature_reason,
    }
    if internal_system(policy, project_path):
        # Internal-only systems: key-path tracking, test-environment evidence and
        # dashboards are optional, so the whole gate is skipped.
        result.update(applicable="no", levels=None,
                      skip_reason=f"internal system: {project_path.lower()}")
        return result
    if production == "no" or feature == "no":
        result.update(applicable="no", levels=None)
        return result
    levels = {
        "key_path_implementation": policy["levels"]["key_path_implementation"],
        "test_env_verification": policy["levels"]["test_env_verification"],
        "dashboard": dashboard_level(policy, review_date),
    }
    if production == "unknown":
        # An unproven production target never blocks; every gap is reported as a warning.
        levels = {name: "warning" for name in levels}
    if production == "unknown":
        applicable = "unknown"
    elif feature == "by_diff":
        # Applies only if the reviewer finds new user-visible product behavior in the diff.
        applicable = "by_diff"
    else:
        applicable = "yes"
    result.update(applicable=applicable, levels=levels)
    if payment_context is not None:
        result["payment_evidence"] = payment_evidence_decision(policy, payment_context)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target-branch", required=True)
    parser.add_argument("--default-branch")
    parser.add_argument("--has-master-branch", choices=TRI_STATE, default="unknown")
    parser.add_argument("--issue-label", action="append", default=[], help="Repeat per label")
    parser.add_argument("--mr-title", default="")
    parser.add_argument("--project-path",
                        help="Reviewed project's GitLab path_with_namespace (internal-system check)")
    parser.add_argument("--review-date", help="YYYY-MM-DD; defaults to today in the policy timezone")
    parser.add_argument("--policy", type=Path, default=POLICY_PATH)
    parser.add_argument("--payment-evidence", type=Path,
                        help="Optional JSON file of reviewer-verified facts for one payment event")
    args = parser.parse_args(argv)

    try:
        policy = load_policy(args.policy)
    except RuntimeError as exc:
        print(json.dumps({"gate": "RELEASE-TRACK", "status": "policy_unavailable", "diagnostic": str(exc)}))
        return 2
    try:
        review_date = (
            dt.date.fromisoformat(args.review_date)
            if args.review_date
            else today_in(policy["review_date_timezone"])
        )
    except ValueError as exc:
        print(json.dumps({"gate": "RELEASE-TRACK", "status": "invalid_review_date", "diagnostic": str(exc)}))
        return 2
    payment_context = None
    if args.payment_evidence is not None:
        try:
            payment_context = json.loads(args.payment_evidence.read_text(encoding="utf-8"))
            if not isinstance(payment_context, dict):
                raise ValueError("payment evidence context must be an object")
        except (OSError, ValueError) as exc:
            print(json.dumps({"gate": "RELEASE-TRACK", "status": "invalid_payment_evidence",
                              "diagnostic": str(exc)}))
            return 2
    result = decide(
        policy,
        target_branch=args.target_branch,
        review_date=review_date,
        default_branch=args.default_branch,
        has_master_branch=args.has_master_branch,
        issue_labels=args.issue_label,
        mr_title=args.mr_title,
        payment_context=payment_context,
        project_path=args.project_path,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
