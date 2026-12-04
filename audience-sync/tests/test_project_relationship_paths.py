"""Advertised logical paths through the fixed standalone client (offline)."""

import copy
import json
import unittest
from io import BytesIO
from unittest.mock import patch

import test_project_query as fixtures
from test_project_criteria_readback import plan_response

from audience_sync.client import SafeApiError
from audience_sync.contract_validation import ContractViolation
from audience_sync.project_operations import ProjectOperation as Op
from audience_sync.project_query import check_logical_path


def capability():
    result = copy.deepcopy(fixtures.CAPABILITY)
    result["resource"]["relations"].extend([
        {"relation_id": "roles", "datahub_urn": "urn:li:dataset:fixture_roles", "fields": [
            {"field_id": "role", "value_type": "string", "operators": ["eq", "in"]},
        ]},
        {"relation_id": "packages", "datahub_urn": "urn:li:dataset:fixture_packages", "fields": [
            {"field_id": "model", "value_type": "string", "operators": ["eq", "in"]},
        ]},
    ])
    result["resource"]["edges"] = [
        {"edge_id": "profile_roles", "from_relation": "audience_profile", "to_relation": "roles",
         "quantifiers": ["exists", "not_exists"], "aggregates": []},
        {"edge_id": "role_packages", "from_relation": "roles", "to_relation": "packages",
         "quantifiers": ["exists", "not_exists"], "aggregates": []},
    ]
    return result


def criteria(quantifier="exists"):
    return {**fixtures.CRITERIA, "where": {
        "kind": "relationship", "edge_id": "profile_roles", "quantifier": quantifier,
        "where": {"kind": "and", "children": [
            {"kind": "field", "relation_id": "roles", "field_id": "role",
             "operator": "eq", "value": "shared"},
            {"kind": "relationship", "edge_id": "role_packages", "quantifier": "exists",
             "where": {"kind": "field", "relation_id": "packages", "field_id": "model",
                       "operator": "in", "values": ["package-a", "package-b"]}},
        ]},
    }}


class RelationshipPathTests(unittest.TestCase):
    def test_client_discovers_creates_and_reads_back_advertised_nested_path(self):
        for quantifier in ("exists", "not_exists"):
            with self.subTest(quantifier=quantifier):
                client = fixtures.ProjectQueryTests().client()
                value = criteria(quantifier)
                response = plan_response(criteria=value)
                with patch.object(client._opener, "open", side_effect=[
                    BytesIO(json.dumps(capability()).encode()),
                    BytesIO(json.dumps(response).encode()),
                    BytesIO(json.dumps(response).encode()),
                ]) as send:
                    created = client.call(
                        Op.CREATE_AUDIENCE_QUERY, path={"project_id": fixtures.PROJECT},
                        body={"name": "Role/package", "criteria": value,
                              "idempotency_key": "fixture-relationship-123"},
                    )
                    read = client.call(Op.GET_AUDIENCE_QUERY, path={
                        "project_id": fixtures.PROJECT, "plan_id": response["resource"]["plan_id"],
                    })
                    self.assertEqual(created["resource"]["criteria"], value)
                    self.assertEqual(read["resource"]["criteria"], value)
                    self.assertEqual(send.call_count, 3)
                    posted = json.loads(send.call_args_list[1][0][0].data)
                    self.assertEqual(posted["criteria"], value)

    def test_unadvertised_reversed_or_disconnected_paths_never_post(self):
        for mutation in ("missing", "reversed", "disconnected", "unknown_field"):
            cap = capability()
            value = criteria()
            if mutation == "missing":
                cap["resource"]["edges"].pop()
            elif mutation == "reversed":
                cap["resource"]["edges"][1]["from_relation"] = "packages"
            elif mutation == "disconnected":
                cap["resource"]["edges"][1]["from_relation"] = "audience_profile"
            else:
                value["where"]["where"]["children"][1]["where"]["field_id"] = "unknown"
            client = fixtures.ProjectQueryTests().client()
            with self.subTest(mutation=mutation), patch.object(
                client._opener, "open", return_value=BytesIO(json.dumps(cap).encode())
            ) as send, self.assertRaisesRegex(SafeApiError, "query_path_onboarding_required"):
                client.call(Op.CREATE_AUDIENCE_QUERY, path={"project_id": fixtures.PROJECT},
                            body={"name": "Rejected", "criteria": value,
                                  "idempotency_key": "fixture-relationship-123"})
            self.assertEqual(send.call_count, 1)
            self.assertEqual(send.call_args[0][0].method, "GET")

    def test_nested_aggregates_and_relationships_in_aggregate_row_filter_stay_closed(self):
        cap = capability()["resource"]
        metric = {"aggregate_id": "count", "function": "count", "field_id": None,
                  "value_type": "integer", "operators": ["gte"]}
        for edge in cap["edges"]:
            edge["aggregates"] = [metric]
        nested = criteria()
        nested["where"]["where"] = {
            "kind": "aggregate", "edge_id": "role_packages", "aggregate_id": "count",
            "operator": "gte", "value": 1,
        }
        aggregate_filter = {**fixtures.CRITERIA, "where": {
            "kind": "aggregate", "edge_id": "profile_roles", "aggregate_id": "count",
            "operator": "gte", "value": 1,
            "where": criteria()["where"]["where"]["children"][1],
        }}
        for value in (nested, aggregate_filter):
            with self.subTest(value=value), self.assertRaises(ContractViolation):
                check_logical_path(value, cap)
