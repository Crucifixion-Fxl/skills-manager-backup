import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1]
ENTRY = SKILL / 'scripts/saas_setup.py'


class NewIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.home.chmod(0o700)
        self.folder = self.home / '.config/buzz/agents'
        self.directory = self.home / 'delivery'
        self.env = self.folder / 'demo.env'

    def command(self):
        return [sys.executable, str(ENTRY), 'prepare', '--agent-name', 'demo',
                '--directory', str(self.directory), '--agent-env', str(self.env)]

    def run_prepare(self):
        result = subprocess.run(self.command(), capture_output=True, text=True)
        return result, json.loads(result.stdout) if result.stdout else {}

    def prepared(self):
        result, receipt = self.run_prepare()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(receipt['status'], 'identity_prepared')
        return receipt

    def test_new_identity_is_private_and_cannot_start_without_company_binding(self):
        receipt = self.prepared()
        self.assertEqual(self.env.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.directory.stat().st_mode & 0o777, 0o700)
        marker = self.folder / 'demo.saas-required'
        self.assertEqual(marker.read_bytes(), b'required\n')
        self.assertEqual(marker.stat().st_mode & 0o777, 0o600)
        self.assertEqual(len(receipt['pubkey_hex']), 64)
        self.assertTrue(receipt['npub'].startswith('npub1'))
        # The canonical launcher deliberately rejects helper-module reuse;
        # exercise admission in its own process instead of altering that guard.
        code = (
            'import importlib.machinery,os;from pathlib import Path;'
            + 'm=importlib.machinery.SourceFileLoader("admission",'
            + repr(str(SKILL / 'references/scripts/run-agent.py')) + ').load_module();'
            + '\ntry:m.verify_saas_binding({},Path(' + repr(str(self.home)) + '),"demo",os.getuid())'
            + '\nexcept m.LauncherError:print("admission_rejected")'
            + '\nelse:raise SystemExit(1)'
        )
        guard = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
        self.assertEqual(guard.returncode, 0, guard.stderr)
        self.assertEqual(guard.stdout.strip(), 'admission_rejected')

    def test_retry_reuses_the_same_key_and_never_emits_it(self):
        first = self.prepared()
        private_bytes = self.env.read_bytes()
        second_result, second = self.run_prepare()
        self.assertEqual(second_result.returncode, 0, second_result.stderr)
        self.assertEqual(second['pubkey_hex'], first['pubkey_hex'])
        self.assertEqual(self.env.read_bytes(), private_bytes)
        secret = shlex.split(private_bytes.decode().split('=', 1)[1])[0]
        self.assertNotIn(secret, second_result.stdout + second_result.stderr)
        self.assertNotIn('BUZZ_PRIVATE_KEY', second_result.stdout)

    def test_lost_checkpoint_does_not_mint_another_identity(self):
        self.prepared()
        original = self.env.read_bytes()
        (self.directory / 'identity.json').unlink()
        result, receipt = self.run_prepare()
        self.assertEqual(result.returncode, 7)
        self.assertEqual(receipt.get('error', {}).get('code'), 'buzz_identity_checkpoint_missing')
        self.assertEqual(self.env.read_bytes(), original)

    def test_existing_identity_is_not_silently_adopted_or_overwritten(self):
        self.folder.mkdir(mode=0o700, parents=True)
        self.env.write_text('BUZZ_PRIVATE_KEY=existing-owned-value\n')
        self.env.chmod(0o600)
        result, receipt = self.run_prepare()
        self.assertEqual(result.returncode, 7)
        self.assertEqual(receipt.get('error', {}).get('code'), 'buzz_identity_exists')
        self.assertEqual(self.env.read_text(), 'BUZZ_PRIVATE_KEY=existing-owned-value\n')

    def test_nonprivate_directory_is_rejected_before_key_generation(self):
        self.folder.mkdir(mode=0o755, parents=True)
        self.folder.chmod(0o755)
        result, receipt = self.run_prepare()
        self.assertEqual(result.returncode, 3)
        self.assertEqual(receipt.get('error', {}).get('code'), 'private_path_invalid')
        self.assertFalse(self.env.exists())

    def test_key_receipt_mismatch_is_rejected_without_replacing_the_key(self):
        self.prepared()
        original = self.env.read_bytes()
        state_path = self.directory / 'identity.json'
        state = json.loads(state_path.read_text())
        state['pubkey_hex'] = '0' * 64
        state_path.write_text(json.dumps(state))
        result, receipt = self.run_prepare()
        self.assertEqual(result.returncode, 6)
        self.assertEqual(receipt.get('error', {}).get('code'), 'buzz_identity_mismatch')
        self.assertEqual(self.env.read_bytes(), original)

    def test_invalid_name_has_no_filesystem_side_effects(self):
        command = self.command()
        command[command.index('demo')] = 'bad.name'
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.env.exists())
        self.assertFalse(self.directory.exists())


if __name__ == '__main__':
    unittest.main()
