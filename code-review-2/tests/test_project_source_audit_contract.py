"""Consumer contract for the independently negotiated project source audit."""

import json
import re
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REFERENCES = SKILL / "references"
GUIDE = REFERENCES / "project-source-audit.md"
AUDIT_PATHS = {
    "docs/requirements/1332/current-source-callsite-audit.json",
    "docs/requirements/1332/implementation.json",
}


def test_capability_manifest_is_exact_and_independent():
    assert json.loads(
        (REFERENCES / "project-source-audit-contract.json").read_text()
    ) == {
        "schema_version": 1,
        "capability": "project-source-audit/v1",
        "tool": "read_review_source",
        "operation": "project-source-audit",
        "flag": "CODE_REVIEW_PROJECT_SOURCE_AUDIT_ENABLED",
    }


def test_request_is_root_only_and_does_not_accept_a_path_or_revision():
    guide = GUIDE.read_text()
    example = json.loads(re.findall(r"```json\n(.*?)\n```", guide, re.DOTALL)[0])
    assert example == {"operation": "project-source-audit", "source": "root"}
    assert "不接收路径、query、revision 或 SHA" in guide
    assert "中央读取器只从固定 head 读取以下两个精确 JSON 文档" in guide
    paths = set(re.findall(r"`(docs/requirements/1332/[^`]+\.json)`", guide))
    assert paths == AUDIT_PATHS


def test_projection_exposes_only_bound_inventory_and_hash_facts():
    guide = GUIDE.read_text()
    for term in (
        "fixed-source-context/v1",
        "project-source-audit/v1",
        "CODE_REVIEW_PROJECT_SOURCE_AUDIT_ENABLED=false",
        "project/base/head",
        "audit.sourceRevision",
        "source_revision",
        "target_base",
        "40位小写十六进制 commit SHA",
        'coverage="source_audit_facts_only"',
        "audit_documents.audit",
        "audit_documents.implementation",
        "sources` 是审计文档声明的唯一 Dart 证据文件列表（至多64项）",
        "current_git_blob_sha",
        "retained_revision_git_blob_sha",
        "call_inventory",
        "current_hashes_match",
        "retained_revision_hashes_match",
        "anchors_checked",
        "anchors_match",
        "各自 `trim()` 后的文本",
        "原始字节精确校验",
        "call_count",
        "unique_source_count",
        "sha256",
        "原始 JSON、源码、调用点 ID、锚点内容或 `entryChain`",
        "不表示源码调用链语义成立、测试运行过、行为正确或审查通过",
        'status="unknown"',
        "追加祖先搜索",
    ):
        assert term in guide, term
    assert "可在 wave 前" in guide
    assert "wave 前由" in (REFERENCES / "ci-integration.md").read_text()


def test_legacy_tool_and_skill_combinations_remain_fail_closed():
    guide = GUIDE.read_text()
    combinations = {
        tuple(cell.strip() for cell in line.strip("|").split("|"))
        for line in guide.splitlines()
        if line.startswith(("| 旧技能", "| 新技能"))
    }
    assert combinations == {
        ("旧技能 + 旧工具", "保留既有权限，不调用新操作"),
        ("旧技能 + 新工具", "缺少独立契约，不授权新操作"),
        ("新技能 + 旧工具", "工具未广告该操作，不尝试新操作"),
        ("新技能 + 新工具", "全部可信身份和能力匹配后，才使用下述固定投影"),
    }
    assert "project-source-audit.md" in (REFERENCES / "ci-integration.md").read_text()
    assert "project-source-audit.md" in (REFERENCES / "REFERENCE.md").read_text()
