"""Original Superset Cookie SQL consumer; legacy callers may opt into this path."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / "security/authentik-saas-cli/scripts")
)
from session_client import CLI, Failure
from owner_request import choose_application, consume

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    config = json.loads((ROOT / "references/cli-access.json").read_text())
    contract = json.loads((ROOT / "references/auth-contract.json").read_text())
    sql = Path(args.file).read_text() if args.file else args.sql
    if not args.list_databases:
        if not sql:
            raise Failure("sql_required", 2)
        if not args.db or args.db <= 0:
            raise Failure("database_selection_required", 2)
    cli = CLI(args.cli, args.profile, args.expect_profile_id)
    cli.pin()
    application = args.application
    if not application:
        application = choose_application(
            cli.run(["apps"])["applications"], contract, args.origin
        )
    session = cli.acquire(application, ROOT / "references/auth-contract.json")
    if args.origin and session.origin != args.origin.rstrip("/"):
        raise Failure("credential_audience_denied", 5)
    if args.list_databases:
        result = consume(session, config, "/api/v1/database/")["data"]
        return {
            "databases": [
                {key: item.get(key) for key in ("id", "database_name", "backend")}
                for item in result["result"]
            ]
        }
    body = {
        "database_id": args.db,
        "sql": sql,
        "queryLimit": args.limit,
        "runAsync": False,
        "select_as_cta": False,
    }
    if args.schema:
        body["schema"] = args.schema
    path = "/api/v1/sqllab/execute/"
    value = consume(session, config, path, "POST", body)["data"]
    if value.get("errors") or value.get("status") in ("failed", "error"):
        raise Failure("saas_query_failed", 5)
    if args.format == "rows":
        return value.get("data", value)
    if args.format == "raw":
        return value
    return {
        "status": value.get("status"),
        "query_id": value.get("query_id"),
        "rows": len(value.get("data", [])),
        "columns": [item["name"] for item in value.get("columns", [])],
        "data": value.get("data"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sql")
    parser.add_argument("--file")
    parser.add_argument("--db", type=int)
    parser.add_argument("--schema")
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--list-databases", action="store_true")
    parser.add_argument(
        "--select-only", action="store_true",
        help="Deprecated compatibility flag; SQL permissions are checked by Superset/database",
    )
    parser.add_argument(
        "--origin",
        default=os.environ.get("SUPERSET_BASE_URL")
        or os.environ.get("SUPERSET_URL", "https://superset-us.addx.live"),
    )
    parser.add_argument(
        "--application", default=os.environ.get("SAAS_ACCESS_APPLICATION")
    )
    parser.add_argument("--profile")
    parser.add_argument("--expect-profile-id")
    parser.add_argument("--cli")
    parser.add_argument("--format", choices=["sla", "rows", "raw"], default="sla")
    args = parser.parse_args()
    if args.select_only:
        print("--select-only is deprecated and no longer enforces SQL restrictions locally.", file=sys.stderr)
    try:
        value, code = run(args), 0
    except Failure as error:
        value, code = {"error": {"code": error.code}}, error.exit_code
    except (ValueError, KeyError, TypeError, OSError):
        value, code = {"error": {"code": "saas_query_invalid"}}, 2
    print(json.dumps(value, separators=(",", ":")))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
