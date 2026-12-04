"""Published ProviderCreate exclusivity, including null and negation failures."""

from __future__ import annotations

import unittest
from copy import deepcopy
from unittest.mock import patch

from user_research.client import AudienceClient, AudienceClientConfig, SafeApiError
from user_research.contract_validation import (
    ContractViolation,
    _document,
    _validate,
    validate_operation_request,
)
from user_research.operations import OPERATION_SPECS, Operation

KEY = "awpk_v2_" + "a" * 26 + "_" + "B" * 43


class ProviderCreateSourceTests(unittest.TestCase):
    def test_published_single_sources_and_null_inactive_sources_are_accepted(self):
        operation = Operation("personal_research_journey_form")
        for source in (
            {"body": {"title": "Study"}},
            {"form_url": "https://form.typeform.com/to/Form123"},
            {"source_research_id": "research_" + "b" * 26},
        ):
            for inactive_null in (False, True):
                body = {"idempotency_key": "exact-one-source", **source}
                if inactive_null:
                    body.update(
                        {
                            name: None
                            for name in ("body", "form_url", "source_research_id")
                            if name not in source
                        }
                    )
                self.assertEqual(validate_operation_request(operation, body), body)

    def test_zero_or_multiple_sources_rejected_before_client_transport(self):
        client = AudienceClient(AudienceClientConfig(personal_api_key=KEY))
        client._verified_context = {"project_id": "kiwibit", "allowed_actions": ["forms.create"]}
        cases = [
            {},
            {"body": None},
            {"form_url": None},
            {"source_research_id": None},
            dict.fromkeys(("body", "form_url", "source_research_id")),
            {"body": {}, "form_url": "https://form.typeform.com/to/Form123"},
            {"body": {}, "source_research_id": "research_" + "b" * 26},
            {
                "form_url": "https://form.typeform.com/to/Form123",
                "source_research_id": "research_" + "b" * 26,
            },
        ]
        with patch.object(client, "_request") as request:
            for source in cases:
                with (
                    self.subTest(source=source),
                    self.assertRaisesRegex(SafeApiError, "invalid_request_schema"),
                ):
                    client.call(
                        Operation("personal_research_journey_form"),
                        path={"research_id": "research_" + "c" * 26},
                        body={"idempotency_key": "source-rejection", **source},
                    )
        request.assert_not_called()

    def test_malformed_negated_request_schema_rejected_before_transport(self):
        client = AudienceClient(AudienceClientConfig(personal_api_key=KEY))
        client._verified_context = {"project_id": "kiwibit", "allowed_actions": ["forms.create"]}
        operation = Operation("personal_research_journey_form")
        document = deepcopy(_document("v3"))
        spec = OPERATION_SPECS[operation]
        schema = document["paths"][spec.path][spec.method.lower()]["requestBody"]["content"][
            "application/json"
        ]["schema"]
        if "$ref" in schema:
            schema = document["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
        schema["not"] = {"const": "different", "type": "unrecognized"}
        with (
            patch("user_research.contract_validation._document", return_value=document),
            patch.object(client, "_request") as request,
            self.assertRaisesRegex(SafeApiError, "invalid_request_schema"),
        ):
            client.call(
                operation,
                path={"research_id": "research_" + "c" * 26},
                body={"idempotency_key": "bad-schema", "body": {}},
            )
        request.assert_not_called()

    def test_not_inverts_only_valid_value_mismatch(self):
        _validate("present", {"not": {"type": "null"}}, {})
        with self.assertRaises(ContractViolation):
            _validate(None, {"not": {"type": "null"}}, {})

    def test_negation_allows_recursive_objects_but_rejects_reference_only_cycles(self):
        document = {
            "components": {
                "schemas": {
                    "Node": {
                        "type": "object",
                        "properties": {"child": {"$ref": "#/components/schemas/Node"}},
                    },
                    "Loop": {"$ref": "#/components/schemas/Loop"},
                }
            }
        }
        with self.assertRaises(ContractViolation):
            _validate({"child": {}}, {"not": {"$ref": "#/components/schemas/Node"}}, document)
        _validate("outside", {"not": {"$ref": "#/components/schemas/Node"}}, document)
        with self.assertRaises(ContractViolation):
            _validate("outside", {"not": {"$ref": "#/components/schemas/Loop"}}, document)

    def test_not_does_not_turn_invalid_schema_or_reference_into_acceptance(self):
        for rejected in (
            False,
            {"$ref": "https://foreign.invalid/schema"},
            {"$ref": "#/components/schemas/Absent"},
            {"type": "unrecognized"},
            {"const": "different", "type": "unrecognized"},
            {"type": "object", "required": ["missing"], "properties": {"bad": False}},
            {
                "required": ["missing"],
                "properties": {"bad": {"$ref": "https://foreign.invalid/schema"}},
            },
            {"anyOf": [{"const": "value"}, {"type": "unrecognized"}]},
            {"anyOf": [{"$ref": "https://foreign.invalid/schema"}]},
        ):
            with self.subTest(schema=rejected), self.assertRaises(ContractViolation):
                _validate("value", {"not": rejected}, {"components": {"schemas": {}}})


if __name__ == "__main__":
    unittest.main()
