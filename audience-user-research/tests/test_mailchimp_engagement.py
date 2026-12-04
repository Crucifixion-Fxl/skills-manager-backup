"""Project engagement commands stay read-only and independently authorized."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from unittest.mock import patch

from user_research import AudienceClient, AudienceClientConfig, Operation, SafeApiError
from user_research.cli import _scrub_sensitive, main
from user_research.operations import HOST_ATTACHMENT_OPERATIONS, OPERATION_SPECS
from user_research.profiles import MAILCHIMP_OPERATIONS

KEY = "awpk_v2_" + "a" * 26 + "_" + "B" * 43
REVISION = "pbr_" + "a" * 64
CONTEXT = {
    "project_id": "kiwibit",
    "binding_revision": REVISION,
    "credential_profile": "user_research",
    "allowed_actions": ["research.results.read"],
}
PREFIX = "/api/platform/v3/projects/{project_id}/providers/mailchimp"
ROUTES = {
    "project_mailchimp_engagement_capabilities": "/engagement-capabilities",
    "project_mailchimp_engagement_campaigns": "/campaigns",
    "project_mailchimp_engagement_report": "/campaigns/{campaign_id}/report",
    "project_mailchimp_engagement_links": "/campaigns/{campaign_id}/links",
    "project_mailchimp_engagement_contact_activity": (
        "/campaigns/{campaign_id}/contacts/{subscriber_hash}/activity"
    ),
}


class MailchimpEngagementTests(unittest.TestCase):
    def client(self, *, profile="full", context=None):
        client = AudienceClient(AudienceClientConfig(personal_api_key=KEY, tool_profile=profile))
        client._verified_context = dict(CONTEXT if context is None else context)
        return client

    def test_exact_get_inventory_and_invitation_profile_is_unchanged(self):
        self.assertEqual(len(MAILCHIMP_OPERATIONS), 20)
        for name, suffix in ROUTES.items():
            operation = Operation(name)
            spec = OPERATION_SPECS[operation]
            self.assertEqual(spec.method, "GET")
            self.assertEqual(spec.path, PREFIX + suffix)
            self.assertEqual(spec.operation_id, name)
            self.assertEqual(spec.required_action, "research.results.read")
            self.assertFalse(spec.effect)
            self.assertNotIn(operation, HOST_ATTACHMENT_OPERATIONS)
            self.assertNotIn(name, MAILCHIMP_OPERATIONS)

    def test_commands_are_listed_only_for_full_profile_without_credentials(self):
        for profile in ("full", "mailchimp-invitation"):
            with (
                patch.dict("os.environ", {}, clear=True),
                contextlib.redirect_stdout(io.StringIO()) as output,
            ):
                self.assertEqual(main(["--profile", profile, "capabilities"]), 0)
            available = json.loads(output.getvalue())["operations"]
            for name in ROUTES:
                self.assertEqual(name in available, profile == "full")

    def test_same_key_research_grant_required_before_transport(self):
        for name in ROUTES:
            client = self.client(context={**CONTEXT, "allowed_actions": []})
            with self.subTest(name=name), patch.object(client._opener, "open") as opened:
                with self.assertRaisesRegex(SafeApiError, "operation_not_granted"):
                    client.call(Operation(name))
                opened.assert_not_called()

    def test_cross_project_and_invitation_profile_stop_before_transport(self):
        for name in ROUTES:
            for profile, code in (
                ("full", "project_binding_mismatch"),
                ("mailchimp-invitation", "operation_not_allowed"),
            ):
                client = self.client(profile=profile)
                with (
                    self.subTest(name=name, profile=profile),
                    patch.object(client._opener, "open") as opened,
                ):
                    with self.assertRaisesRegex(SafeApiError, code):
                        client.call(Operation(name), path={"project_id": "vicohome"})
                    opened.assert_not_called()

    def test_invalid_page_or_unknown_selector_does_not_probe_capabilities(self):
        cases = [
            ("project_mailchimp_engagement_campaigns", {}, {"count": "101"}),
            ("project_mailchimp_engagement_campaigns", {}, {"offset": "10001"}),
            ("project_mailchimp_engagement_campaigns", {}, {"list_id": "foreign-list"}),
            ("project_mailchimp_engagement_links", {"campaign_id": "abc123"}, {"offset": "-1"}),
            (
                "project_mailchimp_engagement_report",
                {"campaign_id": "abc123"},
                {"filter_bots": "true"},
            ),
            (
                "project_mailchimp_engagement_contact_activity",
                {"campaign_id": "abc123", "subscriber_hash": "not-an-email-hash"},
                {},
            ),
        ]
        for name, path, query in cases:
            client = self.client()
            with (
                self.subTest(name=name, query=query),
                patch.object(client._opener, "open") as opened,
            ):
                with self.assertRaisesRegex(SafeApiError, "invalid_(path|query)_parameters"):
                    client.call(Operation(name), path=path, query=query)
                opened.assert_not_called()

    def capability(self, *, contact=False):
        return {
            "project_id": CONTEXT["project_id"],
            "binding_revision": REVISION,
            "observed_at": "2026-12-02T00:00:00Z",
            "aggregate_available": True,
            "links_available": True,
            "contact_activity_available": contact,
            "unavailable_reason": None,
        }

    def report(self):
        return {
            "project_id": CONTEXT["project_id"],
            "binding_revision": REVISION,
            "observed_at": "2026-12-02T00:00:00Z",
            "campaign_id": "abc123",
            "campaign": {"campaign_id": "abc123", "status": "sent"},
            "availability": "available",
            "metrics": {
                "emails_sent": 10,
                "clicks_total": 8,
                "unique_link_clicks": 6,
                "unique_clicking_contacts": 4,
                "unique_opens": None,
            },
        }

    def test_unknown_metrics_and_distinct_click_measures_roundtrip(self):
        client = self.client()
        response = self.report()
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(response).encode())
        ) as opened:
            self.assertEqual(
                client.call(
                    Operation("project_mailchimp_engagement_report"),
                    path={"campaign_id": "abc123"},
                ),
                response,
            )
        request = opened.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertTrue(
            request.full_url.endswith("/kiwibit/providers/mailchimp/campaigns/abc123/report")
        )
        self.assertIsNone(request.data)

    def test_links_preserve_safe_labels_filter_and_partial_page(self):
        client = self.client()
        response = {
            "project_id": CONTEXT["project_id"],
            "binding_revision": REVISION,
            "observed_at": "2026-12-02T00:00:00Z",
            "campaign_id": "abc123",
            "availability": "available",
            "links": [
                {
                    "link_id": "link123",
                    "link_reference": "opaque-link-reference",
                    "display_url": "https://example.com",
                    "clicks_total": 8,
                    "unique_clicks": 6,
                }
            ],
            "total_items": 2,
            "count": 1,
            "offset": 0,
            "has_more": True,
            "filter_bots": True,
        }
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(response).encode())
        ) as opened:
            self.assertEqual(
                client.call(
                    Operation("project_mailchimp_engagement_links"),
                    path={"campaign_id": "abc123"},
                    query={"count": "1", "offset": "0", "filter_bots": "true"},
                ),
                response,
            )
        request = opened.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertTrue(request.full_url.endswith("/links?count=1&offset=0&filter_bots=true"))
        self.assertEqual(opened.call_count, 1)

    def test_foreign_project_revision_or_campaign_response_is_rejected(self):
        variants = []
        for key, value in (
            ("project_id", "vicohome"),
            ("binding_revision", "pbr_" + "b" * 64),
            ("campaign_id", "foreign"),
            ("campaign", {"campaign_id": "foreign", "status": "sent"}),
        ):
            variants.append({**self.report(), key: value})
        for response in variants:
            client = self.client()
            with (
                self.subTest(response=response),
                patch.object(
                    client._opener, "open", return_value=io.BytesIO(json.dumps(response).encode())
                ),
            ):
                with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                    client.call(
                        Operation("project_mailchimp_engagement_report"),
                        path={"campaign_id": "abc123"},
                    )

    def test_contact_default_off_requires_same_destination_capability_before_contact_http(self):
        client = self.client()
        with patch.object(
            client._opener,
            "open",
            return_value=io.BytesIO(json.dumps(self.capability()).encode()),
        ) as opened:
            with self.assertRaisesRegex(SafeApiError, "mailchimp_contact_activity_unavailable"):
                client.call(
                    Operation("project_mailchimp_engagement_contact_activity"),
                    path={"campaign_id": "abc123", "subscriber_hash": "b" * 32},
                    query={"destination_id": "mailchimp-main"},
                )
        opened.assert_called_once()
        request = opened.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertTrue(
            request.full_url.endswith("/engagement-capabilities?destination_id=mailchimp-main")
        )
        self.assertNotIn("b" * 32, request.full_url)

    def test_contact_explicit_grant_permits_only_bounded_safe_activity(self):
        client = AudienceClient(AudienceClientConfig(personal_api_key=KEY))
        activity = {
            "project_id": CONTEXT["project_id"],
            "binding_revision": REVISION,
            "observed_at": "2026-12-02T00:00:00Z",
            "campaign_id": "abc123",
            "availability": "available",
            "activity": [{"action": "open", "timestamp": "2026-12-01T12:00:00Z"}],
            "count": 1,
            "offset": 0,
            "returned_activity_items": 1,
            "has_more_returned_items": False,
        }
        with patch.object(
            client._opener,
            "open",
            side_effect=[
                io.BytesIO(json.dumps(value).encode())
                for value in (CONTEXT, self.capability(contact=True), activity)
            ],
        ) as opened:
            self.assertEqual(client.verify_self_context(), CONTEXT)
            result = client.call(
                Operation("project_mailchimp_engagement_contact_activity"),
                path={"campaign_id": "abc123", "subscriber_hash": "b" * 32},
                query={"count": "1", "offset": "0"},
            )
        self.assertEqual(result, activity)
        self.assertEqual(opened.call_count, 3)
        requests = [call.args[0] for call in opened.call_args_list]
        self.assertTrue(all(request.get_method() == "GET" for request in requests))
        self.assertTrue(
            all(request.get_header("Authorization") == "Bearer " + KEY for request in requests)
        )
        self.assertTrue(requests[0].full_url.endswith("/api/platform/v3/personal-key"))
        self.assertTrue(requests[1].full_url.endswith("/engagement-capabilities"))
        self.assertTrue(
            requests[2].full_url.endswith("/contacts/" + "b" * 32 + "/activity?count=1&offset=0")
        )
        self.assertNotIn("subscriber_hash", json.dumps(result))

    def test_unsafe_activity_provider_passthrough_is_rejected(self):
        client = self.client()
        unsafe = {
            "project_id": CONTEXT["project_id"],
            "binding_revision": REVISION,
            "observed_at": "2026-12-02T00:00:00Z",
            "campaign_id": "abc123",
            "availability": "available",
            "activity": [],
            "count": 1,
            "offset": 0,
            "returned_activity_items": 0,
            "has_more_returned_items": False,
            "email_address": "contact@example.com",
        }
        with patch.object(
            client._opener,
            "open",
            side_effect=[
                io.BytesIO(json.dumps(value).encode())
                for value in (self.capability(contact=True), unsafe)
            ],
        ):
            with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                client.call(
                    Operation("project_mailchimp_engagement_contact_activity"),
                    path={"campaign_id": "abc123", "subscriber_hash": "b" * 32},
                )

    def test_cli_result_scrubber_omits_identifying_contact_fields(self):
        self.assertEqual(
            _scrub_sensitive(
                {
                    "subscriber_hash": "b" * 32,
                    "email": "contact@example.com",
                    "ip": "203.0.113.1",
                    "ip_address": "203.0.113.2",
                    "events": [{"action": "open", "timestamp": "2026-12-02T00:00:00Z"}],
                }
            ),
            {"events": [{"action": "open", "timestamp": "2026-12-02T00:00:00Z"}]},
        )


if __name__ == "__main__":
    unittest.main()
