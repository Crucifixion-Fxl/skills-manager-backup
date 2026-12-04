"""Consumer contract for explicit literal-redacted GitLab source projection."""

import json
import re
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REFERENCES = SKILL / "references"
CONTRACT = REFERENCES / "source-literal-projection-contract.json"
GUIDE = REFERENCES / "source-literal-projection.md"


def test_projection_descriptor_is_exact_and_independent():
    assert json.loads(CONTRACT.read_text(encoding="utf-8")) == {
        "schema_version": 1,
        "capability": "literal-redacted-source/v1",
        "tool": "read_review_source",
        "flag": "CODE_REVIEW_SOURCE_LITERAL_PROJECTION_ENABLED",
        "operations": ["gitlab-file", "gitlab-search"],
    }


def test_only_raw_sensitive_content_ambiguity_can_select_projection():
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    assert "keyword/UI 文本歧义被判为 `SENSITIVE_CONTENT` 而拒绝时" in guide
    assert "不带 `projection` 的 `gitlab-file` / `gitlab-search` 请求保持既有原文读取行为" in guide
    assert "投影只适用于这两个操作" in guide
    assert "模型也不能自行判断授权" in guide

    examples = [
        json.loads(block)
        for block in re.findall(r"```json\n(.*?)\n```", GUIDE.read_text(encoding="utf-8"), re.DOTALL)
    ]
    assert {request["operation"] for request in examples} == {"gitlab-file", "gitlab-search"}
    for request in examples:
        assert request["projection"] == "literal-redacted-source/v1"
        assert request["commit"] == "0123456789abcdef0123456789abcdef01234567"
        assert request["project"] == "group/library"


def test_projection_preserves_hard_refusals_and_fails_closed():
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for required in (
        "Token、JWT、private key 或 userinfo",
        "Project 833",
        "敏感路径",
        "授权或固定身份校验失败",
        "共享预算拒绝",
        "不解释或执行源码",
        "JavaScript 投影隐藏全部 literal",
        "布尔值、null、BigInt）与 comment",
        "保留 identifier 和控制流",
        "保留原始换行数和行号映射",
        "HTML 投影隐藏文本、属性和值以及标签名和属性名",
        "未知 MIME 的 payload 全部隐藏",
        "绝不回退输出原文",
    ):
        assert required in guide


def test_projection_response_and_review_claims_are_bounded():
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for required in (
        'content_kind="literal-redacted-source/v1"',
        "`blob_sha` 是原始 Git object ID",
        "`projection_sha256` 是完整投影 UTF-8 字节的 SHA-256",
        "`window_sha256` 是实际返回窗口 payload 的 SHA-256",
        "脱敏统计只可给出不含秘密的计数/类别",
        "占位 ID（如 `__S000001__`）仅在本 blob 内稳定",
        "相同解码字符串可共享同一 ID",
        "公开相等关系和出现位置",
        "ID 不是原值 hash，且不输出原值映射",
        "只在投影文本上匹配",
        "不能据此声称被隐藏区域没有实现",
        "identifier 和保留的控制流也可能携带敏感信息",
        "不得声称完成完整源码审查",
        "只有该缺口直接关联本 MR 必答问题",
        "按有条件通过披露限制",
        "https://gitlab.addx.ai/engineering/ci-templates/-/issues/211",
    ):
        assert required in guide


def test_projection_is_routed_from_skill_and_ci_setup_independently():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    integration = (REFERENCES / "ci-integration.md").read_text(encoding="utf-8")
    fixed_source = (REFERENCES / "gitlab-fixed-source.md").read_text(encoding="utf-8")
    index = (REFERENCES / "REFERENCE.md").read_text(encoding="utf-8")
    for source in (skill, integration, fixed_source, index):
        assert "source-literal-projection.md" in source or "literal-redacted-source/v1" in source
    for required in (
        "source-literal-projection-contract.json",
        "gitlab-fixed-source/v1",
        "read_review_source",
        "分发模块",
        "全部匹配后才能启用",
    ):
        assert required in integration
