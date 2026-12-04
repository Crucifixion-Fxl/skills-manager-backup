import importlib.util
from pathlib import Path
import unittest
import datetime
import json
import os
import tempfile
import subprocess
import sys

SPEC = importlib.util.spec_from_file_location('access_request', Path(__file__).parents[1] / 'scripts/access_request.py')
access = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(access)


class TargetTests(unittest.TestCase):
    def test_complete_repo_preserves_nested_namespace(self):
        for value in ['infra/mlflow', 'ALGO/research/golf', 'group/blob/project']:
            with self.subTest(value=value):
                self.assertEqual(access.normalize_target(value), value)

    def test_gitlab_page_and_clone_links(self):
        for value in ['https://gitlab.addx.ai/ALGO/research/golf/-/blob/main/README.md?token=discard#fragment',
                      'https://gitlab.addx.ai/ALGO/research/golf/-/merge_requests/42',
                      'https://gitlab.addx.ai/ALGO/research/golf.git',
                      'git@gitlab.addx.ai:ALGO/research/golf.git',
                      'ssh://git@gitlab.addx.ai/ALGO/research/golf.git']:
            with self.subTest(value=value):
                self.assertEqual(access.normalize_target(value), 'ALGO/research/golf')

    def test_untrusted_and_ambiguous_targets_require_repo(self):
        for value in ['', 'mlflow', 'https://gitlab.addx.ai/groups/infra',
                      'https://gitlab.addx.ai/infra/mlflow/tree/main',
                      'https://evil.example/infra/mlflow', 'https://gitlab.addx.ai.evil.example/g/r',
                      'https://user:secret@gitlab.addx.ai/g/r', 'https://gitlab.addx.ai:8443/g/r',
                      'http://gitlab.addx.ai/g/r', 'https://gitlab.addx.ai/g/../r',
                      'https://gitlab.addx.ai/g/%2e%2e/r', 'https://gitlab.addx.ai/g%2fr/repo',
                      'https://gitlab.addx.ai/g\\r/repo', 'g/r\nsecret',
                      'ssh://user@gitlab.addx.ai/g/r.git', 'ssh://git@gitlab.addx.ai/g/r.git?token=secret']:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    access.normalize_target(value)

    def test_pages_requires_explicit_mapping_and_boundary(self):
        mappings = {'https://pages.addx.ai/engineering/skills': 'engineering/skills',
                    'https://pages.addx.ai/engineering/skills/extended': 'engineering/extended'}
        self.assertEqual(access.normalize_target('https://pages.addx.ai/engineering/skills/index.html', mappings), 'engineering/skills')
        self.assertEqual(access.normalize_target('https://pages.addx.ai/engineering/skills/extended/a', mappings), 'engineering/extended')
        for url in ['https://pages.addx.ai/engineering/skills-other/a', 'https://docs.example.com/guide']:
            with self.assertRaises(ValueError):
                access.normalize_target(url, mappings)


class MessageTests(unittest.TestCase):
    request_id = '330e7b02-b0cc-4e18-91c8-c5044a452395'

    def args(self):
        return dict(target='https://gitlab.addx.ai/infra/mlflow/-/blob/main/deploy.yaml?token=discard',
                    purpose='排查部署配置', role=20, expiry='长期', today=datetime.date(2026, 11, 6))

    def test_request_is_canonical_and_has_no_authority_fields(self):
        m = access.build_message('request', self.request_id, **self.args())
        self.assertEqual(m, dict(version=1, command='request', request_id=self.request_id,
                                repository='infra/mlflow', purpose='排查部署配置',
                                requested_role=20, requested_expiry='长期'))

    def test_invalid_request_never_becomes_sendable_payload(self):
        for update in [dict(role=50), dict(role='Developer'), dict(purpose=' '),
                       dict(expiry='2026-02-30'), dict(expiry='2026-11-06'),
                       dict(expiry='2026-11-05'), dict(approvers=['ou_fake'])]:
            with self.subTest(update=update), self.assertRaises((ValueError, TypeError)):
                access.build_message('request', self.request_id, **(self.args() | update))
        with self.assertRaises(ValueError):
            access.build_message('request', 'not-a-request-id', **self.args())
        m = access.build_message('request', self.request_id, **(self.args() | dict(expiry='2026-11-07')))
        self.assertIsInstance(m, dict)
        self.assertEqual(m['requested_expiry'], '2026-11-07')

    def test_status_and_withdraw_contain_only_request_reference(self):
        for command in ['status', 'withdraw']:
            self.assertEqual(access.build_message(command, self.request_id),
                             dict(version=1, command=command, request_id=self.request_id))
            with self.assertRaises(ValueError):
                access.build_message(command, self.request_id, role=40)

    def test_journal_survives_retry_without_changing_uuid_or_payload(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'request.json'
            first = access.prepare_journal(path, **self.args())
            self.assertIsInstance(first, dict)
            self.assertEqual(first['repository'], 'infra/mlflow')
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(access.prepare_journal(path, **self.args()), first)
            self.assertEqual(json.loads(path.read_text()), first)
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                access.prepare_journal(path, **(self.args() | dict(role=40)))
            self.assertEqual(path.read_bytes(), before)

    def test_journal_rejects_symlinks_and_insecure_existing_file(self):
        with tempfile.TemporaryDirectory() as d:
            actual = Path(d) / 'actual.json'
            actual.write_text('{}')
            link = Path(d) / 'link.json'
            link.symlink_to(actual)
            with self.assertRaises(ValueError):
                access.prepare_journal(link, **self.args())
            os.chmod(actual, 0o644)
            with self.assertRaises(ValueError):
                access.prepare_journal(actual, **self.args())

    def test_cli_prepare_retry_and_owner_command_journey(self):
        script = str(Path(__file__).parents[1] / 'scripts/access_request.py')
        with tempfile.TemporaryDirectory() as d:
            args = [sys.executable, script, 'prepare', '--target', 'infra/mlflow',
                    '--purpose', '排查部署', '--role', '20', '--expiry', '长期',
                    '--journal', str(Path(d) / 'request.json')]
            first = subprocess.run(args, capture_output=True, text=True, check=True)
            second = subprocess.run(args, capture_output=True, text=True, check=True)
            self.assertEqual(first.stdout, second.stdout)
            request_id = json.loads(first.stdout)['request_id']
            status = subprocess.run([sys.executable, script, 'status', '--request-id', request_id],
                                    capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(status.stdout),
                             dict(version=1, command='status', request_id=request_id))


if __name__ == '__main__':
    unittest.main()
