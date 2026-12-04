"""request_decision.py: decision comment once, status and assignee replaced, everything read back."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import request_decision as rd  # noqa: E402
from check_artifact_binding import HOST  # noqa: E402

REPO = 'group/app'
PATH = 'projects/group%2Fapp/issues/7'
ISSUE = f'https://{HOST}/{REPO}/-/issues/7'
ME = {'id': 10, 'username': 'ai-agent-x', 'state': 'active'}
QLV = {'id': 20, 'username': 'qlv', 'state': 'active'}
BOT = {'id': 30, 'username': 'renovate-bot', 'state': 'active'}


class FakeClient:
    """Answers the GitLab REST calls the script makes, and applies its writes, like GitLab would."""

    def __init__(self):
        self.issue = {'id': 700, 'iid': 7, 'project_id': 5, 'state': 'opened', 'web_url': ISSUE,
                      'labels': ['status::in-progress', 'flag/blocked', 'team::infra'], 'assignees': [{'id': 10}]}
        self.notes = []
        self.users = {'qlv': QLV, 'renovate-bot': BOT}
        self.members = {20: 30, 30: 30}
        self.label_exists = True
        self.writes = []
        self.ignore_assignee = False

    def get(self, endpoint):
        return self.request(endpoint)

    def request(self, endpoint, method='GET', payload=None):
        if method == 'POST' and endpoint == PATH + '/notes':
            note = {'id': 900 + len(self.notes), 'body': payload['body'], 'author': {'id': ME['id']}, 'system': False}
            self.notes.append(note)
            self.writes.append(('POST', payload))
            return copy.deepcopy(note)
        if method == 'PUT' and endpoint == PATH:
            self.writes.append(('PUT', payload))
            remove = set((payload.get('remove_labels') or '').split(','))
            labels = [label for label in self.issue['labels'] if label not in remove]
            self.issue['labels'] = labels + [payload['add_labels']]
            if not self.ignore_assignee:
                self.issue['assignees'] = [{'id': value} for value in payload['assignee_ids']]
            return copy.deepcopy(self.issue)
        if endpoint == 'user':
            return dict(ME)
        if endpoint == PATH:
            return copy.deepcopy(self.issue)
        if endpoint.startswith('users?username='):
            name = endpoint.split('=', 1)[1]
            return [dict(self.users[name])] if name in self.users else []
        if endpoint.startswith('projects/5/members/all/'):
            user = int(endpoint.rsplit('/', 1)[1])
            if user not in self.members:
                raise rd.Error('API_READ_FAILED')
            return {'id': user, 'access_level': self.members[user]}
        if endpoint.startswith('projects/5/labels?'):
            return [{'name': rd.AWAITING}] if self.label_exists else [{'name': 'status::in-progress'}]
        raise AssertionError('unexpected call ' + method + ' ' + endpoint)

    def pages(self, endpoint):
        assert endpoint == PATH + '/notes'
        return copy.deepcopy(self.notes)


def run_cli(client, *extra, decider='qlv', options=('A=扩容到 6 台，月成本 +3k', 'B=先限流，用户高峰期会排队'), recommend='A'):
    argv = ['--issue', ISSUE, '--decider', decider, '--question', 'GPU 节点怎么扩',
            '--recommend', recommend, '--reason', '高峰期排队已经影响 SLA', *extra]
    for option in options:
        argv += ['--option', option]
    stream = io.StringIO()
    with mock.patch.object(rd, 'Client', return_value=client), contextlib.redirect_stdout(stream):
        code = rd.main(argv)
    return code, json.loads(stream.getvalue())


class RequestDecisionTests(unittest.TestCase):
    def test_dry_run_plans_without_writing(self):
        client = FakeClient()
        code, out = run_cli(client, '--dry-run')
        self.assertEqual((code, out['verdict']), (0, 'DRY_RUN'))
        self.assertEqual(out['plan']['remove_labels'], ['flag/blocked', 'status::in-progress'])
        self.assertEqual(out['plan']['return_to'], 'ai-agent-x')
        self.assertIn('**需要你决定：** GPU 节点怎么扩', out['comment'])
        self.assertIn('- **B：** 先限流，用户高峰期会排队', out['comment'])
        self.assertIn('**我的建议：** A，因为高峰期排队已经影响 SLA', out['comment'])
        self.assertIn('把事项改回 `status::in-progress` 并指派回给 @ai-agent-x', out['comment'])
        self.assertEqual(client.writes, [])

    def test_hands_over_and_reads_back(self):
        client = FakeClient()
        code, out = run_cli(client)
        self.assertEqual((code, out['verdict'], out['errors']), (0, 'DONE', []))
        self.assertEqual([kind for kind, _ in client.writes], ['POST', 'PUT'], 'comment first, then status and assignee')
        put = client.writes[1][1]
        self.assertEqual(put, {'add_labels': 'status::awaiting-decision', 'assignee_ids': [20],
                               'remove_labels': 'flag/blocked,status::in-progress'})
        self.assertEqual(sorted(client.issue['labels']), ['status::awaiting-decision', 'team::infra'], 'other labels stay')
        self.assertTrue(client.notes[0]['body'].startswith('<!-- addx.decision-request/v1 key='))
        self.assertTrue(client.notes[0]['body'].endswith('\n@qlv'))

    def test_rerun_reuses_the_comment(self):
        client = FakeClient()
        run_cli(client)
        code, out = run_cli(client)
        self.assertEqual((code, out['verdict'], out['reused_comment']), (0, 'DONE', True))
        self.assertEqual([kind for kind, _ in client.writes], ['POST', 'PUT', 'PUT'])

    def test_a_different_comment_under_the_same_marker_stops(self):
        client = FakeClient()
        run_cli(client)
        client.notes[0]['body'] += '\n（被改过）'
        self.assertEqual(run_cli(client)[1]['errors'], ['DECISION_COMMENT_CONFLICT'])

    def test_readback_catches_an_assignee_that_did_not_change(self):
        client = FakeClient()
        client.ignore_assignee = True
        self.assertEqual(run_cli(client)[1]['errors'], ['ASSIGNEE_READBACK_MISMATCH'])

    def test_refusals(self):
        cases = [
            ({'decider': 'renovate-bot'}, None, 'DECIDER_IS_BOT'),
            ({'decider': 'nobody'}, None, 'DECIDER_NOT_FOUND'),
            ({'recommend': 'C'}, None, 'RECOMMENDATION_NOT_AN_OPTION'),
            ({'options': ('A=只有一个办法',)}, None, 'OPTIONS_REQUIRE_TWO_TO_SIX'),
            ({'options': ('A=一', 'A=二')}, None, 'DUPLICATE_OPTION'),
            ({'options': ('A=一', 'b=二')}, None, 'INVALID_OPTION'),
            ({}, lambda c: c.members.pop(20), 'DECIDER_CANNOT_SEE_ISSUE'),
            ({}, lambda c: c.members.__setitem__(20, 10), 'DECIDER_CANNOT_SEE_ISSUE'),
            ({}, lambda c: setattr(c, 'label_exists', False), 'AWAITING_LABEL_MISSING'),
            ({}, lambda c: c.issue.__setitem__('state', 'closed'), 'ISSUE_NOT_OPENED'),
            ({}, lambda c: c.users['qlv'].__setitem__('state', 'blocked'), 'DECIDER_NOT_ACTIVE'),
        ]
        for kwargs, change, code in cases:
            with self.subTest(code=code, kwargs=kwargs):
                client = FakeClient()
                client.users = copy.deepcopy(client.users)
                if change:
                    change(client)
                status, out = run_cli(client, **kwargs)
                self.assertEqual((status, out['verdict'], out['errors']), (1, 'BLOCKED', [code]))
                self.assertEqual(client.writes, [], 'nothing is written when a check fails')

    def test_untrusted_issue_url(self):
        stream = io.StringIO()
        with mock.patch.object(rd, 'Client', return_value=FakeClient()), contextlib.redirect_stdout(stream):
            code = rd.main(['--issue', 'https://evil.example/group/app/-/issues/7', '--decider', 'qlv', '--question', 'q',
                            '--option', 'A=a', '--option', 'B=b', '--recommend', 'A', '--reason', 'r'])
        self.assertEqual((code, json.loads(stream.getvalue())['errors']), (1, ['UNTRUSTED_ISSUE_URL']))

    def test_bot_names(self):
        for name, bot in (('renovate-bot', True), ('project_12_bot_ab12', True), ('group_5_bot', True),
                          ('qlv', False), ('abbott', False), ('robotics-lead', False)):
            with self.subTest(name=name):
                self.assertEqual(rd.is_bot({'username': name}), bot)


if __name__ == '__main__':
    unittest.main()
