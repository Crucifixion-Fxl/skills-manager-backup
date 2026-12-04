import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/validate_issue_result.py'
spec = importlib.util.spec_from_file_location('issue_result', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ResultFormat(unittest.TestCase):
    def test_real_failure_shape_is_rejected(self):
        text = ('[channel-issue-result:v1][channel:00000000-0000-0000-0000-000000000001'
                '|window:1-2][batch:2026-11-12/2026-11-13]\n已更新 Issue。')
        self.assertIn('marker_must_be_last_line', module.validate(text, 'discussion'))
        self.assertIn('internal_identifier', module.validate(text, 'discussion'))

    def test_short_chinese_results_and_issue_links(self):
        for mode, marker in module.MARKERS.items():
            with self.subTest(mode=mode):
                self.assertEqual([], module.validate(
                    '已更新 [任务 #604](https://gitlab.example/project/-/issues/604)。\n'
                    '本次没有新增事项。\n' + marker, mode))

    def test_no_body_duplicate_marker_or_extra_lines(self):
        marker = module.MARKERS['meeting']
        for text in (marker, '完成\n' + marker + '\n' + marker,
                     '完成\n' * 6 + marker, '完' * 1001 + '\n' + marker):
            with self.subTest(text=text[:20]):
                self.assertTrue(module.validate(text, 'meeting'))

    def test_hidden_machine_data_is_also_rejected(self):
        for value in ('[batch:2026]', 'a' * 64, '00000000-0000-0000-0000-000000000001'):
            with self.subTest(value=value):
                self.assertIn('internal_identifier', module.validate(
                    f'已完成。<!-- {value} -->\n[minutes-issue-result:v1]', 'meeting'))

    def test_cli_failure_is_nonzero_and_does_not_echo_source(self):
        raw = 'private meeting text [ batch : 1 ]\n[minutes-issue-result:v1]'
        result = subprocess.run([sys.executable, str(SCRIPT), '--mode', 'meeting'],
                                input=raw, text=True, capture_output=True, timeout=5)
        self.assertEqual(1, result.returncode)
        self.assertIn('internal_identifier', result.stdout)
        self.assertNotIn('private meeting text', result.stdout + result.stderr)

    def test_cli_limits_input_even_with_valid_terminal_marker(self):
        result = subprocess.run([sys.executable, str(SCRIPT), '--mode', 'meeting'],
                                input='x' * 2000 + '\n[minutes-issue-result:v1]',
                                text=True, capture_output=True, timeout=5)
        self.assertEqual(1, result.returncode)
        self.assertIn('result_too_long', result.stdout)


if __name__ == '__main__':
    unittest.main()
