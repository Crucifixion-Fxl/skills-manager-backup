"""Real native Cookie/CSRF HTTP; only the external CLI is a synthetic boundary."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/saas_access_sql.py"


class SqlFlow(unittest.TestCase):
    def setUp(self):
        self.requests = []
        events = self.requests
        test = self
        self.bodies = []
        self.expected_sql = "select 1 limit 1"
        self.native_status = 200

        class Target(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, code, value, rotated=False):
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                if rotated:
                    self.send_header(
                        "Set-Cookie", "session=synthetic-rotated; Path=/; HttpOnly"
                    )
                self.end_headers()
                self.wfile.write(json.dumps(value).encode())

            def do_GET(self):
                events.append(self.path)
                if self.path == "/api/v1/me/":
                    return self.reply(
                        200, {"result": {"id": 17, "username": "employee"}}
                    )
                if self.path == "/api/v1/security/csrf_token/":
                    return self.reply(200, {"result": "synthetic-csrf"}, True)
                self.reply(404, {})

            def do_POST(self):
                events.append(self.path)
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                test.bodies.append(body)
                if (
                    self.headers.get("Cookie") == "session=synthetic-rotated"
                    and self.headers.get("X-CSRFToken") == "synthetic-csrf"
                    and self.headers.get("Referer", "").endswith("/sqllab/")
                    and body["sql"] == test.expected_sql
                ):
                    return self.reply(
                        test.native_status,
                        {
                            "status": "success",
                            "query_id": 42,
                            "data": [{"v": 1}],
                            "columns": [{"name": "v"}],
                        },
                    )
                self.reply(403, {})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Target)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.origin = "http://127.0.0.1:" + str(self.server.server_port)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cli = Path(self.temp.name) / "saas-access"
        session = {
            "schema_version": 3,
            "application_slug": "superset-fixture",
            "credential_kind": "web_cookie",
            "origin": self.origin,
            "cookies": [
                {
                    "name": "session",
                    "value": "synthetic-old",
                    "domain": "127.0.0.1",
                    "path": "/",
                }
            ],
            "headers": {},
            "auth_context": {"profile_id": "fixture-profile", "local_user_id": "17"},
        }
        replies = {
            "show": {"profile": {"profile_id": "fixture-profile", "name": "work"}},
            "apps": {
                "applications": [
                    {"slug": "superset-fixture", "launch_url": self.origin + "/"}
                ]
            },
            "run": session,
        }
        self.cli.write_text(
            "#!"
            + sys.executable
            + "\nimport json,sys\nreplies="
            + repr(replies)
            + '\nkey="show" if "show" in sys.argv else "apps" if "apps" in sys.argv else "run"\nprint(json.dumps(replies[key]))\n'
        )
        self.cli.chmod(0o700)

    def call(self, sql, db=True, limit=None, from_file=False):
        command = [
            sys.executable,
            "-B",
            str(SCRIPT),
            "--cli",
            str(self.cli),
            "--origin",
            self.origin,
            "--sql",
            sql,
            "--format",
            "rows",
        ]
        if db:
            command += ["--db", "2"]
        if limit is not None:
            command += ["--limit", str(limit)]
        if from_file:
            source = Path(self.temp.name) / "statement.sql"
            source.write_text(sql)
            sql_index = command.index("--sql")
            command[sql_index:sql_index + 2] = ["--file", str(source)]
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            env={
                **os.environ,
                "SUPERSET_USERNAME": "synthetic-unused",
                "SUPERSET_PASSWORD": "synthetic-unused",
            },
        )

    def test_rows_are_returned_using_original_cookie_and_csrf(self):
        result = self.call("select 1 limit 1")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(json.loads(result.stdout), [{"v": 1}])
        self.assertEqual(
            self.requests,
            ["/api/v1/me/", "/api/v1/security/csrf_token/", "/api/v1/sqllab/execute/"],
        )
        self.assertNotIn("synthetic", result.stdout)

    def test_legacy_sla_limit_is_an_api_parameter_not_a_sql_rewrite(self):
        self.expected_sql = "select 1"
        script = (
            SCRIPT.parents[3] / "observability/sla-alert-analysis/scripts/run_sql.sh"
        )
        result = subprocess.run(
            ["bash", str(script), "--sql", "select 1", "--db", "2", "--limit", "1"],
            capture_output=True,
            text=True,
            timeout=10,
            env={
                **os.environ,
                "SUPERSET_AUTH_MODE": "cli",
                "SUPERSET_BASE_URL": self.origin,
                "SAAS_ACCESS_CLI": str(self.cli),
            },
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        value = json.loads(result.stdout)
        self.assertEqual(value["rows"], 1)
        self.assertEqual(value["data"], [{"v": 1}])
        self.assertEqual(self.bodies[0]["sql"], "select 1")
        self.assertEqual(self.bodies[0]["queryLimit"], 1)

    def test_cost_cli_keeps_private_file_target_url(self):
        script = (
            SCRIPT.parents[3]
            / "infrastructure/cloud-cost-optimization/scripts/superset_sql.sh"
        )
        credentials = Path(self.temp.name) / "source.env"
        credentials.write_text("SUPERSET_URL=" + self.origin + "\n")
        credentials.chmod(0o600)
        env = {
            **os.environ,
            "SUPERSET_AUTH_MODE": "cli",
            "SAAS_ACCESS_CLI": str(self.cli),
            "SUPERSET_CRED_FILE": str(credentials),
        }
        env.pop("SUPERSET_URL", None)
        result = subprocess.run(
            ["bash", str(script), "select 1 limit 1"],
            capture_output=True,
            text=True,
            timeout=10,
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout), [{"v": 1}])

    def test_sql_is_forwarded_unchanged_and_native_server_decides(self):
        statements = [
            "SELECT 1",
            "-- supplied comment\nSELECT 1 LIMIT 1",
            "SELECT 1; SELECT 2 LIMIT 1",
            "SELECT * FROM synthetic_table LIMIT 2000",
            "DELETE FROM synthetic_table WHERE id = 17",
            "CREATE TABLE synthetic_table (id INTEGER)",
            "SELECT 1 INTO OUTFILE '/tmp/synthetic-export' LIMIT 1",
        ]
        for statement in statements:
            with self.subTest(statement=statement):
                self.expected_sql = statement
                self.requests.clear()
                self.bodies.clear()
                result = self.call(statement)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.bodies[0]["sql"], statement)
                self.assertEqual(json.loads(result.stdout), [{"v": 1}])
                self.assertEqual(self.requests, ["/api/v1/me/", "/api/v1/security/csrf_token/", "/api/v1/sqllab/execute/"])

    def test_file_sql_and_caller_limit_are_not_rewritten_or_capped(self):
        self.expected_sql = "/* supplied */\nSELECT 1;\n"
        result = self.call(self.expected_sql, limit=2500, from_file=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.bodies[0]["sql"], "/* supplied */\nSELECT 1;\n")
        self.assertEqual(self.bodies[0]["queryLimit"], 2500)

    def test_native_permission_denial_is_preserved_without_retry(self):
        self.expected_sql = "DELETE FROM synthetic_table WHERE id = 17"
        self.native_status = 403
        result = self.call(self.expected_sql)
        self.assertEqual(result.returncode, 5, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["error"]["code"], "saas_resource_denied_or_missing")
        self.assertEqual(len(self.bodies), 1)
        self.assertNotIn("synthetic-old", result.stdout + result.stderr)
        self.assertNotIn("synthetic-rotated", result.stdout + result.stderr)

    def test_database_must_be_explicit_before_any_api(self):
        result = self.call("SELECT 1", db=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.requests, [])


if __name__ == "__main__":
    unittest.main()
