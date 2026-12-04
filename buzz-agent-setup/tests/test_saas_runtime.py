import hashlib, importlib.machinery, json, os, tempfile, time, unittest, sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "references/scripts/run-agent.py"
launcher = importlib.machinery.SourceFileLoader(
    "saas_guard_launcher", str(SOURCE)
).load_module()
ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
PID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        self.home.chmod(0o700)
        self.uid = os.getuid()
        self.folder = self.home / ".config/buzz/agents"
        self.folder.mkdir(parents=True, mode=0o700)
        self.source = self.home / "credentials.json"
        self.write(
            self.source,
            {
                "realm": "prod",
                "app_password": "synthetic-machine",
                "expires_at": int(time.time()) + 1000,
                "agent_id": ID,
                "authentik_user_uid": "agent-a",
                "identity_version": 1,
                "credential_version": 1,
            },
        )
        self.cli = self.home / "cli"
        self.cli.write_text(
            "#!"
            + sys.executable
            + "\nimport json\nprint("
            + repr(
                json.dumps(
                    {
                        "profile": {
                            "profile_id": PID,
                            "kind": "agent",
                            "subject_uid": "agent-a",
                            "agent_id": ID,
                            "identity_version": 1,
                            "credential_version": 1,
                            "credentials_file": str(self.source),
                            "realm": "prod",
                        }
                    }
                )
            )
            + ")\n"
        )
        self.cli.chmod(0o700)
        self.checkpoint = self.home / "checkpoint.json"
        self.write(
            self.checkpoint, {"phase": "ready", "profile_id": PID, "agent_id": ID}
        )
        self.binding = self.home / "binding.json"
        self.value = {
            "schema_version": 1,
            "checkpoint_file": str(self.checkpoint),
            "agent_id": ID,
            "authentik_user_uid": "agent-a",
            "identity_version": 1,
            "credential_version": 1,
            "profile_id": PID,
            "profile_name": "demo",
            "realm": "prod",
            "buzz_pubkey": "a" * 64,
            "buzz_key_sha256": hashlib.sha256(b"synthetic-buzz-key").hexdigest(),
            "credentials_file": str(self.source),
            "credentials_sha256": hashlib.sha256(self.source.read_bytes()).hexdigest(),
            "cli": str(self.cli),
            "config_mode": "managed",
            "runtime_environment": {},
        }
        self.write(self.binding, self.value)
        self.env = {
            "BUZZ_PRIVATE_KEY": "synthetic-buzz-key",
            "BUZZ_SAAS_BINDING": str(self.binding),
            "SAAS_ACCESS_CLI": str(self.cli),
            "SAAS_ACCESS_PROFILE": "demo",
            "SAAS_ACCESS_EXPECT_PROFILE_ID": PID,
        }

    def write(self, path, value):
        path.write_text(json.dumps(value))
        path.chmod(0o600)

    def guard(self):
        launcher.verify_saas_binding(self.env, self.home, "demo", self.uid)

    def test_opted_in_agent_verifies_fixed_machine_identity(self):
        self.guard()

    def test_legacy_without_opt_in_is_unchanged(self):
        launcher.verify_saas_binding({}, self.home, "legacy", self.uid)

    def test_opt_in_marker_forbids_fallback_after_lost_env(self):
        marker = self.folder / "demo.saas-required"
        marker.write_text("required\n")
        marker.chmod(0o600)
        with self.assertRaises(launcher.LauncherError):
            launcher.verify_saas_binding({}, self.home, "demo", self.uid)

    def test_changed_profile_or_key_is_rejected_before_launch(self):
        for key, value in [
            ("SAAS_ACCESS_EXPECT_PROFILE_ID", "unknown"),
            ("BUZZ_PRIVATE_KEY", "another-key"),
        ]:
            original = self.env[key]
            self.env[key] = value
            with self.subTest(key=key), self.assertRaises(launcher.LauncherError):
                self.guard()
            self.env[key] = original

    def test_changed_or_expired_source_is_rejected(self):
        self.source.write_text("{}")
        self.source.chmod(0o600)
        with self.assertRaises(launcher.LauncherError):
            self.guard()

    def test_incomplete_setup_cannot_reuse_a_previous_binding(self):
        self.write(
            self.checkpoint, {"phase": "resuming", "profile_id": PID, "agent_id": ID}
        )
        with self.assertRaises(launcher.LauncherError):
            self.guard()


if __name__ == "__main__":
    unittest.main()
