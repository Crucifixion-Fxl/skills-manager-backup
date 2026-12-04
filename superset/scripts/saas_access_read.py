"""Compatible Superset GET command using the shared private SaaS consumer."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / "security/authentik-saas-cli/scripts")
)
from session_client import CLI, Failure
from owner_request import check_request, consume

ROOT = Path(__file__).resolve().parents[1]


def read(args):
    config = json.loads((ROOT / "references/cli-access.json").read_text())
    check_request(config, args.path, "GET", None)
    cli = CLI(args.cli, args.profile, args.expect_profile_id, args.config_mode)
    cli.pin()
    session = cli.acquire(args.application, ROOT / "references/auth-contract.json")
    try:
        value = consume(session, config, args.path)
    except Failure as error:
        if error.http_status not in (403, 404):
            raise
        # Preserve the original command's public denial shape without a retry.
        return {
            "application_slug": args.application,
            "http_status": error.http_status,
            "error": {"code": error.code},
        }, error.exit_code
    return {
        "application_slug": args.application,
        "http_status": value["http_status"],
        "local_user_id": value["local_user_id"],
        "data": value["data"],
    }, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--application", required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--profile")
    parser.add_argument("--cli")
    parser.add_argument("--expect-profile-id")
    parser.add_argument(
        "--config-mode", choices=("managed", "custom"), default="managed"
    )
    args = parser.parse_args()
    try:
        value, code = read(args)
    except Failure as error:
        value, code = {"error": {"code": error.code}}, error.exit_code
    except (OSError, ValueError, KeyError, TypeError):
        value, code = {"error": {"code": "owner_contract_invalid"}}, 2
    print(json.dumps(value, separators=(",", ":")))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
