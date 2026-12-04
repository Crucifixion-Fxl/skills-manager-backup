"""Finite reviewed tool profiles; selection never creates API authority."""

from __future__ import annotations

import hashlib
import json
import re
from importlib import resources
from pathlib import Path
from typing import Any

from .allowlist import load_bundled_document
from .operations import OPERATION_SPECS, Operation

MAILCHIMP_PROFILE = "mailchimp-invitation"
PROFILE_NAMES = ("full", MAILCHIMP_PROFILE)
BUNDLE_ROOT = "profiles/mailchimp-invitation"
BUNDLE_FILES = (
    "PROFILE.md",
    "agents/openai.yaml",
    "references/platform-api.md",
    "references/runtime-guidance.md",
)
MAILCHIMP_OPERATIONS = frozenset(
    {
        "get_project_personal_key_context",
        "personal_research_designs_list",
        "personal_research_designs_detail",
        "personal_idea_list",
        "personal_idea_create",
        "personal_idea_get",
        "personal_research_journey_create",
        "personal_research_journey_list",
        "personal_research_readiness",
        "personal_research_query_capabilities",
        "personal_research_prepare_selection",
        "personal_list_audience_materializations",
        "personal_research_journey_status",
        "personal_research_journey_operation",
        "personal_research_journey_form",
        "personal_research_journey_links",
        "personal_research_journey_campaign_draft",
        "personal_research_journey_aggregate",
        "personal_research_journey_responses",
        "personal_research_journey_response_rate",
    }
)


def profile_operation_records() -> list[dict[str, Any]]:
    """Publish exact routes and query semantics from the reviewed API registry."""
    records = []
    documents = {}
    for name in sorted(MAILCHIMP_OPERATIONS):
        spec = OPERATION_SPECS[Operation(name)]
        if spec.contract_version not in documents:
            documents[spec.contract_version] = load_bundled_document(spec.contract_version)
        document = documents[spec.contract_version]
        item = document["paths"][spec.path]
        operation = item[spec.method.lower()]
        required = sorted(
            parameter["name"]
            for source in (item, operation)
            for parameter in source.get("parameters", [])
            if parameter.get("in") == "query" and parameter.get("required") is True
        )
        records.append(
            {
                "name": name,
                "method": spec.method,
                "path": spec.path,
                "operation_id": spec.operation_id,
                "contract_version": spec.contract_version,
                "query": sorted(spec.query),
                "required_query": required,
                "fixed_query": {},
                "required_action": spec.required_action,
                "response_mode": spec.response_mode,
            }
        )
    return records


def load_tool_profiles() -> dict[str, Any]:
    """Reject unknown profiles and altered route selections, including removals."""
    resource = resources.files("user_research").joinpath("contracts", "tool-profiles.json")
    try:
        content = resource.read_text(encoding="utf-8")
    except FileNotFoundError:
        content = (Path(__file__).resolve().parents[2] / "contracts/tool-profiles.json").read_text(
            encoding="utf-8"
        )
    try:
        document = json.loads(content)
        if set(document) != {"schema_version", "default_profile", "profiles"}:
            raise ValueError
        if (
            type(document["schema_version"]) is not int
            or document["schema_version"] != 1
            or document["default_profile"] != "full"
        ):
            raise ValueError
        if set(document["profiles"]) != {MAILCHIMP_PROFILE}:
            raise ValueError
        profile = document["profiles"][MAILCHIMP_PROFILE]
        if set(profile) != {"contract_revision", "bundle_root", "bundle_files", "operations"}:
            raise ValueError
        if (
            profile["contract_revision"] != "user-research-project-v3"
            or profile["bundle_root"] != BUNDLE_ROOT
            or profile["operations"] != profile_operation_records()
            or set(profile["bundle_files"]) != set(BUNDLE_FILES)
            or any(
                not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None
                for value in profile["bundle_files"].values()
            )
        ):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("invalid_tool_profile_manifest") from None
    return document


def operation_specs_for_profile(profile: str = "full") -> dict:
    if profile not in PROFILE_NAMES:
        raise ValueError("unknown_tool_profile")
    if profile == "full":
        return dict(OPERATION_SPECS)
    load_tool_profiles()
    return {op: spec for op, spec in OPERATION_SPECS.items() if op.value in MAILCHIMP_OPERATIONS}


def validate_profile_bundle(source_root: Path) -> None:
    """Validate canonical prompt bytes before importing, never relax route checks."""
    profile = load_tool_profiles()["profiles"][MAILCHIMP_PROFILE]
    root = source_root / BUNDLE_ROOT
    if root.is_symlink():
        raise ValueError("tool_profile_bundle_drift")
    actual_files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual_files != set(BUNDLE_FILES):
        raise ValueError("tool_profile_bundle_drift")
    for relative, expected in profile["bundle_files"].items():
        path = root / relative
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("tool_profile_bundle_drift")
