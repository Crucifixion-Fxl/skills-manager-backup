#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Write application secrets through vault-auto-sync.

Only the Python standard library is used. The login token is kept in a
private file so people log in once and not for every command; values are read
from a file or stdin and are never printed or put on the command line.

  vault_auto_sync.py login  --instance staging-cn
  vault_auto_sync.py submit --instance staging-cn --repository order-sync \
      --reason "rotate db password" --values-file /abs/path/values.json
  vault_auto_sync.py status --instance staging-cn --id <id>

staging-<us|eu|cn> is written at once; prod-<us|eu|cn> waits for a two-step
Feishu approval (repository Maintainer, then SRE) and returns pending until then.
"""
from __future__ import annotations

import argparse
import html
import http.server
import json
import os
import re
import secrets
import stat
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

SERVICE = "https://vault-auto-sync.addx.live"
# instance -> the Vault people log in to for it.
LOGIN_VAULT = {
    "staging-us": "https://vault-us.builder.addx.live",
    "staging-eu": "https://vault-eu.builder.addx.live",
    "staging-cn": "https://vault-cn.builder.addx.live",
    # prod: people still log in to the Builder Vault of the region; the service
    # writes after a two-step Feishu approval (repository Maintainer, then SRE).
    "prod-us": "https://vault-us.builder.addx.live",
    "prod-eu": "https://vault-eu.builder.addx.live",
    "prod-cn": "https://vault-cn.builder.addx.live",
}
CALLBACK_PORT = 8250  # the only local port the Vault login role allows
REDIRECT = f"http://localhost:{CALLBACK_PORT}/oidc/callback"
RENEW_BELOW = 2 * 3600  # seconds left at which the token is renewed
LOGIN_TIMEOUT = 300


# The name gitlab-vault-sync derives from a repository: lower case, runs of other
# characters as one '-', no leading or trailing '-', 2-31 characters.
REPOSITORY_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,29}[a-z0-9]")


class Failure(Exception):
    pass


def call(method: str, url: str, token: str = "", body: dict | None = None, timeout: int = 40):
    """Returns (status, parsed JSON or {})."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("X-Vault-Token", token)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    except (urllib.error.URLError, OSError) as error:
        raise Failure(f"cannot reach {urllib.parse.urlsplit(url).netloc}: {error}") from error
    try:
        return status, json.loads(raw) if raw else {}
    except ValueError:
        return status, {}


def token_file(vault: str) -> Path:
    base = Path(os.environ.get("VAULT_AUTO_SYNC_HOME") or Path.home() / ".config" / "vault-auto-sync")
    return base / (urllib.parse.urlsplit(vault).netloc + ".token")


def read_token(vault: str) -> str:
    path = token_file(vault)
    try:
        if stat.S_IMODE(path.stat().st_mode) & 0o077:
            path.chmod(0o600)
        return path.read_text().strip()
    except FileNotFoundError:
        return ""


def save_token(vault: str, token: str) -> None:
    path = token_file(vault)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as handle:
        handle.write(token)


def usable(vault: str, token: str) -> tuple[bool, str]:
    """Is the token accepted? Renews it when it is about to run out."""
    if not token:
        return False, ""
    status, answer = call("GET", vault + "/v1/auth/token/lookup-self", token)
    if status != 200:
        return False, ""
    data = answer.get("data") or {}
    name, ttl = data.get("display_name") or "", int(data.get("ttl") or 0)
    if ttl and ttl < RENEW_BELOW and data.get("renewable"):
        status, _ = call("POST", vault + "/v1/auth/token/renew-self", token, {})
        if status != 200 and ttl < 60:
            return False, ""
    return True, name


class Callback(http.server.BaseHTTPRequestHandler):
    result: dict = {}

    def do_GET(self):  # noqa: N802
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        if self.path.startswith("/oidc/callback") and "code" in query and "state" in query:
            Callback.result.update(code=query["code"][0], state=query["state"][0])
            text = "登录完成,可以关掉这个页面。"
        else:
            text = "不是登录回调。"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode())

    def log_message(self, *_):
        pass


def browser_login(vault: str, paste: bool) -> str:
    nonce = secrets.token_urlsafe(24)
    status, answer = call("POST", vault + "/v1/auth/oidc/oidc/auth_url", body={"role": "", "redirect_uri": REDIRECT, "client_nonce": nonce})
    url = (answer.get("data") or {}).get("auth_url")
    # Vault with the Authentik provider (2026-12) returns the address HTML-escaped (&amp;); a
    # browser given it literally gets parameters named "amp;code_challenge" and the login fails.
    url = html.unescape(url) if isinstance(url, str) else url
    if status != 200 or not url:
        raise Failure(f"{vault} did not return a login address (HTTP {status})")
    Callback.result = {}
    server = None
    if not paste:
        try:
            server = http.server.HTTPServer(("127.0.0.1", CALLBACK_PORT), Callback)
        except OSError:
            paste = True
    print(f"请在浏览器里用公司账号登录(Authentik):\n\n  {url}\n", file=sys.stderr)
    if server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        webbrowser.open(url)
        deadline = time.time() + LOGIN_TIMEOUT
        while not Callback.result and time.time() < deadline:
            time.sleep(0.3)
        server.shutdown()
        server.server_close()
        if not Callback.result:
            raise Failure("no login within 5 minutes; run again, or use --paste on a machine without a browser")
    else:
        # No browser on this machine: after logging in elsewhere the browser
        # ends on a localhost address that fails to load; that address is pasted here.
        print("登录后浏览器会跳到一个打不开的 localhost 地址,1 分钟内把地址栏里的完整地址粘贴到这里后回车:", file=sys.stderr)
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(sys.stdin.readline().strip()).query)
        if "code" not in query or "state" not in query:
            raise Failure("that address has no code and state")
        Callback.result = {"code": query["code"][0], "state": query["state"][0]}
    query = urllib.parse.urlencode({**Callback.result, "client_nonce": nonce})
    status, answer = call("GET", vault + "/v1/auth/oidc/oidc/callback?" + query)
    token = (answer.get("auth") or {}).get("client_token")
    if status != 200 or not token:
        raise Failure(f"{vault} refused the login (HTTP {status}): {'; '.join(answer.get('errors') or [])}")
    return token


def login(instance: str, paste: bool = False, interactive: bool = True) -> str:
    vault = LOGIN_VAULT.get(instance)
    if not vault:
        raise Failure(f"unknown instance {instance!r}; one of {', '.join(sorted(LOGIN_VAULT))}")
    token = read_token(vault)
    ok, name = usable(vault, token)
    if not ok:
        if not interactive:
            raise Failure(f"not logged in to {vault}; run: login --instance {instance}")
        token = browser_login(vault, paste)
        save_token(vault, token)
        ok, name = usable(vault, token)
        if not ok:
            raise Failure("the new token is not accepted")
    print(f"logged in to {vault} as {name}", file=sys.stderr)
    return token


def explain(status: int, answer: dict) -> str:
    hints = {
        401: "登录已失效,重新执行 login",
        403: "你不是这个仓库的成员(需要 Developer 及以上,用公司邮箱);刚加入的话等同步(约 30 分钟)后重新 login",
        409: "这个 request_id 已用于另一份内容,换一个",
        502: "服务暂时不可用,用同一个 request_id 重试",
    }
    return f"HTTP {status}: {answer.get('error', '')}" + (f"({hints[status]})" if status in hints else "")


def show(receipt: dict) -> None:
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


def wait(token: str, receipt: dict, seconds: int) -> dict:
    deadline = time.time() + seconds
    while receipt.get("state") in ("pending", "approved") and time.time() < deadline:
        time.sleep(15)
        status, answer = call("GET", f"{SERVICE}/v1/submissions/{receipt['id']}", token)
        if status == 200:
            receipt = answer
        elif status == 401:
            raise Failure(explain(status, answer))
        else:
            print(f"warning: status query failed, {explain(status, answer)}; still waiting", file=sys.stderr)
    return receipt


def load_values(path: str) -> dict:
    raw = sys.stdin.read() if path == "-" else Path(path).read_text()
    try:
        values = json.loads(raw)
    except ValueError as error:
        raise Failure('values must be a JSON object such as {"DB_PASSWORD": "..."}') from error
    if not isinstance(values, dict) or not values or not all(isinstance(v, str) for v in values.values()):
        raise Failure("values must be a non-empty JSON object whose values are all strings")
    return values


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("login", "submit", "status"):
        command = commands.add_parser(name)
        command.add_argument("--instance", required=True, choices=sorted(LOGIN_VAULT))
        command.add_argument("--paste", action="store_true", help="no browser on this machine: paste the final address instead")
        if name == "submit":
            command.add_argument("--repository", required=True, help="the repository's name, not its full path")
            command.add_argument("--secret", default="config")
            command.add_argument("--reason", required=True)
            command.add_argument("--values-file", required=True, help='JSON object of key -> value; "-" reads stdin')
            command.add_argument("--request-id", help="reuse the one of a failed attempt to retry it")
        if name in ("submit", "status"):
            command.add_argument("--wait", type=int, default=0, metavar="SECONDS", help="poll until decided or this long")
        if name == "status":
            command.add_argument("--id", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "submit" and not REPOSITORY_NAME.fullmatch(args.repository):
            raise Failure("--repository is the repository's name: lower case, other characters as '-', "
                          "2-31 characters (e.g. cloud/Order_Sync -> order-sync)")
        values = load_values(args.values_file) if args.command == "submit" else None
        token = login(args.instance, args.paste)
        if args.command == "login":
            return 0
        if args.command == "submit":
            body = {"request_id": args.request_id or "cli-" + secrets.token_hex(12), "instance": args.instance,
                    "repository": args.repository, "secret": args.secret, "reason": args.reason,
                    "values": values}
            print(f"request_id {body['request_id']}", file=sys.stderr)
            status, answer = call("POST", SERVICE + "/v1/submissions", token, body)
        else:
            status, answer = call("GET", f"{SERVICE}/v1/submissions/{args.id}", token)
        if status != 200:
            raise Failure(explain(status, answer))
        if args.wait:
            answer = wait(token, answer, args.wait)
        show(answer)
        return 0 if answer.get("state") == "written" else 2
    except Failure as failure:
        print(f"error: {failure}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
