"""Contract guards for the permission and privacy-copy review dimension."""

from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REFERENCES = SKILL / "references"
GUIDE_NAME = "permission-privacy-copy-review.md"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _guide() -> str:
    return _read(REFERENCES / GUIDE_NAME)


def test_skill_routes_and_classifies_permission_privacy_changes():
    skill = _read(SKILL / "SKILL.md")
    routing = skill.split("### 参考文档按需加载", 1)[1].split("\n---", 1)[0]
    assert f"(references/{GUIDE_NAME})" in routing

    ssot = skill.split("#### Step 0 文件分类 SSOT", 1)[1].split("### Step 1", 1)[0]
    rows = [line for line in ssot.splitlines() if line.startswith("| 权限与隐私 |")]
    assert len(rows) == 1
    row = rows[0]
    for trigger in (
        "AndroidManifest.xml",
        "uses-permission",
        "UsageDescription",
        "entitlements",
        "ATT",
        "i18n",
        "默认值",
        "日志",
        GUIDE_NAME,
    ):
        assert trigger in row, trigger


def test_step_documents_reach_the_same_reference():
    for filename in (
        "analysis-review.md",
        "output-contract.md",
        "review-roles.md",
        "REFERENCE.md",
    ):
        assert GUIDE_NAME in _read(REFERENCES / filename), filename

    analysis = _read(REFERENCES / "analysis-review.md")
    section = analysis.split("#### 权限与隐私文案 — 条件专项", 1)[1].split("####", 1)[0]
    assert "Step 4 `confirmed`" in section
    assert "P1" in section and "P2" in section


def test_guide_covers_all_five_dimensions():
    guide = _guide()
    for heading in (
        "### P-A 必要性与最小化",
        "### P-B 文案准确性",
        "### P-C 歧义与默认值",
        "### P-D 与隐私政策和仓库规则一致",
        "### P-E 日志与存储",
    ):
        assert heading in guide, heading

    for rule in (
        "死声明",
        "neverForLocation",
        "即时申请",
        "**所有**使用该权限的功能",
        "所有已上线语种",
        "**默认不勾选**",
        "暗黑模式",
        "禁止申请地理位置权限",
        "R15",
        "精确经纬度",
        "Keystore / Keychain",
    ):
        assert rule in guide, rule


def test_guide_keeps_real_regression_examples():
    guide = _guide()
    for example in (
        "Photo ID",
        "Sound ID",
        "附近 Wi-Fi 列表",
        "requestAlwaysAuthorization",
        "_consented = true",
        "公开到社区",
        "记住 Wi-Fi",
        "didFinishLaunching",
    ):
        assert example in guide, example


def test_severity_follows_task_guidance_and_confirmed_only_red_lines():
    guide = _guide()
    table = guide.split("## 3. 定级", 1)[1].split("## 4.", 1)[0]
    rows = {
        line.split("|")[1].strip(): line
        for line in table.splitlines()
        if line.startswith("| ") and not line.startswith("| 级别") and ":--" not in line
    }
    red = next(v for k, v in rows.items() if k.startswith("🔴"))
    assert "`confirmed`" in red
    assert "未披露的数据使用" in red
    assert "默认勾选" in red
    assert "用途错配" in rows["P1"]
    assert "死声明" in rows["P2"]
    assert "`uncertain` 不进红线" in table
    assert "deterministic-review-verdict.md" in table
    assert (REFERENCES / "deterministic-review-verdict.md").is_file()


def test_guide_is_diff_scoped_and_does_not_replace_other_reviews():
    guide = _guide()
    assert "只审查本次 diff 新增或修改" in guide
    assert "🟣 既有债" in guide
    assert "i18n-quality-review.md" in guide
    assert "不替代 `security-compliance-review`" in guide
    assert "记 pending" in guide
