import copy
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'cs_email.py'
sys.path.insert(0, str(SCRIPT.parent))


class EmailCLI(unittest.TestCase):
    def test_cli_exposes_campaign_and_translation_commands(self):
        run = subprocess.run([sys.executable, str(SCRIPT), '--help'], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        for command in ('plan', 'submit', 'progress', 'operation', 'operations'):
            self.assertIn(command, run.stdout)


class FakeCS:
    def __init__(self):
        self.calls = []
        self.reads = {
            '/email/accounts': [{'id': 1, 'brand': 'KB', 'user_id': 17, 'email': 'sender@example.com', 'auth_type': 'oauth'}],
            '/email/templates': [{'id': 3, 'brand': 'KB', 'name': 'Notice', 'locale': 'en-us', 'subject': 'Test', 'body_html': '<p>Test</p>'}],
            '/email/templates/3/translations': [{'id': 4, 'locale': 'fr-fr', 'outdated': False}],
            '/email/templates/3/attachments': [],
            '/email/templates/3/inline-images': [],
            '/email/recipient-groups': [{'id': 5, 'brand': 'KB', 'name': 'Test group', 'recipient_count': 2}],
            '/email/recipient-groups/5/recipients': [
                {'id': 8, 'email': 'A@example.com', 'locale': 'en-us', 'timezone': 'Asia/Shanghai'},
                {'id': 9, 'email': 'B@outside.example', 'locale': 'fr-fr', 'timezone': 'Europe/Paris'},
            ],
            '/email/tasks': [],
            '/email/tasks/71': {'id': 71, 'account_id': 1, 'status': 'processing'},
            '/email/tasks/71/progress/detail': {'task_id': 71, 'emails': [
                {'id': 87, 'status': 'sent', 'email': 'A@example.com'},
                {'id': 88, 'status': 'failed', 'email': 'B@outside.example'},
            ]},
        }
        self.identity = {'id': 17, 'username': 'alice'}
        self.oauth = {'account_id': 1, 'success': True, 'token_status': {'can_send_email': True}}

    def request(self, method, path, *, query=None, body=None, **kwargs):
        self.calls.append((method, path, query, body))
        if method == 'GET':
            return copy.deepcopy(self.reads[path])
        if path == '/email/accounts/oauth/1/refresh-token':
            return copy.deepcopy(self.oauth)
        if path == '/email/tasks':
            return {'id': 71, 'account_id': body['account_id'], 'status': 'processing'}
        return {'success': True}


class CampaignTests(unittest.TestCase):
    def setUp(self):
        import cs_email
        self.module = cs_email
        self.api = FakeCS()
        self.now = datetime(2026, 12, 2, 8, tzinfo=timezone.utc)
        self.params = {'brand': 'KB', 'account_id': 1, 'template_id': 3, 'recipient_group_id': 5,
                       'schedule': 'utc', 'at': '2026-12-03T17:30:00+08:00', 'campaign_key': 'request-71'}

    def plan(self, **changes):
        return self.module.plan_campaign(self.api, self.params | changes, now=self.now)

    def submit(self, digest, **changes):
        return self.module.submit_campaign(self.api, self.params | changes, digest, now=self.now)

    def test_utc_and_local_preserve_their_distinct_clock_semantics(self):
        utc = self.plan()
        self.assertEqual(utc['payload']['scheduled_time'], '2026-12-03T09:30:00Z')
        self.assertEqual(utc['payload']['scheduled_time_mode'], 'datetime')
        local = self.plan(schedule='local', at='2026-12-03T17:30:00')
        self.assertEqual(local['payload']['scheduled_time'], '2026-12-03T17:30:00Z')
        self.assertEqual(local['payload']['timezone_mode'], 'local')
        self.assertEqual(local['payload']['scheduled_time_mode'], 'time_only')
        self.assertEqual(local['recipient_count'], 2)
        self.assertEqual(local['external_count'], 1)
        self.assertNotIn('outside.example', str(local))

    def test_now_plan_remains_valid_until_submit_and_uses_submit_clock(self):
        plan = self.plan(schedule='now', at=None)
        later = datetime(2026, 12, 2, 8, 1, tzinfo=timezone.utc)
        self.module.submit_campaign(self.api, self.params | {'schedule': 'now', 'at': None}, plan['fingerprint'], now=later)
        body = next(call[3] for call in self.api.calls if call[:2] == ('POST', '/email/tasks'))
        self.assertEqual(body['scheduled_time'], '2026-12-02T08:01:00Z')

    def test_timezone_input_validation_and_past_utc(self):
        for changes in ({'at': '2026-12-03T17:30'}, {'schedule': 'local'}, {'at': '2026-12-02T01:00:00Z'}):
            with self.subTest(changes=changes), self.assertRaises(self.module.EmailError):
                self.plan(**changes)

    def test_local_plan_changes_when_a_recipient_rolls_to_the_next_day(self):
        params = self.params | {'schedule': 'local', 'at': '2026-12-02T16:05:00'}
        before = self.module.plan_campaign(self.api, params, now=self.now)
        after = self.module.plan_campaign(self.api, params, now=self.now.replace(minute=10))
        self.assertEqual(before['local_next_day_count'], 0)
        self.assertEqual(after['local_next_day_count'], 1)
        self.assertNotEqual(before['fingerprint'], after['fingerprint'])

    def test_ambiguous_and_nonexistent_local_clock_times_require_a_different_time(self):
        for at in ('2027-03-28T02:30:00', '2027-10-31T02:30:00'):
            with self.subTest(at=at), self.assertRaisesRegex(self.module.EmailError, '夏令时'):
                self.plan(schedule='local', at=at)

    def test_unknown_identity_resources_are_rejected_before_scheduling(self):
        self.api.reads['/email/accounts'][0]['user_id'] = 18
        with self.assertRaises(self.module.EmailError):
            self.plan()
        self.assertFalse(any(call[0] == 'POST' for call in self.api.calls))

    def test_changed_recipient_or_template_blocks_creation(self):
        digest = self.plan()['fingerprint']
        self.api.reads['/email/recipient-groups/5/recipients'][0]['email'] = 'different@example.com'
        with self.assertRaises(self.module.EmailError):
            self.submit(digest)
        self.assertFalse(any(call[0] == 'POST' for call in self.api.calls))

    def test_oauth_unusable_blocks_creation(self):
        digest = self.plan()['fingerprint']
        self.api.oauth['token_status']['can_send_email'] = False
        with self.assertRaisesRegex(self.module.EmailError, 'OAuth'):
            self.submit(digest)
        self.assertEqual([call[:2] for call in self.api.calls if call[0] == 'POST'], [
            ('POST', '/email/accounts/oauth/1/refresh-token'),
        ])

    def test_verified_plan_submits_once_then_reads_per_recipient_progress(self):
        result = self.submit(self.plan()['fingerprint'])
        self.assertEqual(result['task']['id'], 71)
        self.assertTrue(result['verified'])
        self.assertEqual(result['progress']['counts'], {'sent': 1, 'failed': 1})
        self.assertTrue(result['progress']['all_terminal'])
        self.assertEqual([call[:2] for call in self.api.calls if call[0] == 'POST'], [
            ('POST', '/email/accounts/oauth/1/refresh-token'), ('POST', '/email/tasks'),
        ])

    def test_submit_mismatch_preserves_created_task_id_for_reconciliation(self):
        self.api.reads['/email/tasks/71/progress/detail']['emails'].pop()
        result = self.submit(self.plan()['fingerprint'])
        self.assertEqual(result['task']['id'], 71)
        self.assertFalse(result['verified'])
        self.assertEqual(result['expected_count'], 2)

    def test_submit_verifies_recipient_set_even_when_count_is_correct(self):
        self.api.reads['/email/tasks/71/progress/detail']['emails'][0]['email'] = 'wrong@example.com'
        result = self.submit(self.plan()['fingerprint'])
        self.assertFalse(result['verified'])
        self.assertEqual(result['task']['id'], 71)

    def test_submit_verifies_fixed_locale_and_account(self):
        self.api.reads['/email/templates/3/translations'] = []
        result = self.submit(self.plan(fixed_locale='en-us')['fingerprint'], fixed_locale='en-us')
        self.assertFalse(result['verified'])
        for row in self.api.reads['/email/tasks/71/progress/detail']['emails']:
            row['template_locale_used'] = 'en-us'
        result = self.submit(self.plan(fixed_locale='en-us')['fingerprint'], fixed_locale='en-us')
        self.assertTrue(result['verified'])
        self.api.reads['/email/tasks/71']['account_id'] = 99
        result = self.submit(self.plan()['fingerprint'])
        self.assertFalse(result['verified'])

    def test_missing_total_and_public_domain_under_count_cannot_pass_a_cap(self):
        self.api.reads['/email/recipient-groups'][0].pop('recipient_count')
        with self.assertRaises(self.module.EmailError):
            self.plan()
        self.api.reads['/email/recipient-groups'][0]['recipient_count'] = 2
        with self.assertRaises(self.module.EmailError):
            self.plan(max_daily_external=1)

    def test_replayed_campaign_returns_original_receipt_without_resubmitting(self):
        digest = self.plan()['fingerprint']
        with tempfile.TemporaryDirectory() as state:
            first = self.module.submit_campaign(self.api, self.params, digest, now=self.now, state=Path(state))
            second = self.module.submit_campaign(self.api, self.params, digest, now=self.now, state=Path(state))
            self.assertTrue(second['replayed'])
            self.assertEqual(second['task']['id'], first['task']['id'])
            with self.assertRaises(self.module.EmailError):
                self.module.submit_campaign(self.api, self.params, 'changed', now=self.now, state=Path(state))
        self.assertEqual(sum(call[:2] == ('POST', '/email/tasks') for call in self.api.calls), 1)

    def test_uncertain_write_preserves_reservation_and_blocks_a_second_post(self):
        original = self.api.request

        def timeout(method, path, **kwargs):
            response = original(method, path, **kwargs)
            if (method, path) == ('POST', '/email/tasks'):
                raise self.module.EmailError('transport error')
            return response

        digest = self.plan()['fingerprint']
        self.api.request = timeout
        with tempfile.TemporaryDirectory() as state:
            for _attempt in range(2):
                with self.assertRaises(self.module.EmailError):
                    self.module.submit_campaign(self.api, self.params, digest, now=self.now, state=Path(state))
        self.assertEqual(sum(call[:2] == ('POST', '/email/tasks') for call in self.api.calls), 1)

    def test_unenforced_filters_cap_and_fixed_language_fail_closed(self):
        for changes in ({'recipient_filters': {'locale': 'fr-fr'}}, {'max_daily_external': 0}, {'fixed_locale': 'en-us'}):
            with self.subTest(changes=changes), self.assertRaises(self.module.EmailError):
                self.plan(**changes)
        self.api.reads['/email/templates/3/translations'] = []
        result = self.plan(fixed_locale='en-us')
        self.assertFalse(result['payload']['use_locale_language'])
        self.assertEqual(result['payload']['locale_preference'], 'en-us')

    def test_translation_and_group_import_use_native_contract(self):
        self.module.run_operation(self.api, 'translate-batch', [3], {'target_locales': ['fr-fr', 'ja-jp']}, {}, apply=True)
        self.assertIn(('POST', '/email/templates/3/batch-translate', {}, {'target_locales': ['fr-fr', 'ja-jp']}), self.api.calls)
        self.module.run_operation(self.api, 'recipients-add', [5], {'recipients': [{'email': 'x@example.com'}]}, {'skip_invalid': 'false'}, apply=True)
        self.assertIn(('POST', '/email/recipient-groups/5/recipients', {'skip_invalid': 'false'}, {'recipients': [{'email': 'x@example.com'}]}), self.api.calls)

    def test_translation_does_not_write_to_an_unlisted_template(self):
        with self.assertRaises(self.module.EmailError):
            self.module.run_operation(self.api, 'translate-batch', [33], {'target_locales': ['fr-fr']}, {}, apply=True)
        self.assertFalse(any(call[0] == 'POST' for call in self.api.calls))

    def test_version_editor_is_current_personal_username(self):
        self.module.run_operation(self.api, 'template-version-create', [3], {'editor_id': 'other'}, {}, apply=True)
        self.assertEqual(self.api.calls[-1][3]['editor_id'], 'alice')

    def test_nested_translation_operation_scopes_id_to_visible_parent(self):
        with self.assertRaises(self.module.EmailError):
            self.module.run_operation(self.api, 'translation-update', [3, 99], {'subject': 'new'}, {}, apply=True)
        self.assertEqual([call[1] for call in self.api.calls], ['/email/templates', '/email/templates/3/translations'])

    def test_fixed_language_rejects_a_sibling_template_with_same_name(self):
        self.api.reads['/email/templates/3/translations'] = []
        self.api.reads['/email/templates'].append({'id': 7, 'name': 'Notice', 'brand': 'KB', 'locale': 'fr-fr'})
        with self.assertRaises(self.module.EmailError):
            self.plan(fixed_locale='en-us')

    def test_writes_need_explicit_apply_and_progress_needs_visible_task(self):
        with self.assertRaises(self.module.EmailError):
            self.module.run_operation(self.api, 'template-create', [], {'name': 'Test'}, {}, apply=False)
        self.assertEqual(self.api.calls, [])
        self.module.task_progress(self.api, 71)
        self.assertEqual([call[:2] for call in self.api.calls], [('GET', '/email/tasks/71'), ('GET', '/email/accounts'), ('GET', '/email/tasks/71/progress/detail')])

    def test_child_mutations_require_membership_in_the_selected_parent(self):
        for name, ids in (
            ('recipient-remove', [5, 99]), ('message-cancel', [71, 99]),
            ('attachment-delete', [3, 99]), ('attachment-download', [3, 99]), ('inline-image-delete', [3, 99]),
        ):
            self.api.calls.clear()
            with self.subTest(operation=name), self.assertRaises(self.module.EmailError):
                self.module.run_operation(self.api, name, ids, None, {}, apply=True, download='unused')
            self.assertFalse(any(call[0] != 'GET' for call in self.api.calls))

    def test_read_rejects_a_request_body(self):
        with self.assertRaises(self.module.EmailError):
            self.module.run_operation(self.api, 'accounts', [], {'brand': 'KB'}, {}, apply=False)
        self.assertEqual(self.api.calls, [])

    def test_cancel_pending_skips_terminal_records(self):
        self.api.reads['/email/tasks/71/progress/detail']['emails'][1]['status'] = 'pending'
        report = self.module.cancel_pending(self.api, 71)
        self.assertEqual(report['requested'], 1)
        self.assertEqual([call[1] for call in self.api.calls if call[0] == 'DELETE'], ['/email/tasks/71/progress/88'])

    def test_cancel_pending_reports_email_that_finished_during_cancel(self):
        row = self.api.reads['/email/tasks/71/progress/detail']['emails'][1]
        row['status'] = 'pending'
        original = self.api.request

        def raced_send(method, path, **kwargs):
            if method == 'DELETE':
                row['status'] = 'sent'
                raise self.module.EmailError('not pending')
            return original(method, path, **kwargs)

        self.api.request = raced_send
        report = self.module.cancel_pending(self.api, 71)
        self.assertEqual(report['errors'], [])
        self.assertEqual(report['finished_before_cancel'], [{'progress_id': 88, 'status': 'sent'}])

    def test_csv_import_builds_native_contacts_and_rejects_surplus_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'recipients.csv'
            path.write_text('\ufeffEmail,Locale,Timezone\n test@example.com ,fr-fr,Europe/Paris\n', encoding='utf-8')
            self.assertEqual(self.module.read_recipient_csv(path), {'recipients': [
                {'email': 'test@example.com', 'locale': 'fr-fr', 'timezone': 'Europe/Paris'}
            ]})
            path.write_text('email,locale\net@example.com,fr-fr,surplus\n', encoding='utf-8')
            with self.assertRaises(self.module.EmailError):
                self.module.read_recipient_csv(path)

    def test_detail_csv_requires_explicit_path_and_escapes_formulas(self):
        self.api.reads['/email/tasks/71/progress/detail']['emails'][0]['email'] = '=test@example.com'
        with tempfile.TemporaryDirectory() as tmp:
            target = str(Path(tmp) / 'progress.csv')
            self.module.task_progress(self.api, 71, csv_path=target)
            self.assertIn("'=test@example.com", Path(target).read_text())
            with self.assertRaises(FileExistsError):
                self.module.task_progress(self.api, 71, csv_path=target)

    def test_inline_image_sends_the_mime_type_the_server_validates(self):
        original = self.api.request
        uploads = []

        def capture(method, path, **kwargs):
            if (method, path) == ('POST', '/email/templates/3/upload-image'):
                uploads.append(kwargs['data'])
            return original(method, path, **kwargs)

        self.api.request = capture
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'sample.png'
            file.write_bytes(b'\x89PNG\r\n\x1a\n')
            self.module.run_operation(self.api, 'inline-image-upload', [3], None, {}, apply=True, upload=file)
        self.assertIn(b'Content-Type: image/png\r\n', uploads[0])

    def test_native_translation_partial_failure_is_not_a_success_exit(self):
        results = {'fr-fr': {'success': True}, 'ja-jp': {'success': False}}
        self.assertEqual(self.module.operation_exit('translate-batch', results), 2)
        self.assertEqual(self.module.operation_exit('translate-batch', {'fr-fr': {'success': True}}), 0)


class AuthTests(unittest.TestCase):
    def test_token_uses_native_identity_and_rejects_mismatch_before_business_calls(self):
        from cs_email import Client, EmailError
        seen = []

        def transport(request, **kwargs):
            seen.append((request.method, request.full_url, request.get_header('Authorization')))
            return {'id': 11, 'username': 'wrong'}

        with self.assertRaises(EmailError):
            Client(env={'CS_WORKSPACE_TOKEN': 'sample', 'CS_WORKSPACE_USERNAME': 'alice'}, transport=transport)
        self.assertEqual(seen, [('GET', 'https://cs.addx.live/api/v1/auth/me', 'Bearer sample')])

    def test_login_uses_form_without_putting_password_in_url(self):
        from cs_email import Client
        seen = []

        def transport(request, **kwargs):
            seen.append(request)
            if request.full_url.endswith('/auth/token'):
                return {'access_token': 'sample'}
            return {'id': 17, 'username': 'alice'}

        client = Client(env={'CS_WORKSPACE_USERNAME': 'alice', 'CS_WORKSPACE_PASSWORD': 'demo secret'}, transport=transport)
        self.assertEqual(client.identity['id'], 17)
        self.assertEqual(seen[0].data, b'username=alice&password=demo+secret')
        self.assertNotIn('demo', seen[0].full_url)
        self.assertEqual(seen[1].get_header('Authorization'), 'Bearer sample')

    def test_insecure_service_url_is_refused_before_login(self):
        from cs_email import Client, EmailError
        with self.assertRaises(EmailError):
            Client(env={'CS_WORKSPACE_URL': 'http://cs.addx.live', 'CS_WORKSPACE_TOKEN': 'sample'})


if __name__ == '__main__':
    unittest.main()
