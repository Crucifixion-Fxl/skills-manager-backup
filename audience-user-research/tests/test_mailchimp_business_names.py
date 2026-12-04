"""Research naming through the fixed client, with no provider writes or fallback."""

from __future__ import annotations

import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from user_research import AudienceClient, AudienceClientConfig, Operation, SafeApiError

KEY = "awpk_v2_" + "a" * 26 + "_" + "B" * 43
RESEARCH = "research_" + "b" * 26
BINDING = "pbr_" + "a" * 64
NAME = "\u65b0\u54c1\u4f53\u9a8c\u7528\u6237"
SYNC = Operation("personal_research_journey_operation")
STATUS = Operation("personal_research_journey_status")
CAPABILITIES = Operation("personal_research_query_capabilities")


class MailchimpBusinessNameTests(unittest.TestCase):
    def client(self, profile: str = "full") -> AudienceClient:
        client = AudienceClient(AudienceClientConfig(personal_api_key=KEY, tool_profile=profile))
        client._verified_context = {
            "project_id": "kiwibit",
            "binding_revision": BINDING,
            "allowed_actions": [
                "audience_sync.request",
                "research.materialize",
                "research.prepare",
                "research.results.read",
            ],
        }
        return client

    def request(self) -> dict:
        return {
            "operation": "sync_mailchimp",
            "revision": 1,
            "idempotency_key": "research-naming-0001",
            "source_materialization_run_id": "run-0001",
            "expected_count": 1,
            "segment_name": NAME,
        }

    def operation_result(self) -> dict:
        return {
            "project_id": "kiwibit",
            "binding_revision": BINDING,
            "request_id": "request-1",
            "operation": "sync_mailchimp",
            "revision": 1,
            "state": "queued",
            "expected_count": 1,
            "source_materialization_run_id": "run-0001",
        }

    def capabilities_result(self, **fields) -> dict:
        return {
            "project_id": "kiwibit",
            "binding_revision": BINDING,
            "enabled": True,
            "resource": {
                "registry_version": "registry-1",
                "registry_digest": "a" * 64,
                "structured_criteria_available": True,
                "relations": [],
                "edges": [],
            },
            **fields,
        }

    def test_both_profiles_preserve_explicit_name_in_one_platform_post(self) -> None:
        for profile in ("full", "mailchimp-invitation"):
            with self.subTest(profile=profile):
                client = self.client(profile)
                with patch.object(
                    client._opener,
                    "open",
                    return_value=io.BytesIO(json.dumps(self.operation_result()).encode()),
                ) as opened:
                    result = client.call(SYNC, path={"research_id": RESEARCH}, body=self.request())
                self.assertEqual(result["state"], "queued")
                self.assertEqual(opened.call_count, 1)
                request = opened.call_args.args[0]
                self.assertEqual(request.method, "POST")
                self.assertIn("/research/" + RESEARCH + "/journey/operations", request.full_url)
                self.assertEqual(json.loads(request.data)["segment_name"], NAME)

    def test_both_profiles_leave_unrequested_name_absent(self) -> None:
        for profile in ("full", "mailchimp-invitation"):
            with self.subTest(profile=profile):
                client = self.client(profile)
                body = self.request()
                body.pop("segment_name")
                with patch.object(
                    client._opener,
                    "open",
                    return_value=io.BytesIO(json.dumps(self.operation_result()).encode()),
                ) as opened:
                    client.call(SYNC, path={"research_id": RESEARCH}, body=body)
                self.assertEqual(opened.call_count, 1)
                submitted = json.loads(opened.call_args.args[0].data)
                self.assertEqual(submitted, body)
                self.assertNotIn("segment_name", submitted)

    def test_draft_readiness_and_research_naming_are_independent_in_both_profiles(self) -> None:
        for profile in ("full", "mailchimp-invitation"):
            for naming in (False, True):
                for draft, reason in ((True, None), (False, "research_mailchimp_token_missing")):
                    with self.subTest(profile=profile, naming=naming, draft=draft):
                        client = self.client(profile)
                        response = self.capabilities_result(
                            mailchimp_draft_available=draft,
                            mailchimp_unavailable_reason=reason,
                        )
                        response["resource"]["mailchimp_business_name_available"] = naming
                        with patch.object(client, "_request", return_value=response):
                            result = client.call(CAPABILITIES)
                        self.assertEqual(result, response)
                        self.assertIs(result["mailchimp_draft_available"], draft)
                        self.assertIs(
                            result["resource"]["mailchimp_business_name_available"], naming
                        )
                        self.assertEqual(result["mailchimp_unavailable_reason"], reason)

    def test_draft_capability_fields_do_not_relax_schema_or_project_binding(self) -> None:
        for profile in ("full", "mailchimp-invitation"):
            for invalid in (
                {"mailchimp_draft_available": "true"},
                {"mailchimp_draft_available": 1},
                {"mailchimp_unavailable_reason": {}},
                {"unexpected_sender_override": "foreign"},
                {"project_id": "viconature"},
                {"binding_revision": "pbr_" + "b" * 64},
            ):
                with self.subTest(profile=profile, invalid=invalid):
                    client = self.client(profile)
                    response = self.capabilities_result(
                        mailchimp_draft_available=True,
                        mailchimp_unavailable_reason=None,
                    )
                    response.update(invalid)
                    with patch.object(client, "_request", return_value=response):
                        with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                            client.call(CAPABILITIES)

    def test_invalid_name_type_or_length_is_rejected_before_transport(self) -> None:
        for name in (42, [], "", "x" * 101):
            with self.subTest(name_type=type(name).__name__, length=len(str(name))):
                client = self.client()
                with patch.object(client._opener, "open") as opened:
                    with self.assertRaisesRegex(SafeApiError, "invalid_request_schema"):
                        client.call(
                            SYNC,
                            path={"research_id": RESEARCH},
                            body={**self.request(), "segment_name": name},
                        )
                opened.assert_not_called()

    def test_naming_error_is_not_retried_without_name(self) -> None:
        for code in ("research_mailchimp_business_name_disabled", "mailchimp_name_conflict"):
            with self.subTest(code=code):
                client = self.client()
                failure = HTTPError(
                    "https://example.invalid",
                    409,
                    "conflict",
                    {},
                    io.BytesIO(json.dumps({"detail": {"code": code}}).encode()),
                )
                with patch.object(client._opener, "open", side_effect=failure) as opened:
                    with self.assertRaisesRegex(SafeApiError, code):
                        client.call(SYNC, path={"research_id": RESEARCH}, body=self.request())
                self.assertEqual(opened.call_count, 1)
                self.assertEqual(json.loads(opened.call_args.args[0].data)["segment_name"], NAME)

    def test_both_profiles_accept_live_naming_capability_and_legacy_absence(self) -> None:
        resource = {
            "registry_version": "registry-1",
            "registry_digest": "a" * 64,
            "structured_criteria_available": True,
            "relations": [],
            "edges": [],
        }
        for profile in ("full", "mailchimp-invitation"):
            for fields in (
                {},
                {"mailchimp_business_name_available": False},
                {"mailchimp_business_name_available": True},
            ):
                with self.subTest(profile=profile, fields=fields):
                    client = self.client(profile)
                    response = {
                        "project_id": "kiwibit",
                        "binding_revision": BINDING,
                        "enabled": True,
                        "resource": {**resource, **fields},
                    }
                    with patch.object(client, "_request", return_value=response):
                        result = client.call(CAPABILITIES)
                    self.assertEqual(result, response)

    def test_both_profiles_read_exact_success_name_link_and_old_receipts(self) -> None:
        link = "https://us1.admin.mailchimp.com/lists/segments/view-members?id=456&segment_id=123"
        for profile in ("full", "mailchimp-invitation"):
            for new_fields in (
                {},
                {"segment_name": None, "provider_resource_url": None},
                {"segment_name": NAME, "provider_resource_url": link},
            ):
                with self.subTest(profile=profile, fields=new_fields):
                    client = self.client(profile)
                    response = {
                        "project_id": "kiwibit",
                        "binding_revision": BINDING,
                        "enabled": True,
                        "research_id": RESEARCH,
                        "revision": 1,
                        "requests": [],
                        "bindings": [],
                        "receipts": [
                            {
                                "request_id": "request-1",
                                "operation": "sync_mailchimp",
                                "revision": 1,
                                "state": "succeeded",
                                "provider_kind": "mailchimp",
                                "static_segment_id": "123",
                                "source_materialization_run_id": "run-0001",
                                "eligible_count": 1,
                                "archived_count": 0,
                                "restored_count": 1,
                                **new_fields,
                            }
                        ],
                    }
                    with patch.object(client, "_request", return_value=response):
                        result = client.call(STATUS, path={"research_id": RESEARCH})
                    self.assertEqual(result, response)
                    self.assertEqual(result["receipts"][0]["restored_count"], 1)
