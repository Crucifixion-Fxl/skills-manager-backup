"""Business entry tests: credentials stay in the script's private subprocess pipe."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "saas_access_read.py"


class BusinessReadTest(unittest.TestCase):
    def setUp(self):
        class Target(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self.server.seen.append(self.path)
                if self.headers.get("Cookie") != "session=synthetic-private-cookie":
                    self.send_response(401)
                    self.end_headers()
                    return
                if self.path == "/api/v1/me/":
                    ids = getattr(self.server, "me_ids", [17])
                    index = getattr(self.server, "me_calls", 0)
                    self.server.me_calls = index + 1
                    user_id = ids[min(index, len(ids) - 1)]
                else:
                    user_id = 7
                if self.path == getattr(self.server, "error_path", None):
                    self.send_response(self.server.error_status)
                    self.send_header("Content-Type", "text/html")
                    self.end_headers()
                    try:
                        self.wfile.write(self.server.error_body)
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                    return
                code = 404 if self.path.endswith("/8") else 200
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(
                    json.dumps(
                        {"result": {"id": user_id}}
                    ).encode()
                )

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Target)
        self.server.seen = []
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        bin_dir = root / "bin"
        bin_dir.mkdir()
        self.origin = "http://127.0.0.1:" + str(self.server.server_port)
        self.payload = {
            "schema_version": 3,
            "application_slug": "superset-isolated",
            "origin": self.origin,
            "credential_kind": "web_cookie",
            "cookies": [
                {
                    "name": "session",
                    "value": "synthetic-private-cookie",
                    "domain": "127.0.0.1",
                    "path": "/",
                    "secure": False,
                }
            ],
            "headers": {},
            "auth_context": {
                "local_user_id": "17",
                "subject_uid": "synthetic-employee",
                "profile_id": "fixed-test-profile",
                "profile_kind": "employee",
            },
        }
        self.file = root / "private.json"
        cli = bin_dir / "saas-access"
        cli.write_text(
            "#!"
            + sys.executable
            + "\nimport json,os,sys\nx=json.load(open(os.environ['PRIVATE_TEST_PAYLOAD']))\nif 'show' in sys.argv: print(json.dumps({'profile':{'profile_id':'fixed-test-profile','name':'employee'}}));sys.exit(0)\nif x.get('fail'): print('synthetic-private-cookie',file=sys.stderr);sys.exit(4)\nif x.get('fail_exit'): print(json.dumps({'schema_version':1,'error':{'code':x['fail_code']}}));sys.exit(x['fail_exit'])\nprint(json.dumps(x))\n"
        )
        cli.chmod(0o700)
        self.env = dict(
            os.environ,
            PATH=str(bin_dir) + os.pathsep + os.environ.get("PATH", ""),
            PRIVATE_TEST_PAYLOAD=str(self.file),
        )

    def invoke(self, path="/api/v1/dashboard/7"):
        self.file.write_text(json.dumps(self.payload))
        self.file.chmod(0o600)
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(SCRIPT),
                "--application",
                "superset-isolated",
                "--path",
                path,
            ],
            env=self.env,
            capture_output=True,
            timeout=10,
        )
        self.assertNotIn(b"synthetic-private-cookie", result.stdout + result.stderr)
        return result, json.loads(result.stdout)

    def test_reads_original_allowed_resource_without_exposing_cookie(self):
        result, value = self.invoke()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(value["http_status"], 200)
        self.assertEqual(value["data"]["result"]["id"], 7)

    def test_existing_read_command_can_read_a_new_native_api_path(self):
        result, value = self.invoke("/api/v1/me/roles/")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(value["http_status"], 200)
        self.assertEqual(self.server.seen, ["/api/v1/me/", "/api/v1/me/roles/"])

    def test_identity_is_verified_before_any_new_business_path(self):
        self.payload["auth_context"]["local_user_id"] = "18"
        result, value = self.invoke("/api/v1/me/roles/")
        self.assertEqual(result.returncode, 6)
        self.assertEqual(value["error"]["code"], "saas_identity_mismatch")
        self.assertEqual(self.server.seen, ["/api/v1/me/"])

    def test_foreign_and_traversal_paths_never_receive_the_cookie(self):
        for path in ("//foreign.invalid/api", "/api/../outside", "/api/%2e%2e/outside"):
            with self.subTest(path=path):
                result, value = self.invoke(path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(self.server.seen, [])

    def test_preserves_original_permission_denial(self):
        result, value = self.invoke("/api/v1/dashboard/8")
        self.assertEqual(result.returncode, 5)
        self.assertEqual(value["http_status"], 404)

    def test_non_json_denials_preserve_native_error_classification(self):
        self.server.error_path = "/api/v1/me/roles/"
        self.server.error_body = b"<html>native rejection</html>"
        for status, exit_code, error_code in (
            (401, 4, "saas_session_expired"),
            (403, 5, "saas_resource_denied_or_missing"),
            (404, 5, "saas_resource_denied_or_missing"),
        ):
            with self.subTest(status=status):
                self.server.error_status = status
                result, value = self.invoke(self.server.error_path)
                self.assertEqual(result.returncode, exit_code, result.stdout + result.stderr)
                self.assertEqual(value["error"]["code"], error_code)
                if status in (403, 404):
                    self.assertEqual(value["http_status"], status)

    def test_large_denial_body_cannot_hide_native_permission_status(self):
        self.server.error_path = "/api/v1/me/roles/"
        self.server.error_body = b"x" * (1048576 + 1)
        for status in (403, 404):
            with self.subTest(status=status):
                self.server.error_status = status
                result, value = self.invoke(self.server.error_path)
                self.assertEqual(result.returncode, 5, result.stdout + result.stderr)
                self.assertEqual(value["http_status"], status)

    def test_html_200_is_still_a_protocol_failure(self):
        self.server.error_path = "/api/v1/me/roles/"
        self.server.error_status = 200
        self.server.error_body = b"<html>not an API response</html>"
        result, value = self.invoke(self.server.error_path)
        self.assertEqual(result.returncode, 3)
        self.assertEqual(value["error"]["code"], "response_invalid")

    def test_current_user_result_is_the_verified_subject(self):
        self.server.me_ids = [17, 18]
        result, value = self.invoke("/api/v1/me/")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(str(value["data"]["result"]["id"]), value["local_user_id"])
        self.assertEqual(self.server.seen, ["/api/v1/me/"])

    def test_current_user_mismatch_is_not_business_success(self):
        self.payload["auth_context"]["local_user_id"] = "18"
        result, value = self.invoke("/api/v1/me/")
        self.assertEqual(result.returncode, 6)
        self.assertEqual(value["error"]["code"], "saas_identity_mismatch")

    def test_cli_failure_stays_sanitized_without_password_fallback(self):
        self.payload = {"fail": True}
        result, value = self.invoke()
        self.assertEqual(result.returncode, 3)
        self.assertEqual(value["error"]["code"], "saas_access_failed")

    def test_cli_denial_identity_and_context_errors_keep_their_classification(self):
        for exit_code, code in (
            (5, "application_access_denied"),
            (5, "sso_denied"),
            (6, "saas_identity_mismatch"),
            (7, "profile_context_changed"),
        ):
            with self.subTest(code=code):
                self.payload = {"fail_exit": exit_code, "fail_code": code}
                result, value = self.invoke()
                self.assertEqual(result.returncode, exit_code)
                self.assertEqual(value["error"]["code"], code)
                self.assertEqual(self.server.seen, [])

    def test_unknown_cli_error_text_is_never_forwarded(self):
        self.payload = {"fail_exit": 6, "fail_code": "synthetic-private-cookie"}
        result, value = self.invoke()
        self.assertEqual(result.returncode, 3)
        self.assertEqual(value["error"]["code"], "saas_access_failed")


if __name__ == "__main__":
    unittest.main()
