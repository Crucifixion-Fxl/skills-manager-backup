from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from user_research import AudienceClient, AudienceClientConfig, Operation, SafeApiError
from user_research.client import (
    DEFAULT_AUDIENCE_PLATFORM_BASE_URL,
    MAX_BYTES,
    MAX_REQUEST_BYTES,
    _decode_response,
    _encode_body,
)

KEY = "awpk_v2_" + "a" * 26 + "_" + "B" * 43
CONTEXT = {
    "project_id": "kiwibit",
    "research_track": "materialized_audience",
    "binding_revision": "pbr_" + "a" * 64,
    "credential_profile": "user_research",
    "allowed_actions": sorted(
        {
            "audience_sync.capabilities.read",
            "audience_sync.materialization.read",
            "campaign.review.start",
            "forms.create",
            "idea.read",
            "idea.write",
            "research.materialize",
            "research.prepare",
            "research.results.read",
            "voc.collect",
            "voc.results.read",
        }
    ),
}


class ClientTests(unittest.TestCase):
    def test_full_profile_configures_root_and_reads_same_study_from_child(self) -> None:
        root = "research_" + "a" * 26
        child = "research_" + "b" * 26
        body = {"last_batch_expires_on": "2027-01-15"}
        status = {
            "study_research_id": root,
            "algorithm": "research-holdout-v1",
            "control_basis_points": 500,
            "protection": "active",
            "close_available": False,
            **body,
        }
        configure = Operation("personal_research_configure_holdout")
        get = Operation("personal_research_get_holdout")
        client = self.client()
        client._verified_context = CONTEXT
        with patch.object(
            client._opener,
            "open",
            side_effect=[
                io.BytesIO(json.dumps(value).encode())
                for value in (status, status, {**status, "study_research_id": child})
            ],
        ) as opened:
            self.assertEqual(client.call(configure, path={"research_id": root}, body=body), status)
            self.assertEqual(client.call(get, path={"research_id": child}), status)
            with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                client.call(configure, path={"research_id": root}, body=body)
            write, read, _ = (call.args[0] for call in opened.call_args_list)
            self.assertEqual(write.get_method(), "POST")
            self.assertEqual(json.loads(write.data), body)
            self.assertTrue(write.full_url.endswith(f"/projects/kiwibit/research/{root}/holdout"))
            self.assertEqual(read.get_method(), "GET")
            self.assertTrue(read.full_url.endswith(f"/projects/kiwibit/research/{child}/holdout"))

    def test_holdout_without_date_preserves_nullable_or_existing_policy(self) -> None:
        root = "research_" + "a" * 26
        child = "research_" + "b" * 26
        for body in (None, {}, {"last_batch_expires_on": None}):
            for expiry in (None, "2027-01-15"):
                with self.subTest(body=body, expiry=expiry):
                    status = {
                        "study_research_id": root,
                        "algorithm": "research-holdout-v1",
                        "control_basis_points": 500,
                        "protection": "active",
                        "close_available": False,
                        "last_batch_expires_on": expiry,
                    }
                    client = self.client()
                    client._verified_context = CONTEXT
                    with patch.object(
                        client._opener,
                        "open",
                        side_effect=[io.BytesIO(json.dumps(status).encode()) for _ in range(3)],
                    ) as opened:
                        self.assertEqual(
                            client.call(
                                Operation("personal_research_configure_holdout"),
                                path={"research_id": root},
                                body=body,
                            ),
                            status,
                        )
                        for research in (root, child):
                            self.assertEqual(
                                client.call(
                                    Operation("personal_research_get_holdout"),
                                    path={"research_id": research},
                                ),
                                status,
                            )
                    request = opened.call_args_list[0].args[0]
                    self.assertEqual(request.get_method(), "POST")
                    self.assertEqual(json.loads(request.data), body if body is not None else {})

    def test_holdout_explicit_date_requires_exact_echo(self) -> None:
        root = "research_" + "a" * 26
        for returned_expiry in (None, "2027-01-16"):
            with self.subTest(returned_expiry=returned_expiry):
                status = {
                    "study_research_id": root,
                    "algorithm": "research-holdout-v1",
                    "control_basis_points": 500,
                    "protection": "active",
                    "close_available": False,
                    "last_batch_expires_on": returned_expiry,
                }
                client = self.client()
                client._verified_context = CONTEXT
                with (
                    patch.object(
                        client._opener, "open", return_value=io.BytesIO(json.dumps(status).encode())
                    ),
                    self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
                ):
                    client.call(
                        Operation("personal_research_configure_holdout"),
                        path={"research_id": root},
                        body={"last_batch_expires_on": "2027-01-15"},
                    )

    def test_holdout_requires_project_authority_and_stays_out_of_invitation_profile(self) -> None:
        research = "research_" + "a" * 26
        full = self.client()
        full._verified_context = CONTEXT
        restricted = self.client(profile="mailchimp-invitation")
        restricted._verified_context = CONTEXT
        for name, body in (
            ("personal_research_configure_holdout", {"last_batch_expires_on": "2027-01-15"}),
            ("personal_research_get_holdout", None),
        ):
            with self.subTest(name=name), patch.object(full._opener, "open") as transport:
                with self.assertRaisesRegex(SafeApiError, "project_binding_mismatch"):
                    full.call(
                        Operation(name),
                        path={"project_id": "vicohome", "research_id": research},
                        body=body,
                    )
                transport.assert_not_called()
            with self.subTest(name=name), patch.object(restricted._opener, "open") as transport:
                with self.assertRaisesRegex(SafeApiError, "operation_not_allowed"):
                    restricted.call(Operation(name), path={"research_id": research}, body=body)
                transport.assert_not_called()

    def test_prior_research_receipt_reference_roundtrips_into_next_selection(self) -> None:
        research = "research_" + "b" * 26
        reference = {
            "audience_id": "rsel_" + "a" * 26,
            "materialization_request_id": "rrq_" + "c" * 26,
            "materialization_run_id": "successful-pilot-run",
        }
        receipt = {
            "request_id": reference["materialization_request_id"],
            "operation": "materialize",
            "revision": 1,
            "state": "succeeded",
            "selected_count": 2,
            "source_materialization_run_id": reference["materialization_run_id"],
            "exclusion_reference": reference,
        }
        status = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "enabled": True,
            "research_id": research,
            "revision": 1,
            "requests": [],
            "receipts": [receipt],
            "bindings": [{"research_id": research, "project_id": "kiwibit", "revision": 1}],
        }
        selected = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "research_id": "research_" + "d" * 26,
            "approved_selection_id": "next-selection",
            "expected_count": 3,
            "partition_dt": "2026-11-24",
            "criteria_hash": "criteria-hash",
            "sql_hash": "sql-hash",
            "registry_version": "registry",
        }
        for profile in ("full", "mailchimp-invitation"):
            with self.subTest(profile=profile):
                client = self.client(profile=profile)
                client._verified_context = CONTEXT
                replies = [status, selected]
                with patch.object(
                    client._opener,
                    "open",
                    side_effect=[io.BytesIO(json.dumps(value).encode()) for value in replies],
                ) as opened:
                    prior = client.call(
                        Operation("personal_research_journey_status"),
                        path={"research_id": research},
                        query={"include_exclusion_references": "true"},
                    )
                    body = {
                        "idempotency_key": "next-batch-selection",
                        "criteria": {
                            "registry_version": "registry",
                            "where": {
                                "kind": "field",
                                "field_id": "country",
                                "operator": "eq",
                                "value": "US",
                            },
                            "exclude_materializations": [
                                prior["receipts"][0]["exclusion_reference"]
                            ],
                        },
                    }
                    client.call(
                        Operation("personal_research_prepare_selection"),
                        path={"research_id": selected["research_id"]},
                        body=body,
                    )
                self.assertEqual(opened.call_count, 2)
                self.assertIn(
                    "include_exclusion_references=true",
                    opened.call_args_list[0].args[0].full_url,
                )
                self.assertEqual(json.loads(opened.call_args.args[0].data), body)
                self.assertEqual(body["criteria"]["exclude_materializations"], [reference])

        # An older server omitting the new field remains readable; the client
        # does not create a reference from the selected count or run alone.
        receipt.pop("exclusion_reference")
        client = self.client()
        client._verified_context = CONTEXT
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(status).encode())
        ) as opened:
            legacy = client.call(
                Operation("personal_research_journey_status"), path={"research_id": research}
            )
        self.assertNotIn("exclusion_reference", legacy["receipts"][0])
        self.assertNotIn("include_exclusion_references", opened.call_args.args[0].full_url)

    def test_mixed_audience_reference_prefixes_fail_before_transport(self) -> None:
        for audience, request in (("aqp_", "rrq_"), ("rsel_", "amrq_")):
            client = self.client()
            client._verified_context = CONTEXT
            with patch.object(client._opener, "open") as opened:
                with self.assertRaises(SafeApiError):
                    client.call(
                        Operation("personal_research_prepare_selection"),
                        path={"research_id": "research_" + "b" * 26},
                        body={
                            "idempotency_key": "invalid-mixed-reference",
                            "source": {
                                "table": "warehouse.members",
                                "user_id_column": "user_id",
                                "exclude_materializations": [
                                    {
                                        "audience_id": audience + "a" * 26,
                                        "materialization_request_id": request + "c" * 26,
                                        "materialization_run_id": "fixed-run",
                                    }
                                ],
                            },
                        },
                    )
            opened.assert_not_called()

    def test_exclusion_discovery_pagination_preserves_empty_page_cursor(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        base = {"project_id": "kiwibit", "binding_revision": CONTEXT["binding_revision"]}
        candidate = {
            "audience_id": "aqp_" + "a" * 26,
            "materialization_request_id": "amrq_" + "b" * 26,
            "materialization_run_id": "fixed-run",
            "name": "Earlier audience",
            "member_count": 2,
            "requested_at": "2026-11-17T00:00:00Z",
        }
        pages = [
            {**base, "items": [], "next_cursor": "opaque-next"},
            {**base, "items": [candidate], "next_cursor": None},
        ]
        with patch.object(
            client._opener,
            "open",
            side_effect=[io.BytesIO(json.dumps(page).encode()) for page in pages],
        ) as opened:
            first = client.call(
                Operation("personal_list_audience_materializations"), query={"limit": "1"}
            )
            second = client.call(
                Operation("personal_list_audience_materializations"),
                query={"limit": "1", "cursor": first["next_cursor"]},
            )
        self.assertEqual(second["items"], [candidate])
        self.assertIn("cursor=opaque-next", opened.call_args.args[0].full_url)
        self.assertEqual(opened.call_args.args[0].get_method(), "GET")

    def test_exclusions_unavailable_never_retry_with_weaker_selection(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        for operation, status, arguments in (
            ("personal_list_audience_materializations", 404, {}),
            (
                "personal_research_prepare_selection",
                409,
                {
                    "path": {"research_id": "research_" + "b" * 26},
                    "body": {
                        "idempotency_key": "stable-selection-key",
                        "source": {
                            "table": "warehouse.members",
                            "user_id_column": "user_id",
                            "exclude_materializations": [
                                {
                                    "audience_id": "aqp_" + "a" * 26,
                                    "materialization_request_id": "amrq_" + "b" * 26,
                                    "materialization_run_id": "fixed-run",
                                }
                            ],
                        },
                    },
                },
            ),
        ):
            error = HTTPError(
                "http://127.0.0.1:1",
                status,
                "Unavailable",
                {},
                io.BytesIO(b'{"detail":{"code":"snapshot_unavailable"}}'),
            )
            with patch.object(client._opener, "open", side_effect=error) as opened:
                with self.assertRaises(SafeApiError):
                    client.call(Operation(operation), **arguments)
                self.assertEqual(opened.call_count, 1)
                if "body" in arguments:
                    self.assertEqual(json.loads(opened.call_args.args[0].data), arguments["body"])

    def test_selection_exclusions_transport_and_legacy_omission(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        research = "research_" + "b" * 26
        reference = {
            "audience_id": "aqp_" + "a" * 26,
            "materialization_request_id": "amrq_" + "b" * 26,
            "materialization_run_id": "fixed-run",
        }
        result = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "research_id": research,
            "approved_selection_id": "selection",
            "expected_count": 1,
            "partition_dt": "2026-11-17",
            "criteria_hash": "hash",
            "sql_hash": "hash",
            "registry_version": "registry",
        }
        forms = {
            "criteria": {
                "registry_version": "registry",
                "where": {"kind": "field", "field_id": "country", "operator": "eq", "value": "US"},
            },
            "source": {"table": "warehouse.members", "user_id_column": "user_id"},
        }
        for kind, form in forms.items():
            for exclusions in (False, True):
                with self.subTest(kind=kind, exclusions=exclusions):
                    body = {"idempotency_key": "stable-selection-key", kind: dict(form)}
                    if exclusions:
                        body[kind]["exclude_materializations"] = [reference]
                    with patch.object(
                        client._opener, "open", return_value=io.BytesIO(json.dumps(result).encode())
                    ) as opened:
                        actual = client.call(
                            Operation("personal_research_prepare_selection"),
                            path={"research_id": research},
                            body=body,
                        )
                    self.assertEqual(actual, result)
                    self.assertEqual(json.loads(opened.call_args.args[0].data), body)
        for refs in (
            [reference] * 21,
            [{**reference, "audience_id": "invented"}],
            [{"audience_id": reference["audience_id"]}],
        ):
            with patch.object(client._opener, "open") as opened:
                with self.assertRaises(SafeApiError):
                    client.call(
                        Operation("personal_research_prepare_selection"),
                        path={"research_id": research},
                        body={
                            "idempotency_key": "stable-selection-key",
                            "source": {**forms["source"], "exclude_materializations": refs},
                        },
                    )
                opened.assert_not_called()

    def test_large_native_form_definition_and_replace_fit_bounded_transport(self) -> None:
        client = self.client()
        client._verified_context = {
            **CONTEXT,
            "allowed_actions": sorted([*CONTEXT["allowed_actions"], "forms.read"]),
        }
        idea_id = "idea_" + "a" * 26
        research_id = "research_" + "b" * 26
        form_id = "Form123"
        native_body = {"title": "Native form", "description": "x" * 40000}
        revision = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "idea_id": idea_id,
            "research_id": research_id,
            "form_id": form_id,
            "form_url": "https://form.typeform.com/to/Form123",
            "form_public": True,
            "provider_revision": "c" * 64,
            "affected_scope_digest": "d" * 64,
            "affected_research": [{"idea_id": idea_id, "research_id": research_id}],
            "definition_fingerprint": "e" * 64,
            "body": native_body,
            "put_body": native_body,
            "response_count": None,
        }
        raw = json.dumps(revision).encode()
        self.assertGreater(len(raw), 64 * 1024)
        with patch.object(client._opener, "open", return_value=io.BytesIO(raw)):
            self.assertEqual(
                client.call(
                    Operation("personal_research_journey_form_definition"),
                    path={"research_id": research_id, "form_id": form_id},
                    query={"idea_id": idea_id},
                ),
                revision,
            )

        replacement = {
            "idea_id": idea_id,
            "expected_provider_revision": "c" * 64,
            "expected_affected_scope_digest": "d" * 64,
            "acknowledge_published_risk": True,
            "body": native_body,
        }
        self.assertGreater(len(_encode_body(replacement)), 32 * 1024)
        with patch.object(client._opener, "open", return_value=io.BytesIO(raw)) as opened:
            self.assertEqual(
                client.call(
                    Operation("personal_research_journey_form_replace"),
                    path={"research_id": research_id, "form_id": form_id},
                    body=replacement,
                ),
                revision,
            )
        self.assertEqual(opened.call_args.args[0].get_method(), "PUT")
        self.assertEqual(json.loads(opened.call_args.args[0].data), replacement)

    def test_native_form_transport_keeps_finite_request_and_response_limits(self) -> None:
        self.assertLessEqual(MAX_REQUEST_BYTES, 1024 * 1024)
        large_body = {"body": {"description": "x" * (900 * 1024)}}
        self.assertLessEqual(len(_encode_body(large_body)), MAX_REQUEST_BYTES)
        repeated_definition = {"body": large_body, "put_body": large_body}
        repeated_raw = json.dumps(repeated_definition).encode()
        self.assertGreater(len(repeated_raw), 1024 * 1024)
        self.assertEqual(_decode_response(repeated_raw), repeated_definition)
        with self.assertRaisesRegex(SafeApiError, "request_too_large"):
            _encode_body({"body": "x" * MAX_REQUEST_BYTES})
        with self.assertRaisesRegex(SafeApiError, "response_too_large"):
            _decode_response(b"x" * (MAX_BYTES + 1))

    def test_native_form_response_must_match_requested_form_id(self) -> None:
        client = self.client()
        client._verified_context = {
            **CONTEXT,
            "allowed_actions": sorted([*CONTEXT["allowed_actions"], "forms.read"]),
        }
        operation = Operation("personal_research_journey_form_definition")
        path = {
            "project_id": "kiwibit",
            "research_id": "research_" + "b" * 26,
            "form_id": "Form123",
        }
        response = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "research_id": path["research_id"],
            "form_id": "OtherForm",
        }
        with (
            patch.object(AudienceClient, "_call_with_read_retry", return_value=response),
            patch("user_research.client.validate_operation_response", return_value=response),
            self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
        ):
            client.call(operation, path=path, query={"idea_id": "idea_" + "a" * 26})

    def test_timeout_defaults_and_configurable_ceiling(self) -> None:
        config = AudienceClientConfig()
        self.assertEqual(config.timeout_seconds, 10.0)
        self.assertEqual(config.attachment_timeout_seconds, 120.0)
        with patch.dict(
            os.environ,
            {
                "AUDIENCE_PLATFORM_TIMEOUT_SECONDS": "120",
                "AUDIENCE_PLATFORM_ATTACHMENT_TIMEOUT_SECONDS": "120",
            },
        ):
            from_environment = AudienceClientConfig.from_environment()
        self.assertEqual(from_environment.timeout_seconds, 120.0)
        self.assertEqual(from_environment.attachment_timeout_seconds, 120.0)
        AudienceClient(
            AudienceClientConfig(
                base_url="http://127.0.0.1:1",
                personal_api_key=KEY,
                allow_localhost_http=True,
                timeout_seconds=120.0,
                attachment_timeout_seconds=120.0,
            )
        )
        for timeout_overrides in (
            {"timeout_seconds": 120.1},
            {"attachment_timeout_seconds": 120.1},
            {"timeout_seconds": 0},
            {"attachment_timeout_seconds": 0},
        ):
            with self.subTest(timeout_overrides=timeout_overrides):
                with self.assertRaisesRegex(SafeApiError, "invalid_timeout"):
                    AudienceClient(
                        AudienceClientConfig(
                            base_url="http://127.0.0.1:1",
                            personal_api_key=KEY,
                            allow_localhost_http=True,
                            **timeout_overrides,
                        )
                    )

    def test_default_origin_is_prod_us_personal_api(self) -> None:
        self.assertEqual(
            AudienceClientConfig().base_url,
            "https://audience-workflow-api-prod-us.addx.live",
        )

    def client(self, attachment_dir: str = "", *, profile: str = "full") -> AudienceClient:
        return AudienceClient(
            AudienceClientConfig(
                base_url="http://127.0.0.1:1",
                personal_api_key=KEY,
                allow_localhost_http=True,
                attachment_dir=attachment_dir,
                tool_profile=profile,
            )
        )

    def test_fixed_origin_key_shape_and_secret_free_repr(self) -> None:
        with self.assertRaisesRegex(SafeApiError, "https_required"):
            AudienceClient(
                AudienceClientConfig(base_url="http://example.test", personal_api_key=KEY)
            )
        with self.assertRaisesRegex(SafeApiError, "invalid_personal_api_key"):
            AudienceClient(AudienceClientConfig(personal_api_key="not-a-personal-key"))
        self.assertNotIn(KEY, repr(AudienceClientConfig(personal_api_key=KEY)))

    def test_untrusted_https_origin_is_rejected_before_authorization(self) -> None:
        with patch("user_research.client.build_opener") as opener:
            with self.assertRaisesRegex(SafeApiError, "origin_not_allowed"):
                AudienceClient(
                    AudienceClientConfig(base_url="https://evil.example", personal_api_key=KEY)
                )
        opener.assert_not_called()
        with self.assertRaisesRegex(SafeApiError, "origin_not_allowed"):
            AudienceClient(
                AudienceClientConfig(
                    base_url="https://audience-workflow-api-prod-us.addx.live:8443",
                    personal_api_key=KEY,
                )
            )
        with self.assertRaisesRegex(SafeApiError, "invalid_origin"):
            AudienceClient(
                AudienceClientConfig(
                    base_url="https://audience-workflow-api-prod-us.addx.live:99999",
                    personal_api_key=KEY,
                )
            )

    def test_known_audience_https_origins_are_allowed(self) -> None:
        for origin in (
            DEFAULT_AUDIENCE_PLATFORM_BASE_URL,
            "https://audience-workflow-api-staging-us.addx.live",
        ):
            with self.subTest(origin=origin):
                client = AudienceClient(AudienceClientConfig(base_url=origin, personal_api_key=KEY))
                self.assertEqual(client._origin, origin)

    def test_self_context_uses_fixed_route_and_records_exact_binding(self) -> None:
        client = self.client()
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(CONTEXT).encode())
        ) as opened:
            self.assertEqual(client.verify_self_context(), CONTEXT)
        request = opened.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.full_url, "http://127.0.0.1:1/api/platform/v3/personal-key")
        self.assertEqual(request.get_header("Authorization"), "Bearer " + KEY)
        self.assertEqual(client.verified_context, CONTEXT)

    def test_questionnaire_only_self_context_is_accepted_by_bundled_contract(self) -> None:
        client = self.client()
        context = {**CONTEXT, "project_id": "neopace", "research_track": "questionnaire_only"}
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(context).encode())
        ):
            self.assertEqual(client.verify_self_context(), context)
        self.assertEqual(client.verified_context, context)

    def test_legacy_four_field_self_context_keeps_exact_project_and_grants(self) -> None:
        client = self.client()
        context = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "credential_profile": "user_research",
            "allowed_actions": ["idea.read"],
        }
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(context).encode())
        ):
            self.assertEqual(client.verify_self_context(), context)
        self.assertEqual(client.verified_context, context)
        self.assertNotIn("research_track", client.verified_context)
        with self.assertRaisesRegex(SafeApiError, "operation_not_granted"):
            client.call(Operation("personal_research_readiness"))
        with self.assertRaisesRegex(SafeApiError, "project_binding_mismatch"):
            client.call(Operation("personal_idea_list"), path={"project_id": "neopace"})

    def test_project_route_is_injected_from_context_and_binding_is_checked(self) -> None:
        client = self.client()
        operation = Operation("personal_research_journey_status")
        response = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "research_id": "research_" + "b" * 26,
        }
        with (
            patch(
                "user_research.client.validate_operation_response", side_effect=[CONTEXT, response]
            ),
            patch.object(
                AudienceClient, "_call_with_read_retry", side_effect=[CONTEXT, response]
            ) as called,
        ):
            client.verify_self_context()
            self.assertEqual(
                client.call(operation, path={"research_id": "research_" + "b" * 26}), response
            )
        self.assertIn("/projects/kiwibit/research/", called.call_args.args[2])

        with self.assertRaisesRegex(SafeApiError, "project_binding_mismatch"):
            client.call(
                operation,
                path={"project_id": "other", "research_id": "research_" + "b" * 26},
            )

    def test_response_with_wrong_binding_or_resource_fails_closed(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        operation = Operation("personal_research_journey_status")
        path = {"project_id": "kiwibit", "research_id": "research_" + "b" * 26}
        for response in (
            {
                "project_id": "kiwibit",
                "binding_revision": "pbr_" + "c" * 64,
                "research_id": path["research_id"],
            },
            {
                "project_id": "kiwibit",
                "binding_revision": CONTEXT["binding_revision"],
                "research_id": "research_" + "d" * 26,
            },
        ):
            with (
                patch.object(AudienceClient, "_call_with_read_retry", return_value=response),
                patch("user_research.client.validate_operation_response", return_value=response),
                self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
            ):
                client.call(operation, path=path)

    def test_voc_responses_require_exact_configuration_and_run_binding(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        cases = (
            (
                Operation("personal_action_configuration_get"),
                {"project_id": "kiwibit", "idea_id": "idea_" + "a" * 26, "action_kind": "voc"},
                None,
                {
                    "project_id": "kiwibit",
                    "binding_revision": CONTEXT["binding_revision"],
                    "resource": {
                        "idea_id": "idea_" + "a" * 26,
                        "kind": "research",
                    },
                },
            ),
            (
                Operation("personal_voc_execution_get"),
                {
                    "project_id": "kiwibit",
                    "idea_id": "idea_" + "a" * 26,
                    "platform_run_id": "prun_" + "b" * 24,
                },
                None,
                {
                    "project_id": "kiwibit",
                    "binding_revision": CONTEXT["binding_revision"],
                    "idea_id": "idea_" + "a" * 26,
                    "platform_run_id": "prun_" + "c" * 24,
                },
            ),
        )
        for operation, path, body, response in cases:
            with (
                self.subTest(operation=operation.value),
                patch.object(AudienceClient, "_call_with_read_retry", return_value=response),
                patch("user_research.client.validate_operation_response", return_value=response),
                self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
            ):
                client.call(operation, path=path, body=body)

    def test_campaign_response_requires_requested_materialization_run(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        operation = Operation("personal_research_journey_campaign_draft")
        body = {
            "idempotency_key": "campaign-draft-0001",
            "source_materialization_run_id": "run-0001",
            "destination_id": "brevo-primary",
            "body": {},
        }
        response = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "research_id": "research_" + "b" * 26,
            "source_materialization_run_id": "run-0002",
        }
        with (
            patch.object(AudienceClient, "_call_with_read_retry", return_value=response),
            patch("user_research.client.validate_operation_response", return_value=response),
            self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
        ):
            client.call(
                operation,
                path={"project_id": "kiwibit", "research_id": "research_" + "b" * 26},
                body=body,
            )

    def test_research_effect_responses_require_requested_binding_fields(self) -> None:
        client = self.client()
        client._verified_context = {
            **CONTEXT,
            "allowed_actions": [*CONTEXT["allowed_actions"], "audience_sync.request"],
        }
        research_id = "research_" + "b" * 26
        cases = (
            (
                Operation("personal_research_journey_create"),
                {"project_id": "kiwibit"},
                {"idea_id": "idea_" + "a" * 26, "idempotency_key": "research-create-0001"},
                {
                    "project_id": "kiwibit",
                    "binding_revision": CONTEXT["binding_revision"],
                    "research_id": research_id,
                    "revision": 1,
                },
            ),
            (
                Operation("personal_research_journey_operation"),
                {"project_id": "kiwibit", "research_id": research_id},
                {
                    "operation": "sync_brevo",
                    "revision": 1,
                    "idempotency_key": "sync-brevo-0001",
                    "source_materialization_run_id": "run-0001",
                    "expected_count": 1,
                    "destination_id": "brevo-primary",
                },
                {
                    "request_id": "request-1",
                    "operation": "sync_brevo",
                    "revision": 1,
                    "state": "queued",
                    "project_id": "kiwibit",
                    "binding_revision": CONTEXT["binding_revision"],
                },
            ),
        )
        for operation, path, body, response in cases:
            with (
                self.subTest(operation=operation.value),
                patch.object(AudienceClient, "_call_with_read_retry", return_value=response),
                self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
            ):
                client.call(operation, path=path, body=body)

    def test_missing_declared_binding_fails_and_undeclared_identity_stays_legal(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        idea_id = "idea_" + "a" * 26
        research_id = "research_" + "b" * 26
        omitted = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "research_id": research_id,
            "revision": 1,
        }
        with (
            patch.object(AudienceClient, "_call_with_read_retry", return_value=omitted),
            self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
        ):
            client.call(
                Operation("personal_research_journey_form"),
                path={"project_id": "kiwibit", "research_id": research_id},
                body={
                    "idempotency_key": "questionnaire-v1",
                    "source_materialization_run_id": "run-0001",
                    "body": {"title": "Feeder"},
                },
            )
        datasets = {
            "project_id": "kiwibit",
            "binding_revision": CONTEXT["binding_revision"],
            "resource": [
                {
                    "dataset_id": "dataset-1",
                    "dataset_url": "https://api.apify.com/v2/datasets/dataset-1",
                }
            ],
        }
        with patch.object(AudienceClient, "_call_with_read_retry", return_value=datasets):
            listed = client.call(
                Operation("project_voc_dataset_list"),
                path={
                    "project_id": "kiwibit",
                    "idea_id": idea_id,
                    "voc_id": "ivoc_" + "c" * 26,
                },
            )
        self.assertEqual(listed["resource"][0]["dataset_id"], "dataset-1")
        mismatched = {**datasets, "idea_id": "idea_" + "d" * 26}
        with (
            patch.object(AudienceClient, "_call_with_read_retry", return_value=mismatched),
            self.assertRaisesRegex(SafeApiError, "invalid_response_schema"),
        ):
            client.call(
                Operation("project_voc_dataset_list"),
                path={
                    "project_id": "kiwibit",
                    "idea_id": idea_id,
                    "voc_id": "ivoc_" + "c" * 26,
                },
            )

    def test_action_grant_is_required_after_self_context(self) -> None:
        client = self.client()
        client._verified_context = {**CONTEXT, "allowed_actions": ["idea.read"]}
        with (
            patch.object(AudienceClient, "_call_with_read_retry") as request,
            self.assertRaisesRegex(SafeApiError, "operation_not_granted"),
        ):
            client.call(
                Operation("personal_research_journey_form"),
                path={"research_id": "research_" + "b" * 26},
                body={"idempotency_key": "questionnaire-v1", "body": {}},
            )
        request.assert_not_called()

    def test_brevo_sync_requires_sync_grant_before_transport(self) -> None:
        client = self.client()
        client._verified_context = {
            **CONTEXT,
            "allowed_actions": ["research.materialize"],
        }
        with (
            patch.object(AudienceClient, "_call_with_read_retry") as request,
            self.assertRaisesRegex(SafeApiError, "operation_not_granted"),
        ):
            client.call(
                Operation("personal_research_journey_operation"),
                path={"research_id": "research_" + "b" * 26},
                body={
                    "operation": "sync_brevo",
                    "revision": 1,
                    "idempotency_key": "sync-brevo-0001",
                    "source_materialization_run_id": "run-0001",
                    "expected_count": 1,
                    "destination_id": "brevo-primary",
                },
            )
        request.assert_not_called()

    def test_mailchimp_sync_requires_sync_grant_before_transport(self) -> None:
        client = self.client()
        client._verified_context = {
            **CONTEXT,
            "allowed_actions": ["research.materialize"],
        }
        with (
            patch.object(AudienceClient, "_call_with_read_retry") as request,
            self.assertRaisesRegex(SafeApiError, "operation_not_granted"),
        ):
            client.call(
                Operation("personal_research_journey_operation"),
                path={"research_id": "research_" + "b" * 26},
                body={
                    "operation": "sync_mailchimp",
                    "revision": 1,
                    "idempotency_key": "sync-mailchimp-0001",
                    "source_materialization_run_id": "run-0001",
                    "expected_count": 1,
                    "destination_id": "mailchimp-primary",
                },
            )
        request.assert_not_called()

    def test_legacy_product_scope_operations_are_not_exposed(self) -> None:
        values = {operation.value for operation in Operation}
        self.assertIn("project_apify_actor_search", values)
        self.assertFalse(any("provider_token" in value for value in values))
        self.assertFalse(
            any(
                "{product_scope}" in spec.path
                for spec in __import__(
                    "user_research.operations", fromlist=["OPERATION_SPECS"]
                ).OPERATION_SPECS.values()
            )
        )

    def test_only_get_reads_retry(self) -> None:
        client = self.client()
        client._verified_context = CONTEXT
        retry = SafeApiError("transport_error")
        response = {"project_id": "kiwibit", "binding_revision": CONTEXT["binding_revision"]}
        with (
            patch.object(client, "_request", side_effect=[retry, response]) as request,
            patch("user_research.client.validate_operation_response", return_value=response),
        ):
            self.assertEqual(
                client.call(
                    Operation("personal_voc_capabilities"),
                    path={"project_id": "kiwibit"},
                ),
                response,
            )
        self.assertEqual(request.call_count, 2)
        with (
            patch.object(client, "_request", side_effect=retry) as request,
            patch("user_research.client.validate_operation_response", return_value={}),
        ):
            with self.assertRaisesRegex(SafeApiError, "transport_error"):
                client.call(
                    Operation("personal_voc_execution_start"),
                    path={"project_id": "kiwibit", "idea_id": "idea_" + "a" * 26},
                    body={
                        "expected_configuration_revision": 1,
                        "expected_content_hash": "b" * 64,
                        "idempotency_key": "voc-start-0001",
                    },
                )
        self.assertEqual(request.call_count, 1)

    def test_self_context_retries_stale_binding_revision(self) -> None:
        client = self.client()
        stale = SafeApiError("project_binding_revision_stale", 409)
        response = CONTEXT
        with (
            patch.object(client, "_request", side_effect=[stale, response]) as request,
            patch("user_research.client.validate_operation_response", return_value=response),
        ):
            self.assertEqual(
                client.call(Operation("get_project_personal_key_context")),
                response,
            )
        self.assertEqual(request.call_count, 2)

    def test_http_errors_expose_only_safe_code_and_status(self) -> None:
        from urllib.error import HTTPError

        error = HTTPError(
            "https://example.test",
            409,
            "secret provider message",
            {},
            io.BytesIO(b'{"detail":{"code":"binding_revision_stale","token":"leak"}}'),
        )
        client = self.client()
        with patch.object(client._opener, "open", side_effect=error):
            with self.assertRaises(SafeApiError) as raised:
                client.call(Operation("get_project_personal_key_context"))
        self.assertEqual(raised.exception.code, "binding_revision_stale")
        self.assertEqual(raised.exception.status, 409)
        self.assertNotIn("secret", str(raised.exception))
        self.assertNotIn("token", str(raised.exception))

    def test_csv_attachment_is_bounded_private_and_not_returned_as_content(self) -> None:
        class Response(io.BytesIO):
            def __init__(self, value: bytes, content_type: str = "text/csv") -> None:
                super().__init__(value)
                self.headers = Message()
                self.headers["Content-Type"] = content_type

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                self.close()

        operation = Operation("personal_research_journey_responses_csv")
        content = b"response_id,answer.question\nresponse_1,true\n"
        with tempfile.TemporaryDirectory() as directory:
            client = self.client(attachment_dir=directory)
            client._verified_context = CONTEXT
            target = Path(directory) / "responses.csv"
            with patch.object(client._opener, "open", return_value=Response(content)) as opened:
                result = client.download(
                    operation,
                    "responses.csv",
                    path={"research_id": "research_" + "b" * 26},
                    query={"form_id": "Form123"},
                )
            self.assertEqual(opened.call_args.kwargs["timeout"], 120.0)
            self.assertEqual(target.read_bytes(), content)
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            self.assertEqual(result["bytes"], len(content))
            self.assertNotIn("response_1", json.dumps(result))
            with (
                patch.object(client._opener, "open", return_value=Response(content)),
                self.assertRaisesRegex(SafeApiError, "output_exists"),
            ):
                client.download(
                    operation,
                    "responses.csv",
                    path={"research_id": "research_" + "b" * 26},
                    query={"form_id": "Form123"},
                )

        with self.assertRaisesRegex(SafeApiError, "attachment_output_required"):
            client.call(
                operation,
                path={"research_id": "research_" + "b" * 26},
                query={"form_id": "Form123"},
            )

    def test_attachment_get_retries_5xx_and_failed_write_leaves_no_file(self) -> None:
        from urllib.error import HTTPError

        class Response(io.BytesIO):
            def __init__(self, value: bytes) -> None:
                super().__init__(value)
                self.headers = Message()
                self.headers["Content-Type"] = "text/csv"

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                self.close()

        operation = Operation("personal_research_journey_responses_csv")
        content = b"response_id,answer\nresponse_1,true\n"
        path = {"research_id": "research_" + "b" * 26}
        query = {"form_id": "Form123"}
        unavailable = HTTPError(
            "https://example.test",
            503,
            "unavailable",
            Message(),
            io.BytesIO(b""),
        )
        rejected = HTTPError(
            "https://example.test",
            400,
            "rejected",
            Message(),
            io.BytesIO(b""),
        )
        with tempfile.TemporaryDirectory() as directory:
            client = self.client(attachment_dir=directory)
            client._verified_context = CONTEXT
            with patch.object(
                client._opener, "open", side_effect=[unavailable, Response(content)]
            ) as opened:
                client.download(operation, "responses.csv", path=path, query=query)
            self.assertEqual(opened.call_count, 2)
            self.assertEqual((Path(directory) / "responses.csv").read_bytes(), content)
            with (
                patch.object(client._opener, "open", side_effect=rejected) as opened,
                self.assertRaisesRegex(SafeApiError, "http_error"),
            ):
                client.download(operation, "rejected.csv", path=path, query=query)
            self.assertEqual(opened.call_count, 1)

            real_fdopen = os.fdopen

            def failing_fdopen(*args, **kwargs):
                stream = real_fdopen(*args, **kwargs)

                def fail(_data: bytes) -> None:
                    raise OSError("disk")

                stream.write = fail
                return stream

            with (
                patch.object(client._opener, "open", return_value=Response(content)),
                patch("user_research.client.os.fdopen", side_effect=failing_fdopen),
                patch("user_research.client.os.unlink", wraps=os.unlink) as unlink,
                self.assertRaisesRegex(SafeApiError, "output_write_failed"),
            ):
                client.download(operation, "partial.csv", path=path, query=query)
            self.assertEqual(unlink.call_count, 1)
            self.assertFalse(os.path.isabs(unlink.call_args.args[0]))
            self.assertIsInstance(unlink.call_args.kwargs.get("dir_fd"), int)
            self.assertFalse((Path(directory) / "partial.csv").exists())
            self.assertEqual(list(Path(directory).glob("*.partial")), [])

    def test_native_export_accepts_declared_jsonl_and_rejects_json_error_body(self) -> None:
        class Response(io.BytesIO):
            def __init__(self, value: bytes, content_type: str) -> None:
                super().__init__(value)
                self.headers = Message()
                self.headers["Content-Type"] = content_type

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                self.close()

        operation = Operation("project_voc_dataset_export")
        path = {
            "idea_id": "idea_" + "a" * 26,
            "voc_id": "ivoc_" + "b" * 26,
            "dataset_id": "dataset-001",
        }
        with tempfile.TemporaryDirectory() as directory:
            client = self.client(attachment_dir=directory)
            client._verified_context = CONTEXT
            target = Path(directory) / "dataset.jsonl"
            with patch.object(
                client._opener,
                "open",
                return_value=Response(b'{"review":"clear"}\n', "application/x-ndjson"),
            ):
                result = client.download(
                    operation, "dataset.jsonl", path=path, query={"format": "jsonl"}
                )
            self.assertEqual(result["content_type"], "application/x-ndjson")
            self.assertEqual(target.read_bytes(), b'{"review":"clear"}\n')
            rejected = Path(directory) / "error.jsonl"
            with (
                patch.object(
                    client._opener,
                    "open",
                    return_value=Response(b'{"detail":"provider error"}', "application/json"),
                ),
                self.assertRaisesRegex(SafeApiError, "invalid_attachment_content_type"),
            ):
                client.download(operation, "error.jsonl", path=path, query={"format": "jsonl"})
            self.assertFalse(rejected.exists())

    def test_attachment_output_stays_inside_host_sink(self) -> None:
        operation = Operation("personal_research_journey_responses_csv")
        path = {"research_id": "research_" + "b" * 26}
        query = {"form_id": "Form123"}
        outside = Path(tempfile.gettempdir()) / "audience-research-should-not-write.csv"
        try:
            outside.unlink(missing_ok=True)
        except OSError:
            pass
        with tempfile.TemporaryDirectory() as directory:
            sink = Path(directory) / "sink"
            sink.mkdir()
            linked = Path(directory) / "linked-sink"
            linked.symlink_to(sink)
            client = self.client(attachment_dir=str(sink))
            client._verified_context = CONTEXT
            missing = self.client()
            missing._verified_context = CONTEXT
            linked_client = self.client(attachment_dir=str(linked))
            linked_client._verified_context = CONTEXT
            with patch.object(missing._opener, "open") as opened:
                with self.assertRaisesRegex(SafeApiError, "invalid_attachment_dir"):
                    missing.download(operation, "responses.csv", path=path, query=query)
                opened.assert_not_called()
            with patch.object(linked_client._opener, "open") as opened:
                with self.assertRaisesRegex(SafeApiError, "invalid_attachment_dir"):
                    linked_client.download(operation, "responses.csv", path=path, query=query)
                opened.assert_not_called()
            cases = (
                str(outside),
                "../escape.csv",
                "nested/path.csv",
                "..",
                ".",
                "",
                "responses.csv\x00.txt",
            )
            for name in cases:
                with (
                    self.subTest(name=name),
                    patch.object(client._opener, "open") as opened,
                    self.assertRaisesRegex(SafeApiError, "invalid_output_path"),
                ):
                    client.download(operation, name, path=path, query=query)
                opened.assert_not_called()
                self.assertFalse(outside.exists())
            fifo = sink / "pipe.csv"
            os.mkfifo(fifo)

            class Response(io.BytesIO):
                def __init__(self, value: bytes) -> None:
                    super().__init__(value)
                    self.headers = Message()
                    self.headers["Content-Type"] = "text/csv"

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    self.close()

            with patch.object(client._opener, "open", return_value=Response(b"a,b\n")) as opened:
                with self.assertRaisesRegex(SafeApiError, "output_exists"):
                    client.download(operation, "pipe.csv", path=path, query=query)
            opened.assert_called_once()


if __name__ == "__main__":
    unittest.main()
