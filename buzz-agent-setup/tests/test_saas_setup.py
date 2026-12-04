import sys, tempfile, unittest, time, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import saas_setup as setup

ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
PID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"


class Platform:
    employee_uid = "employee-a"

    def __init__(self):
        self.creates = 0
        self.claims = 0
        self.denied = False
        self.expiry = int(time.time()) + 360 * 86400

    def create(self, name, key, external):
        self.creates += 1
        return {
            "account": self.describe(ID)["account"],
            "operation": {"operation_id": ID, "agent_id": ID, "status": "succeeded"},
        }

    def describe(self, id):
        return {
            "account": {
                "agent_id": id,
                "status": "active",
                "authentik_user_uid": "agent-a",
                "authentik_realm": "prod",
                "authentik_username": "svc-agent",
                "identity_version": 1,
                "current_credential_version": 1,
            }
        }

    def wait(self, id, op):
        return self.describe(id)

    def claim(self, a, d, r):
        self.claims += 1
        if self.denied:
            raise setup.Failure("claim_denied", 5)
        return {
            "schema_version": 1,
            "realm": "prod",
            "agent_id": ID,
            "authentik_user_uid": "agent-a",
            "username": "svc-agent",
            "app_password": "SYNTHETIC-SECRET",
            "identity_version": 1,
            "credential_version": 1,
            "expires_at": self.expiry,
        }


class Machine:
    def __init__(self):
        self.adds = 0
        self.fail = False

    def add(self, name, realm, source):
        self.adds += 1
        return {
            "profile_id": PID,
            "name": name,
            "kind": "agent",
            "realm": realm,
            "credentials_file": str(source),
        }

    def verify(self, binding):
        if self.fail:
            raise setup.Failure("machine_login_failed", 4)
        return True


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "delivery"
        self.platform = Platform()
        self.machine = Machine()

    def run_setup(self, mode="create"):
        return setup.Provisioner(
            self.platform, self.machine, self.root, "demo", "a" * 64, "prod"
        ).run(mode, "Demo", ID if mode == "link" else None)

    def test_fresh_machine_delivery_root_is_private_with_normal_umask(self):
        import os

        previous = os.umask(0o022)
        try:
            machine = setup.Machine(sys.executable, self.root)
        finally:
            os.umask(previous)
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)
        setup.Provisioner(self.platform, machine, self.root, "demo", "a" * 64, "prod")

    def test_existing_nonprivate_delivery_root_is_rejected_before_runtime_creation(
        self,
    ):
        self.root.mkdir(mode=0o755)
        self.root.chmod(0o755)
        with self.assertRaises(setup.Failure):
            setup.Machine(sys.executable, self.root)
        self.assertFalse((self.root / "runtime").exists())

    def test_create_automates_delivery_profile_and_binding(self):
        out = self.run_setup()
        self.assertEqual(self.platform.creates, 1)
        self.assertEqual(self.machine.adds, 1)
        self.assertEqual(out["profile_id"], PID)
        self.assertEqual((self.root / "credentials.json").stat().st_mode & 0o777, 0o600)
        self.assertNotIn("SYNTHETIC-SECRET", json.dumps(out))
        self.assertEqual(out["buzz_pubkey"], "a" * 64)

    def test_link_existing_never_creates_new_account(self):
        self.assertEqual(self.run_setup("link")["agent_id"], ID)
        self.assertEqual(self.platform.creates, 0)

    def test_resume_reuses_account_and_profile_and_rechecks_claim(self):
        self.run_setup()
        self.run_setup()
        self.assertEqual(self.platform.creates, 1)
        self.assertEqual(self.machine.adds, 1)
        self.assertEqual(self.platform.claims, 2)

    def test_failed_login_keeps_checkpoint_and_never_marks_ready(self):
        self.machine.fail = True
        with self.assertRaises(setup.Failure):
            self.run_setup()
        self.assertNotEqual(
            json.loads((self.root / "checkpoint.json").read_text()).get("phase"),
            "ready",
        )
        self.machine.fail = False
        self.run_setup()
        self.assertEqual(self.machine.adds, 1)

    def test_revoked_claim_blocks_resume_even_if_files_exist(self):
        self.run_setup()
        self.platform.denied = True
        with self.assertRaises(setup.Failure):
            self.run_setup()

    def test_unknown_profile_add_result_needs_reconciliation(self):
        self.run_setup()
        f = self.root / "checkpoint.json"
        v = json.loads(f.read_text())
        v.pop("profile_id")
        v["registration"] = "started"
        setup.private_write(f, v)
        with self.assertRaises(setup.Failure):
            self.run_setup()
        self.assertEqual(self.machine.adds, 1)

    def test_changed_identity_or_symlink_is_rejected(self):
        self.run_setup()
        (self.root / "credentials.json").unlink()
        (self.root / "credentials.json").symlink_to("/dev/null")
        with self.assertRaises(setup.Failure):
            self.run_setup()

    def test_opt_in_is_persisted_before_platform_authentication_failure(self):
        from unittest.mock import patch
        import contextlib, io

        env = self.root.parent / "demo.env"
        env.write_text("BUZZ_PRIVATE_KEY=" + format(1, "064x") + "\n")
        env.chmod(0o600)
        args = [
            "saas_setup",
            "--directory",
            str(self.root),
            "--profile-name",
            "demo",
            "--buzz-pubkey",
            "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798",
            "--realm",
            "prod",
            "--mode",
            "link",
            "--name",
            "Demo",
            "--agent-id",
            ID,
            "--agent-env",
            str(env),
        ]
        with (
            patch.object(sys, "argv", args),
            patch.object(
                setup, "connect", side_effect=setup.Failure("login_required", 4)
            ),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(setup.main(), 4)
        self.assertTrue(env.with_suffix(".saas-required").exists())

    def test_reusing_worker_with_different_directory_is_rejected_before_platform(self):
        import contextlib, io
        from unittest.mock import patch

        env = self.root.parent / "bound.env"
        old_root = self.root.parent / "existing"
        old_root.mkdir(mode=0o700)
        old_binding = old_root / "binding.json"
        old_binding.write_text('{"agent_id":"existing-agent"}')
        old_binding.chmod(0o600)
        env.write_text(
            "BUZZ_PRIVATE_KEY="
            + format(1, "064x")
            + "\nBUZZ_SAAS_BINDING="
            + str(old_binding)
            + "\nSAAS_ACCESS_PROFILE=existing\n"
        )
        env.chmod(0o600)
        before = env.read_bytes()
        binding_before = old_binding.read_bytes()
        for mode in ("create", "link"):
            with self.subTest(mode=mode):
                args = [
                    "--directory",
                    str(self.root),
                    "--profile-name",
                    "demo",
                    "--buzz-pubkey",
                    "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798",
                    "--realm",
                    "prod",
                    "--mode",
                    mode,
                    "--name",
                    "Demo",
                    "--agent-env",
                    str(env),
                ]
                if mode == "link":
                    args += ["--agent-id", ID]
                with (
                    patch.object(setup, "connect") as connect,
                    contextlib.redirect_stdout(io.StringIO()) as output,
                ):
                    self.assertEqual(setup.main(args), 7)
                    self.assertEqual(
                        json.loads(output.getvalue())["error"]["code"],
                        "worker_binding_conflict",
                    )
                connect.assert_not_called()
                self.assertEqual(env.read_bytes(), before)
                self.assertEqual(old_binding.read_bytes(), binding_before)
                self.assertFalse(self.root.exists())

    def test_same_worker_binding_directory_can_be_reused(self):
        env = self.root.parent / "same.env"
        env.write_text(
            "BUZZ_PRIVATE_KEY="
            + format(1, "064x")
            + "\nBUZZ_SAAS_BINDING="
            + str(self.root / "binding.json")
            + "\n"
        )
        env.chmod(0o600)
        setup.declare_worker(
            env,
            "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798",
            self.root / "binding.json",
        )
        self.assertTrue(env.with_suffix(".saas-required").exists())

    def test_declaration_accepts_existing_launcher_empty_env_syntax(self):
        env = self.root.parent / "empty.env"
        env.write_text(
            "BUZZ_PRIVATE_KEY="
            + format(1, "064x")
            + "\nBUZZ_ACP_AGENT_ARGS=\n  export OPTIONAL=\n"
        )
        env.chmod(0o600)
        lines, key = setup.declare_worker(
            env, "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
        )
        self.assertEqual(key, format(1, "064x"))
        self.assertTrue(env.with_suffix(".saas-required").exists())

    def test_lost_checkpoint_does_not_create_another_account(self):
        self.run_setup()
        (self.root / "checkpoint.json").unlink()
        with self.assertRaises(setup.Failure):
            self.run_setup()
        self.assertEqual(self.platform.creates, 1)


if __name__ == "__main__":
    unittest.main()
