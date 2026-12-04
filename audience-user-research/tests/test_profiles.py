"""Real finite-profile checks: exclusion is enforced before any transport."""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from user_research.client import AudienceClient, AudienceClientConfig, SafeApiError
from user_research.operations import OPERATION_SPECS, Operation
from user_research.profiles import (
    BUNDLE_ROOT,
    MAILCHIMP_OPERATIONS,
    load_tool_profiles,
    operation_specs_for_profile,
    validate_profile_bundle,
)

ROOT = Path(__file__).resolve().parents[1]
KEY = "awpk_v2_" + "a" * 26 + "_" + "B" * 43


class ToolProfileTests(unittest.TestCase):
    def client(self, profile="mailchimp-invitation"):
        return AudienceClient(AudienceClientConfig(personal_api_key=KEY, tool_profile=profile))

    def test_full_default_inventory_preserved_and_restricted_is_finite(self):
        self.assertEqual(operation_specs_for_profile(), OPERATION_SPECS)
        selected = operation_specs_for_profile("mailchimp-invitation")
        self.assertEqual({op.value for op in selected}, MAILCHIMP_OPERATIONS)
        self.assertEqual(len(selected), 20)
        discovery = selected[Operation("personal_list_audience_materializations")]
        self.assertEqual(discovery.method, "GET")
        self.assertEqual(discovery.query, ("limit", "cursor"))
        self.assertEqual(discovery.required_action, "audience_sync.materialization.read")
        self.assertLess(len(selected), len(OPERATION_SPECS))
        self.assertIn(Operation("personal_research_journey_response_rate"), selected)
        for excluded in (
            "personal_research_journey_form_publish",
            "personal_research_journey_form_patch",
            "personal_research_journey_idea_summary",
            "personal_voc_execution_start",
            "project_rename_idea",
            "personal_research_journey_responses_csv",
        ):
            self.assertNotIn(Operation(excluded), selected)
        self.assertFalse(any("send" in op.value or "schedule" in op.value for op in selected))

    def test_unknown_profile_rejected_before_transport(self):
        with patch("user_research.client.build_opener") as opener:
            with self.assertRaisesRegex(SafeApiError, "tool_profile_invalid"):
                self.client("skip-missing")
        opener.assert_not_called()

    def test_excluded_operations_cannot_call_or_download_even_with_full_grants(self):
        client = self.client()
        client._verified_context = {
            "project_id": "kiwibit",
            "allowed_actions": ["forms.create", "research.results.read"],
        }
        with patch.object(client, "_request") as request:
            with self.assertRaisesRegex(SafeApiError, "operation_not_allowed"):
                client.call(Operation("personal_research_journey_form_publish"))
            with self.assertRaisesRegex(SafeApiError, "operation_not_allowed"):
                client.download(Operation("personal_research_journey_responses_csv"), "out.csv")
        request.assert_not_called()

    def test_profile_does_not_grant_mailchimp_sync(self):
        client = self.client()
        client._verified_context = {
            "project_id": "kiwibit",
            "allowed_actions": ["research.materialize"],
        }
        with patch.object(client, "_call_with_read_retry") as request:
            with self.assertRaisesRegex(SafeApiError, "operation_not_granted"):
                client.call(
                    Operation("personal_research_journey_operation"),
                    path={"research_id": "research_" + "b" * 26},
                    body={
                        "operation": "sync_mailchimp",
                        "revision": 1,
                        "idempotency_key": "mailchimp-profile-0001",
                        "source_materialization_run_id": "run-0001",
                        "expected_count": 1,
                    },
                )
        request.assert_not_called()

    def test_required_form_query_is_published_and_enforced(self):
        records = load_tool_profiles()["profiles"]["mailchimp-invitation"]["operations"]
        rate = next(item for item in records if item["name"].endswith("response_rate"))
        self.assertEqual(rate["required_query"], ["form_id"])
        self.assertEqual(rate["fixed_query"], {})
        client = self.client()
        client._verified_context = {
            "project_id": "kiwibit",
            "allowed_actions": ["research.results.read"],
        }
        with patch.object(client, "_request") as request:
            with self.assertRaisesRegex(SafeApiError, "invalid_query_parameters"):
                client.call(
                    Operation("personal_research_journey_response_rate"),
                    path={"research_id": "research_" + "b" * 26},
                )
        request.assert_not_called()

    def test_manifest_cannot_expand_or_drop_or_change_selected_authority(self):
        original = load_tool_profiles()
        cases = []
        value = copy.deepcopy(original)
        value["profiles"]["skip-missing"] = value["profiles"]["mailchimp-invitation"]
        cases.append(value)
        value = copy.deepcopy(original)
        value["profiles"]["mailchimp-invitation"]["operations"].pop()
        cases.append(value)
        for field, changed in (
            ("path", "/send"),
            ("required_query", []),
            ("fixed_query", {"form_id": "foreign"}),
        ):
            value = copy.deepcopy(original)
            rate = next(
                item
                for item in value["profiles"]["mailchimp-invitation"]["operations"]
                if item["name"].endswith("response_rate")
            )
            rate[field] = changed
            cases.append(value)
        value = copy.deepcopy(original)
        value["schema_version"] = True
        cases.append(value)
        for value in cases:
            with patch("user_research.profiles.resources.files") as resource:
                resource.return_value.joinpath.return_value.read_text.return_value = json.dumps(
                    value
                )
                with self.assertRaisesRegex(ValueError, "invalid_tool_profile_manifest"):
                    load_tool_profiles()

    def test_canonical_bundle_hashes_reject_tampered_prompt(self):
        validate_profile_bundle(ROOT)
        with tempfile.TemporaryDirectory() as directory:
            import shutil

            root = Path(directory)
            shutil.copytree(ROOT / BUNDLE_ROOT, root / BUNDLE_ROOT)
            prompt = root / BUNDLE_ROOT / "PROFILE.md"
            prompt.write_text(prompt.read_text() + "\nAdditional authority\n")
            with self.assertRaisesRegex(ValueError, "tool_profile_bundle_drift"):
                validate_profile_bundle(root)

    def test_cli_profile_capabilities_and_excluded_command_do_not_construct_client(self):
        from user_research.cli import main

        with (
            patch.dict("os.environ", {}, clear=True),
            patch("user_research.cli.AudienceClient") as client,
        ):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["--profile", "mailchimp-invitation", "capabilities"]), 0)
            self.assertEqual(set(json.loads(output.getvalue())["operations"]), MAILCHIMP_OPERATIONS)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    main(
                        [
                            "--profile",
                            "mailchimp-invitation",
                            "personal_research_journey_form_publish",
                            "--request-stdin",
                        ]
                    ),
                    2,
                )
            client.assert_not_called()

    def test_restricted_client_existing_research_mc_flow_uses_only_profile_routes(self):
        spec = importlib.util.spec_from_file_location(
            "profile_loopback_fixture", ROOT / "tests/test_token_only_journey.py"
        )
        assert spec is not None and spec.loader is not None
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        platform = fixture._Platform("happy")
        server = fixture._Server(platform)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            client = AudienceClient(
                AudienceClientConfig(
                    personal_api_key=KEY,
                    base_url=f"http://127.0.0.1:{server.server_port}",
                    allow_localhost_http=True,
                    tool_profile="mailchimp-invitation",
                )
            )
            client.verify_self_context()
            path = {"project_id": fixture.PROJECT, "research_id": fixture.RESEARCH}
            queued = client.call(
                Operation("personal_research_journey_operation"),
                path=path,
                body={
                    "operation": "materialize",
                    "revision": 1,
                    "idempotency_key": "profile-materialize-1",
                    "approved_selection_id": fixture.SELECTION,
                    "expected_count": 1,
                },
            )
            self.assertEqual(queued["state"], "queued")
            for _ in range(2):
                client.call(Operation("personal_research_journey_status"), path=path)
            sync = client.call(
                Operation("personal_research_journey_operation"),
                path=path,
                body={
                    "operation": "sync_mailchimp",
                    "revision": 1,
                    "idempotency_key": "profile-sync-0001",
                    "source_materialization_run_id": fixture.RUN_ID,
                    "expected_count": 1,
                },
            )
            self.assertEqual(sync["operation"], "sync_mailchimp")
            for _ in range(2):
                status = client.call(Operation("personal_research_journey_status"), path=path)
            self.assertTrue(any(r["state"] == "succeeded" for r in status["requests"]))
            draft = client.call(
                Operation("personal_research_journey_campaign_draft"),
                path=path,
                body={
                    "revision": 1,
                    "idempotency_key": "profile-draft-0001",
                    "source_materialization_run_id": fixture.RUN_ID,
                    "body": {
                        "name": "Study",
                        "subject": "Study invitation",
                        "htmlContent": '<a href="{{ contact.SURVEY_URL }}">Study</a>',
                    },
                },
            )
            self.assertEqual(draft["source_materialization_run_id"], fixture.RUN_ID)
            self.assertTrue(platform.campaign_created)
            self.assertNotIn("sync_brevo", platform.operations)
            self.assertFalse(any("send" in op or "voc" in op for op in platform.operations))
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=2)

    def test_manifest_generator_is_deterministic(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/update_tool_profiles.py"), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
