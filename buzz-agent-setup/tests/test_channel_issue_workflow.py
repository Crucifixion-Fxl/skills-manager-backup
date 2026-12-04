"""Native template/schema and rejection paths, without deploying a Workflow."""
import importlib.util
from pathlib import Path
import unittest
import yaml

ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('render_channel_issue', ROOT/'scripts/render_channel_issue_workflow.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)


class ChannelIssueWorkflowTest(unittest.TestCase):
    def workflow(self):
        return yaml.load(m.render('project-desk'),Loader=yaml.BaseLoader)

    def test_daily_beijing_2200_disabled(self):
        w=self.workflow()
        self.assertEqual(w['enabled'],'false')
        self.assertEqual(w['trigger'],{'on':'schedule','cron':'0 14 * * *'})
        self.assertEqual(set(w),{'name','description','enabled','trigger','steps'})
        self.assertEqual(set(w['steps'][0]),{'id','action','text'})
        self.assertEqual(w['steps'][0]['action'],'send_message')

    def test_registered_agent_and_fixed_window_contract(self):
        text=self.workflow()['steps'][0]['text']
        for fragment in ['@project-desk','$addx:channel-issue-progress','22:00','24小时','AI','[channel-issue-wake:v1]']:
            self.assertIn(fragment,text)
        self.assertNotIn('{{trigger.text}}',text)
        self.assertNotIn('{{trigger.message_id}}',text) # schedule has no original human message
        self.assertNotIn('22:00前完成',text)

    def test_creation_is_explicit_and_wake_is_short(self):
        self.assertIn('仅更新已有 Issue', self.workflow()['steps'][0]['text'])
        w = yaml.load(m.render('desk', issue_mode='create-or-update'), Loader=yaml.BaseLoader)
        self.assertIn('更新或创建 Issue', w['steps'][0]['text'])
        self.assertLess(len(w['steps'][0]['text']), 350)
        with self.assertRaises(ValueError):
            m.render('desk', issue_mode='create-unrestricted')

    def test_yaml_injection_and_unverified_agent_name_rejected(self):
        for agent in ['', 'desk\nsteps: evil','@desk','<desk-name>','A-desk','a'*65]:
            with self.subTest(agent=agent),self.assertRaises(ValueError):m.render(agent)

    def test_runtime_entry_matches_lightweight_comment_contract(self):
        runtime=(ROOT/'references/runtime-setup.md').read_text()
        daily=runtime.split('**新建业务 Channel 的每日默认项**：',1)[1].split('\n\n',1)[0]
        self.assertNotRegex(daily,r'验收[^。；\n]*(?:持久账本|单writer|锁)')
        self.assertIn('写前查重',daily)
        self.assertIn('写后回读',daily)
        self.assertIn('best-effort',runtime)
        method=(ROOT.parents[2]/'skills/collaboration/channel-issue-progress/SKILL.md').read_text()
        self.assertIn('不提供原子幂等或 exactly-once 保证',method)

    def test_setup_entry_and_method_exist(self):
        repo=ROOT.parents[2]
        for ref in ['SKILL.md','references/runtime-setup.md','references/scheduled-workflows.md']:
            self.assertIn('channel-issue-workflow.md',(ROOT/ref).read_text())
        self.assertTrue((repo/'skills/collaboration/channel-issue-progress/SKILL.md').exists())


if __name__ == '__main__':unittest.main()
