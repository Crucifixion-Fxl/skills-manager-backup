from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[4]


def test_policy_contract_ci_installs_and_checks_generated_result_bundles():
    ci = yaml.safe_load(
        (REPO / ".gitlab/ci/code-review-policy-contract.yml").read_text()
    )
    scripts = ci["code-review:policy-contract"]["script"]

    assert "npm ci --prefix skills/quality/code-review/scripts" in scripts
    assert (
        "npm --prefix skills/quality/code-review/scripts run check:review-result-bundles"
        in scripts
    )
    assert "npm ci --prefix skills/quality/code-review/scripts/sdk-compat" in scripts
    assert (
        "npm --prefix skills/quality/code-review/scripts run test:review-result-parity"
        in scripts
    )
