"""Synthetic KBTV-sized layouts exercise the strict design-read contract."""

from __future__ import annotations

import io
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from user_research import AudienceClient, AudienceClientConfig, Operation, SafeApiError
from user_research.cli import _project_cli_result
from user_research.contract_validation import validate_operation_request

DETAIL = Operation("personal_research_designs_detail")
SOURCE = {"source_project_id": "kiwibit", "source_research_id": "research_" + "c" * 26}
REVISION = "pbr_" + "a" * 64
PROFILES = ("full", "mailchimp-invitation")


def synthetic_design(question_count: int, logic_count: int, share_icons: bool) -> dict:
    """Match observed layout sizes without retaining source questionnaire content."""
    fields = [
        {
            "ref": f"question_{index}",
            "type": "multiple_choice",
            "title": f"Example question {index}",
            "properties": {
                "choices": [
                    {"ref": f"yes_{index}", "label": "Yes"},
                    {"ref": f"no_{index}", "label": "No"},
                ],
                "none_of_the_above": index % 2 == 0,
            },
        }
        for index in range(question_count)
    ]
    logic = [
        {
            "ref": f"question_{index}",
            "type": "field",
            "actions": [
                {
                    "action": "jump",
                    "details": {"to": {"type": "field", "value": f"question_{index + 1}"}},
                    "condition": {
                        "op": "is",
                        "vars": [
                            {"type": "field", "value": f"question_{index}"},
                            {"type": "choice", "value": f"yes_{index}"},
                        ],
                    },
                }
            ],
        }
        for index in range(logic_count)
    ]
    return {
        "project_id": "viconature",
        "binding_revision": REVISION,
        **SOURCE,
        "title": "Synthetic research design",
        "purpose": "Understand a product experience",
        "design_version": "b" * 64,
        "design": {
            "title": "Synthetic research design",
            "fields": fields,
            "logic": logic,
            "welcome_screens": [
                {"ref": "welcome", "title": "Welcome", "properties": {"show_button": True}}
            ],
            "thankyou_screens": [
                {
                    "ref": "authored_ending",
                    "title": "Thank you",
                    "properties": {"show_button": False, "share_icons": share_icons},
                },
                {"ref": "default_ending", "title": "Thank you"},
            ],
        },
    }


class KbtvDesignContractTests(unittest.TestCase):
    def read(self, profile: str, response: dict) -> dict:
        client = AudienceClient(
            AudienceClientConfig(
                base_url="http://127.0.0.1:1",
                personal_api_key="awpk_v2_" + "a" * 26 + "_" + "B" * 43,
                allow_localhost_http=True,
                tool_profile=profile,
            )
        )
        client._verified_context = {
            "project_id": "viconature",
            "binding_revision": REVISION,
            "allowed_actions": ["forms.read"],
        }
        with patch.object(
            client._opener, "open", return_value=io.BytesIO(json.dumps(response).encode())
        ) as opened:
            result = client.call(DETAIL, path=SOURCE)
        self.assertEqual(opened.call_count, 1)
        request = opened.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertIsNone(request.data)
        self.assertIn("/projects/viconature/research-designs/kiwibit/", request.full_url)
        self.assertEqual(result, response)
        return _project_cli_result(DETAIL, result)

    def test_both_profiles_keep_complete_large_designs_and_existing_copy_input(self):
        layouts = (("round_1", 25, 15, False), ("round_2", 25, 15, False), ("qa", 11, 5, True))
        for profile in PROFILES:
            for name, questions, rules, sharing in layouts:
                with self.subTest(profile=profile, layout=name):
                    response = synthetic_design(questions, rules, sharing)
                    projected = self.read(profile, response)
                    self.assertEqual(projected, response)
                    design = projected["design"]
                    self.assertEqual(len(design["fields"]), questions)
                    self.assertEqual(len(design["logic"]), rules)
                    self.assertEqual(len(design["welcome_screens"]), 1)
                    self.assertEqual(len(design["thankyou_screens"]), 2)
                    self.assertIs(design["fields"][0]["properties"]["none_of_the_above"], True)
                    self.assertIs(design["fields"][1]["properties"]["none_of_the_above"], False)
                    self.assertIs(
                        design["thankyou_screens"][0]["properties"]["share_icons"], sharing
                    )
                    request = {"idempotency_key": "confirmed-independent-copy", "body": design}
                    self.assertEqual(
                        validate_operation_request(
                            Operation("personal_research_journey_form"), request
                        ),
                        request,
                    )
                    self.assertNotIn("source_research_id", request)
                    self.assertNotIn("form_url", request)

    def test_both_profiles_reject_malformed_flags_and_cross_surface_fields(self):
        for profile in PROFILES:
            for flag, surface in (
                ("none_of_the_above", "fields"),
                ("share_icons", "thankyou_screens"),
            ):
                for value in ("true", 1, 0, [], {}):
                    with self.subTest(profile=profile, flag=flag, value=value):
                        response = synthetic_design(11, 5, True)
                        response["design"][surface][0]["properties"][flag] = value
                        with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                            self.read(profile, response)
            for flag, surface in (
                ("share_icons", "fields"),
                ("none_of_the_above", "thankyou_screens"),
            ):
                with self.subTest(profile=profile, forbidden_flag=flag, surface=surface):
                    response = synthetic_design(11, 5, True)
                    response["design"][surface][0]["properties"][flag] = True
                    with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                        self.read(profile, response)

    def test_both_profiles_retain_exact_source_target_and_binding_checks(self):
        for profile in PROFILES:
            for update in (
                {"source_project_id": "other"},
                {"source_research_id": "research_" + "f" * 26},
                {"project_id": "kiwibit"},
                {"binding_revision": "pbr_" + "f" * 64},
            ):
                with self.subTest(profile=profile, update=update):
                    response = deepcopy(synthetic_design(11, 5, True))
                    response.update(update)
                    with self.assertRaisesRegex(SafeApiError, "invalid_response_schema"):
                        self.read(profile, response)


if __name__ == "__main__":
    unittest.main()
