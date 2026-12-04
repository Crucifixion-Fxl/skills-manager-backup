from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[4]
SECURITY_SKILL = REPO_ROOT / "skills/security/security-compliance-review/SKILL.md"
REFERENCE = (
    REPO_ROOT
    / "skills/security/security-compliance-review/references/REFERENCE.md"
)
VERDICT = (
    REPO_ROOT / "skills/quality/code-review/references/verification-verdict.md"
)


def r11_section() -> str:
    text = REFERENCE.read_text(encoding="utf-8")
    return text.split("### 视频数据零人工访问", 1)[1].split("\n### ", 1)[0]


def bullet(prefix: str) -> str:
    lines = [line for line in r11_section().splitlines() if line.startswith(prefix)]
    assert len(lines) == 1, prefix
    return lines[0]


def test_default_stays_deny_and_only_two_exceptions_exist():
    default = bullet("- **默认规则**")
    assert "不得直接访问或导出客户/设备原始视频" in default
    assert "未知、混合未澄清分类或缺授权证据时同样阻断" in default

    exceptions = [
        line
        for line in r11_section().splitlines()
        if line.startswith(("- **例外一（", "- **例外二（", "- **例外三"))
    ]
    assert len(exceptions) == 2
    assert "营销用途授权" in exceptions[0]
    assert "除完全符合例外二的视频外" in bullet("- **不适用例外**")


def test_feedback_media_requires_user_consent_and_ts_page():
    rule = bullet("- **例外二（")
    for required in ("视频和图片", "用户主动", "授权文案版本", "Troubleshooting（TS）页面"):
        assert required in rule


def test_production_always_requires_ticket_approval():
    rule = bullet("  - **生产（prod）必须审批**")
    for required in (
        "只有工单审批通过的人可以查看和下载",
        "限定申请人和具体反馈",
        "申请人不得审批自己的申请",
        "最长 7 天",
        "人员白名单",
        "测试账号",
        "配置开关",
        "都不能代替审批，也不能绕过审批",
    ):
        assert required in rule
    assert "免审批" not in rule


def test_staging_test_media_uses_page_permission_without_approval():
    rule = bullet("  - **staging 测试素材免审批**")
    for required in (
        "仅适用于 staging-us、staging-eu 和 staging-cn",
        "测试账号",
        "不含真实客户数据",
        "有该 TS 页面权限的人都可以查看和下载",
        "不需要工单审批或人员白名单",
        "须按生产规则审批",
        "不得用于生产",
    ):
        assert required in rule


def test_feedback_media_common_controls():
    rule = bullet("- **例外二的共同要求")
    for required in (
        "服务端每次查看或下载都须校验权限",
        "staging 校验页面权限，生产校验工单授权",
        "写审计",
        "校验或审计失败时拒绝访问",
        "不能只靠前端隐藏页面",
        "不包括批量导出",
        "外发",
        "撤回",
    ):
        assert required in rule


def test_the_rule_is_the_authorization_without_extra_sign_off():
    rule = bullet("- **例外二的共同要求")
    security = SECURITY_SKILL.read_text(encoding="utf-8")

    assert "不得再要求负责人或安全合规人员另行书面确认或会签" in rule
    assert "这不免除生产的按工单审批" in rule
    assert "缺少必要证据时不适用例外" not in rule
    assert "note_1225940" not in r11_section()
    assert "不另要书面确认或会签，但生产仍须按工单审批" in security


def test_entry_points_defer_to_the_r11_exceptions():
    security = SECURITY_SKILL.read_text(encoding="utf-8")
    verdict = VERDICT.read_text(encoding="utf-8")
    anchor = "references/REFERENCE.md#视频数据零人工访问"

    assert "仅公司自有且已确认营销授权的素材按" not in security
    assert anchor in security
    assert "生产必须按工单审批" in security
    assert "staging-us、staging-eu、staging-cn 的内部测试素材，有页面权限的人可免审批查看和下载" in security
    red_line = [
        line for line in verdict.splitlines() if "可直接查看或导出原始视频" in line
    ]
    assert len(red_line) == 1
    assert "security-compliance-review/" + anchor in red_line[0]
    assert "唯一窄例外" not in REFERENCE.read_text(encoding="utf-8")


def address_phone_section() -> str:
    text = REFERENCE.read_text(encoding="utf-8")
    return text.split("### 高敏数据（地址/电话）零人工访问", 1)[1].split("\n### ", 1)[0]


def test_generated_structured_data_scope_keeps_address_phone_strict():
    section = address_phone_section()
    assert "- **规则**：地址/电话等高敏字段零人工访问" in section
    for required in (
        "用户可以自由填写的说明、备注、反馈等文本",
        "由 App、设备、固件或服务端程序生成的结构化数据",
        "结构里没有地址、电话或自由文本字段",
        "以生成方的代码、接口合同或数据结构定义为准",
        "这部分不提供给员工",
        "按公司脱敏规则替换或去除",
        "服务端每次都校验权限并写审计，失败即拒绝",
        "不批量导出、不外发",
        "审批、导出等要求仍按其他适用规则执行",
        "生产按工单审批",
        "不得仅因“客户端被篡改后可能在任意字段写入地址或电话”判定违反本条",
        "地址、电话本身仍无例外",
        "仍按本条阻断",
    ):
        assert required in section, required
    # Not tied to one feature: the scope is a general classification rule.
    assert "3D" not in section.split("- **判定范围**", 1)[1].split("- **验证**", 1)[0]


def test_entry_points_point_to_the_address_phone_scope():
    anchor = "references/REFERENCE.md#高敏数据地址电话零人工访问"
    security = SECURITY_SKILL.read_text(encoding="utf-8")
    verdict = VERDICT.read_text(encoding="utf-8")
    red_line = [line for line in security.splitlines() if line.startswith("- 高敏数据（地址/电话）存在人工查看入口")]
    assert len(red_line) == 1 and anchor in red_line[0]
    verdict_line = [line for line in verdict.splitlines() if "可直接查看或导出原始视频" in line]
    assert len(verdict_line) == 1
    assert "地址、电话无例外" in verdict_line[0]
    assert "security-compliance-review/" + anchor in verdict_line[0]
