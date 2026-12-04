"""Protocol tests for the Superset owner, with synthetic HTTP responses only."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "saas_access_auth.py"


class SaaSAccessAuthTest(unittest.TestCase):
    def run_action(self, action, identity_status=200, identity_body=None, cookie=True):
        p = subprocess.Popen(
            [sys.executable, "-I", "-B", str(SCRIPT)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        init = {
            "schema_version": 1,
            "type": "initialize",
            "run_id": "synthetic-run",
            "action": action,
            "context": {
                "application_slug": "superset-isolated",
                "origin": "https://superset.example.invalid",
                "options": {
                    "login_path": "/login/authentik",
                    "identity_path": "/api/v1/me/",
                    "cookie_names": ["session"],
                },
            },
            "candidate": None,
        }
        p.stdin.write(json.dumps(init) + "\n")
        p.stdin.flush()
        calls = []
        final = None
        try:
            for _ in range(10):
                line = p.stdout.readline()
                if not line:
                    break
                msg = json.loads(line)
                self.assertEqual(msg["run_id"], init["run_id"])
                if msg.get("type") == "result":
                    final = msg
                    break
                calls.append(msg)
                if msg["method"] == "http.request":
                    path = msg["params"]["url"]
                    self.assertIn(path, ("/login/authentik", "/api/v1/me/"))
                    if path == "/login/authentik":
                        result = {
                            "status": 200,
                            "body": "<html>home</html>",
                            "headers": {},
                            "url": init["context"]["origin"] + "/",
                        }
                    else:
                        result = {
                            "status": identity_status,
                            "body": identity_body
                            if identity_body is not None
                            else json.dumps(
                                {"result": {"id": 17, "username": "employee"}}
                            ),
                            "headers": {},
                            "url": init["context"]["origin"] + path,
                        }
                elif msg["method"] == "cookie.select":
                    self.assertEqual(msg["params"]["names"], ["session"])
                    result = (
                        [
                            {
                                "name": "session",
                                "value": "synthetic-web-session",
                                "domain": "superset.example.invalid",
                                "path": "/",
                                "secure": True,
                                "http_only": True,
                                "same_site": "Lax",
                                "expires_at": None,
                            }
                        ]
                        if cookie
                        else []
                    )
                elif msg["method"] == "credential.propose":
                    self.assertEqual(msg["params"]["credential_kind"], "web_cookie")
                    self.assertNotIn("refresh_secret", msg["params"])
                    result = {"accepted": True}
                else:
                    self.fail("unexpected private operation")
                p.stdin.write(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "run_id": init["run_id"],
                            "id": msg["id"],
                            "result": result,
                        }
                    )
                    + "\n"
                )
                p.stdin.flush()
            p.stdin.close()
            p.wait(timeout=3)
            self.assertEqual(p.returncode, 0)
            self.assertEqual(p.stderr.read(), "")
            self.assertIsNotNone(final)
            return final, calls
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            p.stdout.close()
            p.stderr.close()

    def test_acquire_runs_original_login_and_selects_only_session(self):
        result, calls = self.run_action("Acquire")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            [c["method"] for c in calls],
            ["http.request", "cookie.select", "credential.propose"],
        )
        self.assertNotIn("local_user_id", result)

    def test_validate_uses_original_stable_local_id_and_proposes_rotated_cookie(self):
        result, calls = self.run_action("Validate")
        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["local_user_id"], "17")
        self.assertEqual(calls[0]["params"]["url"], "/api/v1/me/")
        self.assertNotIn("/login/authentik", json.dumps(calls))

    def test_html_or_username_without_id_does_not_count_as_identity(self):
        for body in (
            "<html>login</html>",
            json.dumps({"result": {"username": "employee"}}),
            json.dumps({"result": {"id": True}}),
        ):
            with self.subTest(body=body):
                result, calls = self.run_action("Validate", identity_body=body)
                self.assertEqual(result["status"], "unsupported")
                self.assertNotIn("credential.propose", [c["method"] for c in calls])

    def test_expiry_denial_and_transient_are_distinct_without_fallback(self):
        for status, expected in ((401, "expired"), (403, "denied"), (503, "transient")):
            with self.subTest(status=status):
                result, calls = self.run_action("Validate", identity_status=status)
                self.assertEqual(result["status"], expected)
                self.assertEqual(len(calls), 1)

    def test_missing_cookie_is_not_successful_authentication(self):
        result, _ = self.run_action("Acquire", cookie=False)
        self.assertEqual(result["status"], "interaction_required")


if __name__ == "__main__":
    unittest.main()
