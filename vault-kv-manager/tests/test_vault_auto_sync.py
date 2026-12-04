"""vault_auto_sync.py against a fake Vault and a fake service."""
import importlib.util
import io
import json
import os
import stat
import tempfile
import threading
import time
import unittest
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

SPEC = importlib.util.spec_from_file_location(
    "vault_auto_sync", Path(__file__).resolve().parents[1] / "scripts" / "vault_auto_sync.py")
cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cli)


class Fake(BaseHTTPRequestHandler):
    state = {}

    def answer(self, status, body):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_GET(self):  # noqa: N802
        s, token = Fake.state, self.headers.get("X-Vault-Token")
        if self.path == "/v1/auth/token/lookup-self":
            if token != s["good"]:
                return self.answer(403, {"errors": ["permission denied"]})
            return self.answer(200, {"data": {"display_name": "oidc-dev@a4x.io", "ttl": s["ttl"], "renewable": True}})
        if self.path.startswith("/v1/auth/oidc/oidc/callback"):
            s["callback"] = self.path
            ok = "code=c1" in self.path and "state=s1" in self.path and "client_nonce=" + s["nonce"] in self.path
            return self.answer(200, {"auth": {"client_token": s["good"]}}) if ok else self.answer(400, {"errors": ["bad"]})
        if self.path.startswith("/v1/submissions/"):
            s["polls"] += 1
            if s["polls"] <= s.get("poll_failures", 0):
                return self.answer(502, {"error": "upstream"})
            return self.answer(200, {"id": "i1", "state": "written" if s["polls"] > 1 else "pending"})
        self.answer(404, {})

    def do_POST(self):  # noqa: N802
        s = Fake.state
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path == "/v1/auth/oidc/oidc/auth_url":
            s["nonce"] = body["client_nonce"]
            return self.answer(200, {"data": {"auth_url": "https://sso.example/authorize?x=1&amp;y=2"}})
        if self.path == "/v1/auth/token/renew-self":
            s["renewed"] += 1
            return self.answer(200, {})
        if self.path == "/v1/submissions":
            s["submitted"] = body
            if self.headers.get("X-Vault-Token") != s["good"]:
                return self.answer(401, {"error": "unauthorized"})
            if body["repository"] == "other":
                return self.answer(403, {"error": "forbidden"})
            return self.answer(200, {"id": "i1", "state": "pending", "keys": sorted(body["values"])})
        self.answer(404, {})

    def log_message(self, *_):
        pass


class Tests(unittest.TestCase):
    def setUp(self):
        Fake.state = {"good": "tok-good", "ttl": 20000, "renewed": 0, "polls": 0}
        self.server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.home = tempfile.TemporaryDirectory()
        for patch in (mock.patch.dict(os.environ, {"VAULT_AUTO_SYNC_HOME": self.home.name}),
                      mock.patch.object(cli, "SERVICE", self.url),
                      mock.patch.dict(cli.LOGIN_VAULT, {"staging-cn": self.url})):
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.home.cleanup)

    def run_cli(self, *argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), mock.patch("sys.stdin", io.StringIO(stdin)):
            code = cli.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_cached_token_is_reused_and_renewed_when_low(self):
        cli.save_token(self.url, "tok-good")
        self.assertEqual(stat.S_IMODE(cli.token_file(self.url).stat().st_mode), 0o600)
        with mock.patch.object(cli, "browser_login", side_effect=AssertionError("no browser expected")):
            self.assertEqual(self.run_cli("login", "--instance", "staging-cn")[0], 0)
            self.assertEqual(Fake.state["renewed"], 0)
            Fake.state["ttl"] = 600
            self.assertEqual(self.run_cli("login", "--instance", "staging-cn")[0], 0)
            self.assertEqual(Fake.state["renewed"], 1)

    def test_expired_token_logs_in_by_pasted_address_and_is_saved(self):
        cli.save_token(self.url, "tok-old")
        code, _, err = self.run_cli("login", "--instance", "staging-cn", "--paste",
                                    stdin="http://localhost:8250/oidc/callback?code=c1&state=s1\n")
        self.assertEqual(code, 0, err)
        self.assertIn("https://sso.example/authorize?x=1&y=2", err)  # Vault escapes it; printed unescaped
        self.assertNotIn("&amp;", err)
        self.assertEqual(cli.read_token(self.url), "tok-good")
        self.assertNotIn("tok-good", err)

    def test_browser_login_takes_the_local_callback(self):
        def visit(_url):
            def later():
                time.sleep(0.2)
                urllib.request.urlopen(f"http://127.0.0.1:{cli.CALLBACK_PORT}/oidc/callback?code=c1&state=s1").read()
            threading.Thread(target=later, daemon=True).start()
        with mock.patch.object(cli.webbrowser, "open", side_effect=visit):
            code, _, err = self.run_cli("login", "--instance", "staging-cn")
        self.assertEqual(code, 0, err)
        self.assertEqual(cli.read_token(self.url), "tok-good")

    def test_submit_sends_values_from_stdin_and_never_prints_them(self):
        cli.save_token(self.url, "tok-good")
        self.enterContext(mock.patch.object(cli.time, "sleep"))
        code, out, err = self.run_cli("submit", "--instance", "staging-cn", "--repository", "order-sync", "--reason", "r",
                                      "--values-file", "-", "--wait", "1", stdin='{"DB_PASSWORD": "s3cret-value"}')
        self.assertEqual(code, 0, err)
        sent = Fake.state["submitted"]
        self.assertEqual((sent["instance"], sent["secret"], sent["values"]), ("staging-cn", "config", {"DB_PASSWORD": "s3cret-value"}))
        self.assertTrue(sent["request_id"].startswith("cli-"))
        self.assertNotIn("s3cret-value", out + err)
        self.assertEqual(json.loads(out)["state"], "written")

    def test_failed_status_query_is_reported_while_waiting(self):
        cli.save_token(self.url, "tok-good")
        self.enterContext(mock.patch.object(cli.time, "sleep"))
        Fake.state["poll_failures"] = 1
        code, out, err = self.run_cli("status", "--instance", "staging-cn", "--id", "i1", "--wait", "1")
        self.assertEqual(code, 1, err)
        self.assertIn("HTTP 502", err)
        Fake.state.update(polls=0, poll_failures=2)
        receipt = cli.wait("tok-good", {"id": "i1", "state": "pending"}, 5)
        self.assertEqual(receipt["state"], "written")

    def test_prod_logs_in_to_the_regional_builder_vault_and_other_names_are_refused(self):
        for region in ("us", "eu", "cn"):
            self.assertEqual(cli.LOGIN_VAULT[f"prod-{region}"], f"https://vault-{region}.builder.addx.live")
        with self.assertRaises(SystemExit):
            self.run_cli("login", "--instance", "pre-cn")

    def test_refusals_and_bad_values(self):
        cli.save_token(self.url, "tok-good")
        code, _, err = self.run_cli("submit", "--instance", "staging-cn", "--repository", "other", "--reason", "r",
                                    "--values-file", "-", stdin='{"A": "1"}')
        self.assertEqual(code, 1)
        self.assertIn("HTTP 403", err)
        code, _, err = self.run_cli("submit", "--instance", "staging-cn", "--repository", "cloud/Order_Sync",
                                    "--reason", "r", "--values-file", "-", stdin='{"A": "1"}')
        self.assertEqual(code, 1)
        self.assertIn("order-sync", err)
        for bad in ('{"A": 1}', "{}", "not json", '["A"]'):
            code, _, err = self.run_cli("submit", "--instance", "staging-cn", "--repository", "order-sync", "--reason", "r",
                                        "--values-file", "-", stdin=bad)
            self.assertEqual(code, 1, bad)


if __name__ == "__main__":
    unittest.main()
