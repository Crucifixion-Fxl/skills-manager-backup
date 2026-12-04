import hashlib
import importlib
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / 'scripts'))
sys.path.insert(0, str(SKILL / 'references/scripts'))
import nostrkit
import saas_setup as setup

ID = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
SOURCE_PID = 'cccccccc-cccc-4ccc-8ccc-cccccccccccc'
TARGET_PID = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
DEPLOYMENT = 'dddddddd-dddd-4ddd-8ddd-dddddddddddd'
INSTANCE = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'
KEY = bytes.fromhex('00' * 31 + '01')


def write(path, value):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_text(json.dumps(value) if not isinstance(value, str) else value)
    path.chmod(0o600)


class TargetMachine:
    def __init__(self, root):
        self.root = root
        self.cli = SimpleNamespace(path=str(Path(sys.executable).resolve()), mode='managed')
        self.env = {}
        for key, name in [('XDG_CONFIG_HOME', 'config'), ('XDG_STATE_HOME', 'state'), ('XDG_DATA_HOME', 'data')]:
            path = root / 'runtime' / name
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.env[key] = str(path)
        self.adds = 0
        self.fail = False
        self.lose_response = False

    def add(self, name, realm, source):
        self.adds += 1
        self.profile = {'profile_id': TARGET_PID, 'name': name, 'kind': 'agent', 'realm': realm, 'credentials_file': str(source)}
        write(self.root / 'registered-profile.json', self.profile)
        if self.lose_response:
            self.lose_response = False
            raise setup.Failure('simulated_registration_response_lost', 7)
        return self.profile

    def lookup(self, name, id):
        if id != TARGET_PID:
            raise setup.Failure('machine_profile_mismatch', 6)
        return self.profile

    def verify(self, binding):
        if self.fail:
            raise setup.Failure('machine_login_failed', 4)
        if binding['profile_id'] != TARGET_PID or binding['authentik_user_uid'] != 'agent-uid':
            raise setup.Failure('machine_identity_mismatch', 6)
        return True


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        try:
            self.delivery = importlib.import_module('saas_delivery')
        except ModuleNotFoundError:
            self.fail('Reusable Agent-only delivery entry is missing')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.sender = self.home / 'sender'
        self.sender.mkdir(mode=0o700)
        self.bundle = self.home / 'bundle'
        self.target = self.home / 'target'
        self.target.mkdir(mode=0o700)
        self.target_env = self.home / '.config/buzz/agents/demo.env'
        account_home = patch('pwd.getpwuid', return_value=SimpleNamespace(pw_dir=str(self.home)))
        account_home.start()
        self.addCleanup(account_home.stop)
        self.source_env = self.sender / 'demo.env'
        self.pub = nostrkit.pubkey_xonly(KEY).hex()
        self.owner = bytes.fromhex('00' * 31 + '02')
        owner_pub = nostrkit.pubkey_xonly(self.owner).hex()
        digest = hashlib.sha256(('nostr:agent-auth:' + self.pub + ':').encode()).digest()
        signature = nostrkit.schnorr_sign(digest, self.owner, bytes(32)).hex()
        proof = json.dumps(['auth', owner_pub, '', signature], separators=(',', ':'))
        write(self.source_env, 'BUZZ_PRIVATE_KEY=' + KEY.hex() + '\nBUZZ_ACP_AGENT_OWNER=' + owner_pub + "\nBUZZ_AUTH_TAG='" + proof + "'\nEMPLOYEE_ACCESS_TOKEN=NEVER-TRANSFER-THIS\n")
        self.credentials = {'schema_version': 1, 'realm': 'company', 'agent_id': ID, 'authentik_user_uid': 'agent-uid', 'username': 'svc-test', 'app_password': 'SYNTHETIC-APP-PASSWORD', 'identity_version': 1, 'credential_version': 1, 'expires_at': int(time.time()) + 360 * 86400}
        write(self.sender / 'credentials.json', self.credentials)
        write(self.sender / 'checkpoint.json', {'phase': 'ready', 'agent_id': ID, 'profile_id': SOURCE_PID, 'deployment_id': DEPLOYMENT, 'runtime_instance_id': INSTANCE})
        self.binding = {'schema_version': 1, 'checkpoint_file': str(self.sender / 'checkpoint.json'), 'agent_id': ID, 'authentik_user_uid': 'agent-uid', 'profile_id': SOURCE_PID, 'profile_name': 'demo', 'realm': 'company', 'buzz_pubkey': self.pub, 'identity_version': 1, 'credential_version': 1, 'credentials_file': str(self.sender / 'credentials.json'), 'credentials_sha256': hashlib.sha256((self.sender / 'credentials.json').read_bytes()).hexdigest(), 'expires_at': self.credentials['expires_at']}
        write(self.sender / 'binding.json', self.binding)
        write(self.sender / 'runtime/employee-cookie.json', {'access_token': 'DO-NOT-COPY-EMPLOYEE'})
        self.machine = TargetMachine(self.target)

    def export(self):
        return self.delivery.export_bundle(self.sender, self.source_env, self.bundle)

    def receiver(self):
        return self.delivery.Receiver(self.machine, self.target, self.target_env, 'demo')

    def test_runtime_rejects_alternate_path_without_touching_legacy_env(self):
        self.export()
        legacy = 'BUZZ_PRIVATE_KEY=' + self.owner.hex() + '\n'
        write(self.target_env, legacy)
        alternate = self.home / 'staging/demo.env'
        rejected_root = self.home / 'not-created'
        with self.assertRaises(setup.Failure) as error:
            self.delivery.Receiver(self.machine, rejected_root, alternate, 'demo').run(self.bundle)
        self.assertEqual(error.exception.code, 'runtime_env_path_invalid')
        self.assertEqual(self.machine.adds, 0)
        self.assertEqual(self.target_env.read_text(), legacy)
        self.assertFalse(self.target_env.with_suffix('.saas-required').exists())
        self.assertFalse(alternate.exists())
        self.assertFalse(rejected_root.exists())

    def test_runtime_uses_passwd_home_instead_of_environment_home(self):
        alternate_home = self.home / 'environment-home'
        alternate = alternate_home / '.config/buzz/agents/demo.env'
        with patch.dict(os.environ, {'HOME': str(alternate_home)}):
            with self.assertRaises(setup.Failure) as error:
                self.delivery.Receiver(self.machine, self.target, alternate, 'demo')
        self.assertEqual(error.exception.code, 'runtime_env_path_invalid')
        self.assertEqual(self.machine.adds, 0)
        self.assertFalse(alternate_home.exists())

    def test_runtime_cli_rejects_alternate_path_before_machine_construction(self):
        import contextlib, io
        alternate = self.home / 'staging/demo.env'
        new_root = self.home / 'not-created'
        for command in ('receive', 'recover'):
            with self.subTest(command=command):
                args = [command, '--directory', str(new_root), '--agent-env', str(alternate), '--profile-name', 'demo']
                if command == 'receive':
                    args += ['--bundle-directory', str(self.bundle)]
                with patch.object(setup, 'Machine', side_effect=AssertionError('machine must not be constructed')) as machine, contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(self.delivery.run_delivery(args), 2)
                    self.assertEqual(json.loads(output.getvalue())['error']['code'], 'runtime_env_path_invalid')
                machine.assert_not_called()
                self.assertFalse(new_root.exists())

    def test_runtime_canonical_env_reaches_the_real_launcher_guard(self):
        runtime = {
            'BUZZ_PRIVATE_KEY': KEY.hex(),
            'BUZZ_RELAY_URL': 'wss://relay.example.invalid',
            'BUZZ_ACP_AGENT_COMMAND': 'codex',
            'BUZZ_ACP_BINARY': '/synthetic/buzz-acp',
            'BUZZ_ACP_BINARY_SHA256': 'a' * 64,
            'BUZZ_ACP_RECOVERY_REVISION': 'synthetic-revision',
            'BUZZ_ACP_SYSTEM_PROMPT_FILE': '/synthetic/prompt.md',
            'BUZZ_RESPONSIBLE_CONFIG': '/synthetic/responsible.json',
        }
        write(self.target_env, ''.join(key + '=' + value + '\n' for key, value in runtime.items()))
        self.export()
        receipt = self.receiver().run(self.bundle)
        self.assertEqual(receipt['status'], 'ready')
        state_path = self.target / 'delivery-checkpoint.json'
        state = json.loads(state_path.read_text())
        state['phase'] = 'receiving'
        write(state_path, state)
        code = (
            'import importlib.machinery,os;from pathlib import Path;'
            + 'm=importlib.machinery.SourceFileLoader("canonical_delivery_probe",'
            + repr(str(SKILL / 'references/scripts/run-agent.py')) + ').load_module();'
            + 'home=Path(' + repr(str(self.home)) + ');'
            + 'env=m._read_env(home/".config/buzz/agents/demo.env",os.getuid());'
            + 'assert env["BUZZ_SAAS_BINDING"]==' + repr(str(self.target / 'binding.json')) + ';'
            + '\ntry:m.verify_saas_binding(env,home,"demo",os.getuid())'
            + '\nexcept m.LauncherError:print("canonical_binding_rejected_until_ready")'
            + '\nelse:raise SystemExit(1)'
        )
        guard = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
        self.assertEqual(guard.returncode, 0, guard.stderr)
        self.assertEqual(guard.stdout.strip(), 'canonical_binding_rejected_until_ready')

    def test_export_contains_only_agent_credentials_and_public_identity(self):
        receipt = self.export()
        self.assertEqual(sorted(p.name for p in self.bundle.iterdir() if not p.name.startswith('.')), ['credentials.json', 'delivery.json', 'identity.env'])
        all_bytes = b''.join(p.read_bytes() for p in self.bundle.iterdir() if p.is_file())
        self.assertNotIn(b'NEVER-TRANSFER-THIS', all_bytes)
        self.assertNotIn(b'DO-NOT-COPY-EMPLOYEE', all_bytes)
        self.assertNotIn(SOURCE_PID.encode(), (self.bundle / 'delivery.json').read_bytes())
        self.assertNotIn(str(self.sender).encode(), (self.bundle / 'delivery.json').read_bytes())
        self.assertNotIn(self.credentials['app_password'], json.dumps(receipt))
        self.assertNotIn(KEY.hex(), json.dumps(receipt))

    def test_export_rejects_unexpected_existing_entries_before_writing(self):
        self.bundle.mkdir(mode=0o700)
        for name in ('employee-session.json', 'other-agent'):
            path = self.bundle / name
            if name == 'other-agent':
                path.mkdir(mode=0o700)
            else:
                write(path, {'session': 'DO-NOT-SHIP'})
        with self.assertRaises(setup.Failure) as error:
            self.export()
        self.assertEqual(error.exception.code, 'delivery_output_not_empty')
        self.assertEqual(sorted(p.name for p in self.bundle.iterdir()), ['employee-session.json', 'other-agent'])

    def test_incomplete_first_transport_can_be_retried_without_registration(self):
        self.export()
        manifest = self.bundle / 'delivery.json'
        original = manifest.read_bytes()
        write(manifest, {'schema_version': 1})
        with self.assertRaises(setup.Failure):
            self.receiver().run(self.bundle)
        self.assertEqual(self.machine.adds, 0)
        manifest.write_bytes(original)
        result = self.receiver().run(self.bundle)
        self.assertEqual(result['status'], 'ready')
        self.assertEqual(self.machine.adds, 1)

    def test_existing_bound_env_cannot_be_rebound_from_another_directory(self):
        self.export()
        self.receiver().run(self.bundle)
        original = self.target_env.read_bytes()
        other = self.home / 'different-delivery'
        other.mkdir(mode=0o700)
        second = TargetMachine(other)
        with self.assertRaises(setup.Failure) as error:
            self.delivery.Receiver(second, other, self.target_env, 'demo').run(self.bundle)
        self.assertEqual(error.exception.code, 'worker_binding_conflict')
        self.assertEqual(second.adds, 0)
        self.assertEqual(self.target_env.read_bytes(), original)

    def test_recovery_rejects_changed_cli_or_config_mode(self):
        self.export()
        self.receiver().run(self.bundle)
        original = self.target_env.read_bytes()
        for attr, changed in [('path', '/changed/saas-access'), ('mode', 'custom')]:
            with self.subTest(attribute=attr):
                previous = getattr(self.machine.cli, attr)
                setattr(self.machine.cli, attr, changed)
                try:
                    with self.assertRaises(setup.Failure):
                        self.receiver().run()
                finally:
                    setattr(self.machine.cli, attr, previous)
                self.assertEqual(self.target_env.read_bytes(), original)
                self.assertEqual(self.machine.adds, 1)

    def test_recovery_pins_custom_configuration_bytes(self):
        config = self.home / 'custom-config.json'
        write(config, {'issuer': 'https://original.example.invalid'})
        self.machine.cli.mode = 'custom'
        self.machine.env['SAAS_ACCESS_CONFIG'] = str(config)
        self.export()
        self.receiver().run(self.bundle)
        original = self.target_env.read_bytes()
        write(config, {'issuer': 'https://different.example.invalid'})
        with self.assertRaises(setup.Failure) as error:
            self.receiver().run()
        self.assertEqual(error.exception.code, 'delivery_intent_changed')
        self.assertEqual(self.target_env.read_bytes(), original)
        self.assertEqual(self.machine.adds, 1)

    def test_receive_registers_actual_target_profile_and_binding(self):
        self.export()
        receipt = self.receiver().run(self.bundle)
        self.assertEqual(receipt['status'], 'ready')
        binding = json.loads((self.target / 'binding.json').read_text())
        self.assertEqual(binding['profile_id'], TARGET_PID)
        self.assertNotEqual(binding['profile_id'], SOURCE_PID)
        self.assertEqual(binding['agent_id'], ID)
        self.assertEqual(binding['credentials_file'], str(self.target / 'credentials.json'))
        self.assertEqual((self.target / 'credentials.json').stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.target_env.with_suffix('.saas-required').read_bytes(), b'required\n')
        self.assertIn('SAAS_ACCESS_EXPECT_PROFILE_ID=' + TARGET_PID, self.target_env.read_text())

    def test_recovery_reuses_profile_and_never_extends_credentials(self):
        self.export()
        self.receiver().run(self.bundle)
        source_bytes = (self.target / 'credentials.json').read_bytes()
        result = self.receiver().run()
        self.assertEqual(result['profile_id'], TARGET_PID)
        self.assertEqual(self.machine.adds, 1)
        self.assertEqual((self.target / 'credentials.json').read_bytes(), source_bytes)

    def test_failed_machine_login_is_not_ready(self):
        self.export()
        self.machine.fail = True
        with self.assertRaises(setup.Failure):
            self.receiver().run(self.bundle)
        state = json.loads((self.target / 'delivery-checkpoint.json').read_text())
        self.assertNotEqual(state['phase'], 'ready')
        self.machine.fail = False
        self.assertEqual(self.receiver().run()['status'], 'ready')
        self.assertEqual(self.machine.adds, 1)

    def test_unknown_registration_is_not_repeated_and_can_be_reconciled(self):
        self.export()
        self.machine.lose_response = True
        with self.assertRaises(setup.Failure):
            self.receiver().run(self.bundle)
        with self.assertRaises(setup.Failure) as error:
            self.receiver().run()
        self.assertEqual(error.exception.code, 'profile_registration_outcome_unknown')
        result = self.receiver().run(reconcile_profile_id=TARGET_PID)
        self.assertEqual(result['profile_id'], TARGET_PID)
        self.assertEqual(self.machine.adds, 1)

    def test_mismatched_existing_buzz_identity_is_never_replaced(self):
        self.export()
        other = 'BUZZ_PRIVATE_KEY=' + self.owner.hex() + '\n'
        write(self.target_env, other)
        with self.assertRaises(setup.Failure):
            self.receiver().run(self.bundle)
        self.assertEqual(self.target_env.read_text(), other)
        self.assertEqual(self.machine.adds, 0)

    def test_lost_checkpoint_does_not_register_another_profile(self):
        self.export()
        self.receiver().run(self.bundle)
        (self.target / 'delivery-checkpoint.json').unlink()
        with self.assertRaises(setup.Failure) as error:
            self.receiver().run(self.bundle)
        self.assertEqual(error.exception.code, 'delivery_checkpoint_missing')
        self.assertEqual(self.machine.adds, 1)

    def test_expired_or_changed_payload_is_rejected_before_registration(self):
        self.export()
        path = self.bundle / 'credentials.json'
        value = json.loads(path.read_text())
        value['expires_at'] = int(time.time()) - 1
        write(path, value)
        with self.assertRaises(setup.Failure):
            self.receiver().run(self.bundle)
        self.assertEqual(self.machine.adds, 0)


if __name__ == '__main__':
    unittest.main()
