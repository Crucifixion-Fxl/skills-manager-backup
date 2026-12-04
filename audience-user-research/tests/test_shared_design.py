"""Shared design tools preserve target authority and complete branching semantics."""

from __future__ import annotations

import io
import json
import unittest
from copy import deepcopy
from unittest.mock import patch
from urllib.error import HTTPError

from user_research import AudienceClient, AudienceClientConfig, Operation, SafeApiError
from user_research.cli import _project_cli_result
from user_research.contract_validation import ContractViolation, validate_operation_request
from user_research.profiles import operation_specs_for_profile

KEY = "awpk_v2_" + "a" * 26 + "_" + "B" * 43
REVISION = "pbr_" + "a" * 64
VERSION = "b" * 64
SOURCE = {"source_project_id": "viohome", "source_research_id": "research_" + "a" * 26}
DETAIL = "personal_research_designs_detail"
LIST = "personal_research_designs_list"
LOGIC = [
    {
        "type": "field",
        "ref": "question_1",
        "actions": [
            {
                "action": "jump",
                "details": {"to": {"type": "field", "value": "question_2"}},
                "condition": {
                    "op": "is",
                    "vars": [
                        {"type": "field", "value": "question_1"},
                        {"type": "choice", "value": "yes"},
                    ],
                },
            }
        ],
    }
]
DESIGN = {
    "title": "Original",
    "fields": [
        {
            "type": "multiple_choice",
            "ref": "question_1",
            "title": "Original question",
            "properties": {"choices": [{"label": "Yes", "ref": "yes"}]},
        },
        {"type": "short_text", "ref": "question_2", "title": "Why?"},
    ],
    "logic": LOGIC,
    "welcome_screens": [],
    "thankyou_screens": [],
}
RESPONSE = {
    "project_id": "viconature",
    "binding_revision": REVISION,
    **SOURCE,
    "title": "Original",
    "purpose": "Understand the product",
    "design_version": VERSION,
    "design": DESIGN,
}


class SharedDesignTests(unittest.TestCase):
    def client(self, grants=None):
        client = AudienceClient(
            AudienceClientConfig(
                base_url="http://127.0.0.1:1", personal_api_key=KEY, allow_localhost_http=True
            )
        )
        client._verified_context = {
            "project_id": "viconature",
            "binding_revision": REVISION,
            "allowed_actions": grants if grants is not None else ["forms.read"],
        }
        return client

    def test_both_profiles_add_only_two_read_only_tools(self):
        for profile in ("full", "mailchimp-invitation"):
            selected = operation_specs_for_profile(profile)
            designs = {
                op.value: spec for op, spec in selected.items() if "/research-designs" in spec.path
            }
            self.assertEqual(set(designs), {LIST, DETAIL})
            self.assertTrue(all(spec.method == "GET" for spec in designs.values()))
            self.assertTrue(all(spec.required_action == "forms.read" for spec in designs.values()))

    def test_read_requires_read_grant_and_forbids_body(self):
        client = self.client([])
        with patch.object(client._opener, "open") as opened:
            with self.assertRaisesRegex(SafeApiError, "operation_not_granted"):
                client.call(Operation(DETAIL), path=SOURCE)
            opened.assert_not_called()
        for name in (LIST, DETAIL):
            with self.assertRaises(ContractViolation):
                validate_operation_request(Operation(name), {"source_project_id": "other"})

    def test_source_project_cannot_replace_authenticated_target(self):
        client = self.client()
        with patch.object(client._opener, "open") as opened:
            with self.assertRaisesRegex(SafeApiError, "project_binding_mismatch"):
                client.call(Operation(DETAIL), path={"project_id": "viohome", **SOURCE})
            opened.assert_not_called()

    def test_read_complete_design_without_write_grants_or_provider_transport(self):
        client = self.client()
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(RESPONSE).encode())
        ) as opened:
            result = client.call(Operation(DETAIL), path=SOURCE)
        self.assertEqual(result, RESPONSE)
        request = opened.call_args.args[0]
        self.assertIn("/projects/viconature/research-designs/viohome/research_", request.full_url)
        self.assertEqual(request.get_method(), "GET")
        self.assertIsNone(request.data)
        self.assertEqual(opened.call_count, 1)

    def test_read_rejects_source_target_or_revision_mismatch(self):
        for update in (
            {"source_project_id": "other"},
            {"source_research_id": "research_" + "f" * 26},
            {"project_id": "viohome"},
            {"binding_revision": "pbr_" + "f" * 64},
        ):
            client = self.client()
            with patch.object(
                client._opener,
                "open",
                return_value=io.BytesIO(json.dumps({**RESPONSE, **update}).encode()),
            ):
                with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                    client.call(Operation(DETAIL), path=SOURCE)

    def test_unsupported_route_never_falls_back_or_switches_keys(self):
        client = self.client()
        error = HTTPError(
            "http://127.0.0.1:1",
            404,
            "Unavailable",
            {},
            io.BytesIO(b'{"detail":{"code":"not_found"}}'),
        )
        with patch.object(client._opener, "open", side_effect=error) as opened:
            with self.assertRaises(SafeApiError):
                client.call(Operation(DETAIL), path=SOURCE)
            self.assertEqual(opened.call_count, 1)

    def test_design_cli_projection_keeps_logic_without_provider_metadata(self):
        result = deepcopy(RESPONSE)
        result["design"].update(
            hidden=["uid"], settings={"tracking": "secret"}, url="https://provider.test/source"
        )
        result["design"]["fields"][0]["id"] = "provider-id"
        original = deepcopy(result)
        projected = _project_cli_result(Operation(DETAIL), result)
        self.assertEqual(projected["design"], DESIGN)
        self.assertEqual(projected["design_version"], VERSION)
        self.assertEqual(projected["source_project_id"], "viohome")
        self.assertEqual(result, original)

    def test_read_library_pagination_preserves_exact_source_ids(self):
        client = self.client()
        response = {
            "project_id": "viconature",
            "binding_revision": REVISION,
            "items": [{**SOURCE, "title": "Existing design"}],
            "limit": 1,
            "offset": 0,
            "has_more": True,
        }
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(response).encode())
        ) as opened:
            result = client.call(Operation(LIST), query={"limit": "1", "offset": "0"})
        self.assertEqual(result["items"], response["items"])
        self.assertTrue(result["has_more"])
        self.assertIn(
            "projects/viconature/research-designs?limit=1&offset=0",
            opened.call_args.args[0].full_url,
        )

    def test_static_design_text_is_not_redacted_by_recipient_scrubber(self):
        result = deepcopy(RESPONSE)
        text = "Questions? Contact research@example.com; guide: https://example.com/guide"
        result["design"]["fields"][0]["title"] = text
        result["purpose"] = text
        projected = _project_cli_result(Operation(DETAIL), result)
        self.assertEqual(projected["design"]["fields"][0]["title"], text)
        self.assertEqual(projected["purpose"], text)

    def test_projected_design_uses_existing_native_form_create_body(self):
        projected = _project_cli_result(Operation(DETAIL), RESPONSE)
        request = {"idempotency_key": "confirmed-target-form", "body": projected["design"]}
        self.assertEqual(
            validate_operation_request(Operation("personal_research_journey_form"), request),
            request,
        )
        self.assertEqual(request["body"]["logic"], LOGIC)
        self.assertNotIn("source_research_id", request)
        self.assertNotIn("form_url", request)

    def test_matrix_row_without_type_preserves_refs_and_choices(self):
        result = deepcopy(RESPONSE)
        matrix = {
            "type": "matrix",
            "ref": "matrix_1",
            "title": "Rate these experiences",
            "properties": {
                "fields": [
                    {
                        "ref": "row_1",
                        "title": "Setup",
                        "properties": {
                            "choices": [
                                {"ref": "poor", "label": "Poor"},
                                {"ref": "good", "label": "Good"},
                            ]
                        },
                    }
                ]
            },
        }
        result["design"]["fields"] = [matrix]
        projected = _project_cli_result(Operation(DETAIL), result)
        self.assertEqual(projected["design"]["fields"], [matrix])
        request = {"idempotency_key": "confirmed-matrix-copy", "body": projected["design"]}
        self.assertEqual(
            validate_operation_request(Operation("personal_research_journey_form"), request),
            request,
        )
