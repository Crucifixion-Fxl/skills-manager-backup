from pathlib import Path
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
REFERENCES = SKILL_ROOT / "references"
OWNER = SKILL_ROOT.parent / "micro-app"


class PlatformRegistrationContractTest(unittest.TestCase):
    """Keep the platform-registration gates that WEB/micro_app_platform!245 skipped."""

    def setUp(self) -> None:
        self.gate = (REFERENCES / "platform-registration.md").read_text(encoding="utf-8")

    def test_entrypoints_link_the_gate(self) -> None:
        for document in (
            SKILL_ROOT / "SKILL.md",
            REFERENCES / "implementation-playbook.md",
            REFERENCES / "validation-checklist.md",
        ):
            with self.subTest(document=document.name):
                self.assertIn("platform-registration.md", document.read_text(encoding="utf-8"))
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`base/permission_resource#app@base/app:<app>`", skill)
        owner = (OWNER / "references" / "sdk-admission.md").read_text(encoding="utf-8")
        self.assertIn("micro-app-auth-integration/references/platform-registration.md", owner)

    def test_pre_merge_checklist(self) -> None:
        for requirement in (
            "Secret 已由 Vault/SRE 管理员写入",
            "ExternalSecret 已读回 Ready",
            "读回 Ready 后再合入 caller 块",
            "caller 块不得合入",
            "普通应用不含 `authz:mutate`",
            "先有平台 ADR 批准",
            "`docs/api/sdk-support-v1.json` 有 exact entry",
            "作者是平台维护者，有独立 reviewer",
            "`optional: true` 也不行",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, self.gate)

    def test_roles_and_anti_pattern(self) -> None:
        for role in ("应用 owner", "平台 owner", "平台 / SDK 维护者", "Vault / SRE 管理员", "独立 reviewer", "应用管理员"):
            with self.subTest(role=role):
                self.assertIn(f"| {role}", self.gate)
        self.assertIn("## 反例：!245", self.gate)
        self.assertIn("merge_requests/251", self.gate)

    def test_reverted_registration_is_not_a_reference_implementation(self) -> None:
        playbook = (REFERENCES / "implementation-playbook.md").read_text(encoding="utf-8")
        self.assertNotIn("参考实现 Trellis", playbook)
        self.assertIn("!245 是反例，不是参考实现", playbook)

    def test_no_merge_before_external_secret_ready(self) -> None:
        self.assertNotIn("合入后首次同步", self.gate)


class RequestPathContractTest(unittest.TestCase):
    """Keep the request-path and empty-state rules from engineering/skills#478 (MLflow, WEB/micro_app_platform#51)."""

    def test_rules_are_in_skill_playbook_and_checklist(self) -> None:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        playbook = (REFERENCES / "implementation-playbook.md").read_text(encoding="utf-8")
        checklist = (REFERENCES / "validation-checklist.md").read_text(encoding="utf-8")
        for document_name, text in (("SKILL.md", skill), ("implementation-playbook.md", playbook)):
            with self.subTest(document=document_name):
                self.assertIn("检查什么 = 能申请什么", text)
                self.assertIn("空状态 ≠ 无权限", text)
        self.assertIn("### 业务子资源的申请闭环与空状态", playbook)
        self.assertIn("issues/51", playbook)
        self.assertIn("应用权限清单", playbook)
        self.assertIn("每个被检查的业务资源都有可用的申请路径（读回证据）", checklist)
        self.assertIn("空状态 ≠ 无权限", checklist)
        self.assertIn("DENY → 申请该具体资源 → 独立审批 → ALLOW → 撤权 → DENY", skill)
        self.assertNotIn("从平台申请页读回该具体资源", playbook + checklist)

    def test_request_and_consumption_how_to(self) -> None:
        guide = (REFERENCES / "permission-request-and-consumption.md").read_text(encoding="utf-8")
        for document in (SKILL_ROOT / "SKILL.md", REFERENCES / "implementation-playbook.md",
                         REFERENCES / "validation-checklist.md"):
            with self.subTest(document=document.name):
                self.assertIn("permission-request-and-consumption.md", document.read_text(encoding="utf-8"))
        for fact in (
            "7ff11ae3a12428696c88cfe7bdca8a291622395a",
            "## 1. 申请侧",
            "## 2. 消费侧",
            "## 3. 端到端示例",
            "/internal/authz/permission-requests",
            "**不能**申请 `base/permission_resource`",
            "**取消已批准的申请不会删除关系。**",
            "空页但有 cursor 不代表结束",
            "AUTHZ_UNAVAILABLE",
            "未在本页核对",
            "用 `base/tenant_permission_resource`",
            "下面各条只适用于 `base/permission_resource`",
        ):
            with self.subTest(fact=fact):
                self.assertIn(fact, guide)
        self.assertNotIn("一律用 `base/permission_resource`", guide)


if __name__ == "__main__":
    unittest.main()
