"""Local render contract; does not assert native relay execution or SaaS authorization."""
import importlib.util
from pathlib import Path
import re
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location('render_minutes', ROOT / 'scripts/render_minutes_workflow.py')
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)


class MinutesWorkflowTest(unittest.TestCase):
    def workflow(self):
        # BaseLoader avoids YAML 1.1 treating native schema key 'on' as boolean.
        return yaml.load(m.render('project-desk', ['team.feishu.cn']), Loader=yaml.BaseLoader)

    def is_candidate(self, text):
        # Evaluate this trusted renderer's small boolean DSL locally, not the relay.
        expression = self.workflow()['trigger']['filter']
        expression = expression.replace('&&', ' and ').replace('||', ' or ').replace('!', ' not ')
        return eval(expression, {'__builtins__': {}},
                    {'trigger_text': text, 'str_contains': lambda value, needle: needle in value})

    def test_native_schema_and_disabled_default(self):
        w = self.workflow()
        self.assertEqual(set(w), {'name', 'description', 'enabled', 'trigger', 'steps'})
        self.assertEqual(w['enabled'], 'false')
        self.assertEqual(w['trigger']['on'], 'message_posted')
        self.assertEqual(set(w['trigger']), {'on', 'filter'})
        self.assertEqual(set(w['steps'][0]), {'id', 'action', 'text', 'reply_in_thread'})
        self.assertEqual(w['steps'][0]['action'], 'send_message')
        self.assertEqual(w['steps'][0]['reply_in_thread'], 'true')

    def test_filter_has_only_verified_native_variables(self):
        f = self.workflow()['trigger']['filter']
        self.assertEqual(set(re.findall(r'\btrigger_\w+', f)), {'trigger_text'})
        self.assertIn('https://team.feishu.cn/minutes/', f)
        self.assertNotIn('/-/issues/', f)
        self.assertNotIn('trigger_author', f)

    def test_quoted_markers_do_not_suppress_url_candidates(self):
        # Synthetic boundary cases; source identity must still be verified by the worker.
        for marker in ['[minutes-issue-wake:v1]', '[minutes-issue-result:v1]',
                       '[gitlab-notify:v1]', 'gitlab-buzz-binding:v1',
                       '[channel-issue-wake:v1]', '[channel-issue-result:v1]']:
            with self.subTest(marker=marker):
                self.assertTrue(self.is_candidate(f'会议资料 https://team.feishu.cn/minutes/example 引用 {marker}'))
                self.assertFalse(self.is_candidate(f'引用 {marker}，没有会议链接'))

    def test_candidate_url_scope_and_wake_do_not_create_a_loop(self):
        self.assertTrue(self.is_candidate('https://team.feishu.cn/minutes/example'))
        for text in ['https://other.feishu.cn/minutes/example',
                     'https://team.feishu.cn.evil/minutes/example',
                     'https://team.feishu.cn/wiki/example',
                     'https://gitlab.example/project/-/issues/1',
                     self.workflow()['steps'][0]['text']]:
            with self.subTest(text=text):
                self.assertFalse(self.is_candidate(text))

    def test_wake_fixed_agent_and_source_not_untrusted_body(self):
        text = self.workflow()['steps'][0]['text']
        self.assertIn('@project-desk', text)
        self.assertIn('{{trigger.message_id}}', text)
        self.assertIn('{{trigger.channel_id}}', text)
        self.assertNotIn('{{trigger.text}}', text)
        self.assertNotIn('https://', text)
        self.assertNotIn('ready-for-implementation', text)

    def test_creation_requires_explicit_mode_and_wake_is_short(self):
        default = self.workflow()['steps'][0]['text']
        self.assertIn('仅更新已有 Issue', default)
        rendered = m.render('desk', ['team.feishu.cn'], issue_mode='create-or-update')
        text = yaml.load(rendered, Loader=yaml.BaseLoader)['steps'][0]['text']
        self.assertIn('更新或创建 Issue', text)
        self.assertLess(len(text), 350)
        self.assertNotIn('ledger', text)
        with self.assertRaises(ValueError):
            m.render('desk', ['team.feishu.cn'], issue_mode='ignore-scope')

    def test_injection_rejected(self):
        for args in [('desk\nnext: evil', ['team.feishu.cn']),
                     ('desk', []), ('desk', ['team.feishu.cn.evil']),
                     ('desk', ['team.feishu.cn/minutes/evil']), (None, ['team.feishu.cn'])]:
            with self.assertRaises(ValueError):
                m.render(*args)


if __name__ == '__main__':
    unittest.main()
