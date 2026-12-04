"""Offline canonical restricted client -> actual Platform Research HTTP/service.

Provider networking and DATA completion are explicit fixture substitutions.
Identity is the Platform fixture principal, not a live authenticated Project key.
This is a bounded cross-layer contract bridge, never a live provider test.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import re
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform-root", type=Path, required=True)
    args = parser.parse_args()
    backend = args.platform_root / "audience-workflow/backend"
    sys.path.insert(0, str(backend))
    sys.path.insert(0, str(backend / "tests"))
    import pytest
    from audience_workflow.api.project_dependencies import get_project_registry
    from fastapi.testclient import TestClient

    from user_research.client import AudienceClient, AudienceClientConfig, SafeApiError
    from user_research.profiles import operation_specs_for_profile

    module_spec = importlib.util.spec_from_file_location(
        "actual_research_profile_fixture", backend / "tests/test_research_journey_http.py"
    )
    if module_spec is None or module_spec.loader is None:
        raise RuntimeError("platform_fixture_missing")
    fixture = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(fixture)
    selected = operation_specs_for_profile("mailchimp-invitation")
    calls = []
    apps = []
    created_research = []
    routes = []
    for operation, spec in selected.items():
        pattern = re.sub(r"\{([^}]+)\}", r"(?P<\1>[^/]+)", spec.path)
        routes.append((operation, spec, re.compile("^" + pattern + "$")))

    class ProfileTestClient:
        def __init__(self, app):
            apps.append(app)
            self.raw = TestClient(app)
            registry = app.dependency_overrides[get_project_registry]()
            project = registry.resolve_active(fixture.PROJECT_ID)
            self.client = AudienceClient(
                AudienceClientConfig(
                    personal_api_key="awpk_v2_" + "a" * 26 + "_" + "B" * 43,
                    base_url="http://127.0.0.1",
                    allow_localhost_http=True,
                    tool_profile="mailchimp-invitation",
                )
            )
            # Explicit offline fixture identity; API owner restriction remains real.
            self.client._verified_context = {
                "project_id": project.project_id,
                "binding_revision": project.binding_revision,
                "allowed_actions": sorted(
                    {spec.required_action for spec in selected.values() if spec.required_action}
                    | {"audience_sync.request"}
                ),
            }
            bridge = self

            class Transport:
                def open(self, request, timeout):
                    parsed = urlsplit(request.full_url)
                    assert parsed.netloc == "127.0.0.1"
                    response = bridge.raw.request(
                        request.method,
                        parsed.path + ("?" + parsed.query if parsed.query else ""),
                        content=request.data,
                        headers=dict(request.header_items()),
                    )
                    bridge.last_response = response
                    calls.append(
                        {
                            "method": request.method,
                            "path": parsed.path,
                            "status": response.status_code,
                        }
                    )
                    if response.status_code >= 400:
                        raise HTTPError(
                            request.full_url,
                            response.status_code,
                            "fixture",
                            {},
                            BytesIO(response.content),
                        )
                    return BytesIO(response.content)

            self.client._opener = Transport()

        def __enter__(self):
            self.raw.__enter__()
            return self

        def __exit__(self, *args):
            return self.raw.__exit__(*args)

        def invoke(self, method, path, **kwargs):
            for operation, spec, pattern in routes:
                match = pattern.fullmatch(path)
                if spec.method != method or match is None:
                    continue
                self.last_response = None
                try:
                    self.client.call(
                        operation,
                        path=match.groupdict(),
                        query={str(k): str(v) for k, v in kwargs.get("params", {}).items()},
                        body=kwargs.get("json"),
                    )
                except SafeApiError:
                    # Preserve expected actual API rejection cases, but never hide
                    # a canonical validation failure after an HTTP success.
                    response = getattr(self, "last_response", None)
                    if response is None or response.status_code < 400:
                        raise
                if operation.value == "personal_research_journey_create":
                    created_research.append(self.last_response.json()["research_id"])
                return self.last_response
            # Fixture setup independently tests old rename paths; these are not
            # model-callable profile operations and never enter the client surface.
            return self.raw.request(method, path, **kwargs)

        def post(self, path, **kwargs):
            return self.invoke("POST", path, **kwargs)

        def get(self, path, **kwargs):
            return self.invoke("GET", path, **kwargs)

        def patch(self, path, **kwargs):
            return self.invoke("PATCH", path, **kwargs)

    with pytest.MonkeyPatch.context() as monkeypatch, tempfile.TemporaryDirectory() as directory:
        generator = fixture.durable_noco.__wrapped__(Path(directory))
        durable = next(generator)
        try:
            monkeypatch.setattr(fixture, "TestClient", ProfileTestClient)
            fixture.test_public_create_native_form_optional_campaign_and_restart(
                monkeypatch, durable, False, None
            )
            from audience_workflow.services.research_warehouse import ResearchWarehouseReader

            async def warehouse_query(_reader, sql):
                assert created_research[0] in sql and "FormHttp" in sql
                if "SELECT watermark" in sql:
                    return [{"watermark": "fixture-cursor", "answer_snapshot_id": "123"}]
                assert "COUNT(DISTINCT response_id) AS unique_response_count" in sql
                return [{"unique_response_count": 1}]

            monkeypatch.setattr(ResearchWarehouseReader, "query", warehouse_query)
            with ProfileTestClient(apps[0]) as readback:
                path = (
                    f"/api/platform/v3/projects/{fixture.PROJECT_ID}/research/"
                    + created_research[0]
                    + "/journey"
                )
                status = readback.get(path)
                assert status.status_code == 200
                rate = readback.get(path + "/response-rate", params={"form_id": "FormHttp"})
                assert rate.status_code == 200
                assert rate.json()["unique_response_count"] == 1
                assert rate.json()["sent_count"] is None
                assert rate.json()["response_rate_percent"] is None
                # Complete the injected DATA witness with the actual fixture form
                # before testing the genuine normal Mailchimp request producer.
                asyncio.run(
                    durable[0].update_by_primary_key(
                        "research_execution_receipts",
                        "request_id",
                        "rrq_http_materialize",
                        {"form_id": "FormHttp"},
                    )
                )
                sync = readback.post(
                    path + "/operations",
                    json={
                        "operation": "sync_mailchimp",
                        "revision": 1,
                        "idempotency_key": "canonical-profile-sync-producer",
                        "source_materialization_run_id": "batch-http",
                        "expected_count": 2,
                    },
                )
                assert sync.status_code == 200, sync.text
                assert sync.json()["operation"] == "sync_mailchimp"
                assert sync.json()["source_materialization_run_id"] == "batch-http"
                assert sync.json()["state"] == "queued"

        finally:
            generator.close()
    assert any(call["path"].endswith("/campaign-draft") and call["status"] == 200 for call in calls)
    print(
        json.dumps(
            {
                "status": "passed",
                "profile": "mailchimp-invitation",
                "http_calls": len(calls),
                "live_effects": False,
                "data_completion": "fixture",
                "provider_network": "fixture",
                "identity": "fixture",
                "form_and_draft_service": "actual",
                "sync_request_producer": "actual",
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
