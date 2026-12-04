"""Generate the finite reviewed Mailchimp invitation tool profile manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from user_research.profiles import (  # noqa: E402
    BUNDLE_FILES,
    BUNDLE_ROOT,
    MAILCHIMP_PROFILE,
    profile_operation_records,
)

TARGET = ROOT / "contracts/tool-profiles.json"


def expected() -> str:
    profile = {
        "contract_revision": "user-research-project-v3",
        "bundle_root": BUNDLE_ROOT,
        "bundle_files": {
            name: hashlib.sha256((ROOT / BUNDLE_ROOT / name).read_bytes()).hexdigest()
            for name in BUNDLE_FILES
        },
        "operations": profile_operation_records(),
    }
    return (
        json.dumps(
            {
                "schema_version": 1,
                "default_profile": "full",
                "profiles": {MAILCHIMP_PROFILE: profile},
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = expected()
    if args.check:
        if not TARGET.exists() or TARGET.read_text(encoding="utf-8") != content:
            print("tool_profiles_drift")
            return 1
        print("tool_profiles_ok")
    else:
        TARGET.write_text(content, encoding="utf-8")
        print("tool_profiles_updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
