"""The consumer does not grant arbitrary cross-repository source access."""
import json
import re
from pathlib import Path

REFS = Path(__file__).resolve().parents[1] / "references"


def test_descriptor_requires_independent_negotiation():
    assert json.loads((REFS / "vmscrape-fixed-context-contract.json").read_text()) == {
        "schema_version": 1,
        "capability": "vmscrape-fixed-context/v1",
        "tool": "read_review_source",
        "operation": "vmscrape",
        "flag": "CODE_REVIEW_VMSCRAPE_CONTEXT_ENABLED",
    }


def test_only_documented_request_is_fixed_and_narrow():
    guide = (REFS / "vmscrape-fixed-context.md").read_text()
    examples = re.findall(r"```json\n(.*?)\n```", guide, re.S)
    assert len(examples) == 1
    assert json.loads(examples[0]) == {
        "operation": "vmscrape",
        "source": "revenue-sharing-scrape",
        "revision": "head",
        "path": "clusters/tencent-100014919455-cn-main/victoria-metrics-config/application.yaml",
    }
    for required in (
        "planned / consumer-only", "不声明 provider 已发布", "MR !1351", "project 664", "project 419", "1207aa7c78bee4a5601ab67bd7022e7b3258859e",
        "d0cb70e6372643ec2f28348df893b7e83d506195", "runtime_verified=false", "declarations_only",
        "omitted_fields", "UNKNOWN", "incomplete", "不是整文件 secret 扫描", "不继承",
    ):
        assert required in guide


def test_intake_and_ci_link_to_contract():
    for name in ("step-0-intake.md", "ci-integration.md"):
        assert "(vmscrape-fixed-context.md)" in (REFS / name).read_text()
