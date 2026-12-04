#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Use CS Workspace mail APIs with the operator's existing identity."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import hashlib
from http.client import HTTPException
import json
import mimetypes
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib import error, parse, request
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class EmailError(Exception):
    pass


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_http(req, *, raw=False):
    with request.build_opener(NoRedirect).open(req, timeout=60) as response:
        content = response.read()
        return content if raw else json.loads(content) if content else None


class Client:
    def __init__(self, env=None, transport=read_http):
        env = os.environ if env is None else env
        self.base = env.get('CS_WORKSPACE_URL', 'https://cs.addx.live').rstrip('/')
        url = parse.urlsplit(self.base)
        if url.scheme != 'https' or not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
            raise EmailError('CS_WORKSPACE_URL 必须是 HTTPS 服务根地址')
        self.transport = transport
        self.token = env.get('CS_WORKSPACE_TOKEN')
        username = env.get('CS_WORKSPACE_USERNAME')
        if not self.token:
            password = env.get('CS_WORKSPACE_PASSWORD')
            if not username or not password:
                raise EmailError('缺少个人 CS Bearer 或 CS_WORKSPACE_USERNAME/PASSWORD')
            payload = parse.urlencode({'username': username, 'password': password}).encode()
            auth = self.request('POST', '/auth/token', data=payload, content_type='application/x-www-form-urlencoded')
            self.token = auth.get('access_token') if isinstance(auth, dict) else None
            if not self.token:
                raise EmailError('CS 登录响应缺少 Bearer')
        self.identity = self.request('GET', '/auth/me')
        if not isinstance(self.identity, dict) or type(self.identity.get('id')) is not int or not self.identity.get('username'):
            raise EmailError('无法从 /auth/me 识别当前个人 CS 账号')
        if username and self.identity['username'].casefold() != username.casefold():
            raise EmailError('Bearer 身份与 CS_WORKSPACE_USERNAME 不一致')

    def request(self, method, path, *, query=None, body=None, data=None, content_type=None, raw=False):
        headers = {'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode()
            content_type = 'application/json'
        if content_type:
            headers['Content-Type'] = content_type
        url = self.base + '/api/v1' + path
        if query:
            url += '?' + parse.urlencode(query)
        req = request.Request(url, method=method, headers=headers, data=data)
        try:
            return self.transport(req, raw=raw)
        except error.HTTPError as exc:
            suffix = '。写入结果待核实，请先回读，避免重复提交' if method != 'GET' and exc.code >= 500 else ''
            raise EmailError(f'{method} {path} 返回 HTTP {exc.code}{suffix}') from None
        except (HTTPException, error.URLError, OSError, ValueError):
            suffix = '。写入结果未知，请先回读，避免重复提交' if method != 'GET' else ''
            raise EmailError(f'{method} {path} 未取得有效响应{suffix}') from None


# Operation names mirror the mail UI and published OpenAPI. Task creation uses plan/submit.
OPERATIONS = {
    'accounts': ('GET', 'accounts'),
    'account-add': ('POST', 'accounts'),
    'account-update': ('PUT', 'accounts/{0}'),
    'account-delete': ('DELETE', 'accounts/{0}'),
    'account-test': ('POST', 'accounts/test'),
    'oauth-status': ('GET', 'accounts/oauth/status'),
    'oauth-refresh': ('POST', 'accounts/oauth/{0}/refresh-token'),
    'oauth-disconnect': ('DELETE', 'accounts/oauth/{0}'),
    'templates': ('GET', 'templates'),
    'template-get': ('GET', 'templates/{0}'),
    'template-create': ('POST', 'templates'),
    'template-update': ('PUT', 'templates/{0}'),
    'template-delete': ('DELETE', 'templates/{0}'),
    'template-optimize': ('POST', 'templates/optimize'),
    'template-versions': ('GET', 'templates/{0}/versions'),
    'template-version-create': ('POST', 'templates/{0}/versions'),
    'template-version-restore': ('POST', 'templates/versions/{1}/restore'),
    'template-version-delete': ('DELETE', 'templates/versions/{1}'),
    'translations': ('GET', 'templates/{0}/translations'),
    'translation-get': ('GET', 'templates/translations/{1}'),
    'translation-create': ('POST', 'templates/{0}/translations'),
    'translation-update': ('PUT', 'templates/translations/{1}'),
    'translation-delete': ('DELETE', 'templates/translations/{1}'),
    'translate-one': ('POST', 'templates/{0}/translate-single'),
    'translate-batch': ('POST', 'templates/{0}/batch-translate'),
    'translation-versions': ('GET', 'templates/translations/{1}/versions'),
    'translation-version-create': ('POST', 'templates/translations/{1}/versions'),
    'translation-version-restore': ('POST', 'templates/translations/versions/{2}/restore'),
    'translation-version-delete': ('DELETE', 'templates/translations/versions/{2}'),
    'attachments': ('GET', 'templates/{0}/attachments'),
    'attachment-upload': ('POST', 'templates/{0}/attachments/upload'),
    'attachment-download': ('GET', 'templates/{0}/attachments/{1}/download'),
    'attachment-delete': ('DELETE', 'templates/{0}/attachments/{1}'),
    'inline-images': ('GET', 'templates/{0}/inline-images'),
    'inline-image-upload': ('POST', 'templates/{0}/upload-image'),
    'inline-image-delete': ('DELETE', 'templates/{0}/inline-images/{1}'),
    'groups': ('GET', 'recipient-groups'),
    'group-create': ('POST', 'recipient-groups'),
    'group-update': ('PUT', 'recipient-groups/{0}'),
    'group-delete': ('DELETE', 'recipient-groups/{0}'),
    'recipients': ('GET', 'recipient-groups/{0}/recipients'),
    'recipients-add': ('POST', 'recipient-groups/{0}/recipients'),
    'recipient-remove': ('DELETE', 'recipient-groups/{0}/recipients/{1}'),
    'tasks': ('GET', 'tasks'),
    'task-get': ('GET', 'tasks/{0}'),
    'task-delete': ('DELETE', 'tasks/{0}'),
    'message-cancel': ('DELETE', 'tasks/{0}/progress/{1}'),
}

QUERY_FIELDS = {'templates': {'locale', 'brand'}, 'groups': {'brand'}, 'tasks': {'brand'}, 'recipients-add': {'skip_invalid'}}
BRANDS = {'KB', 'SF', 'VH', 'CS'}
TERMINAL = {'sent', 'failed', 'cancelled'}


def checked_rows(rows, label):
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise EmailError(f'{label}列表响应无效')
    return rows


def visible_row(rows, row_id, label):
    found = next((row for row in checked_rows(rows, label) if row.get('id') == row_id), None)
    if found is None:
        raise EmailError(f'当前个人 CS 账号列表中没有{label} ID {row_id}')
    return found


def own_account(api, account_id):
    account = visible_row(api.request('GET', '/email/accounts'), account_id, '发件账号')
    if account.get('user_id') != api.identity['id']:
        raise EmailError('发件账号未绑定到当前个人 CS 账号')
    return account


def oauth_ready(response, account_id):
    if not isinstance(response, dict) or response.get('account_id') != account_id:
        return False
    status = response.get('token_status')
    return response.get('success') is True and isinstance(status, dict) and status.get('can_send_email') is True


def check_sender(api, account):
    if account.get('auth_type') == 'smtp':
        return
    if account.get('auth_type') != 'oauth':
        raise EmailError('未识别的发件账号认证方式')
    response = api.request('POST', f"/email/accounts/oauth/{account['id']}/refresh-token")
    if not oauth_ready(response, account['id']):
        raise EmailError('发件账号 OAuth 当前不可用。请在 CS Workspace 重新授权 Microsoft 邮箱')


def resolve_schedule(schedule, at, now):
    if schedule == 'now' and at is None:
        when = now
    elif schedule in {'utc', 'local'} and isinstance(at, str) and 'T' in at:
        try:
            when = datetime.fromisoformat(at.replace('Z', '+00:00'))
        except ValueError:
            raise EmailError('发送时间必须是 ISO 8601 日期时间') from None
        if schedule == 'utc' and (when.tzinfo is None or when <= now):
            raise EmailError('UTC 模式需要带时区且晚于当前时间的日期时间')
        if schedule == 'local' and when.tzinfo is not None:
            raise EmailError('当地时间模式需要不带 UTC 偏移的日期时间')
    else:
        raise EmailError('发送模式为 now、utc 或 local。定时发送需要 at')
    return (when.replace(tzinfo=timezone.utc) if schedule == 'local' else when.astimezone(timezone.utc)).isoformat(timespec='seconds').replace('+00:00', 'Z')


def digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def campaign_key(config):
    key = config.get('campaign_key')
    if not isinstance(key, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,119}', key):
        raise EmailError('需要稳定的 campaign_key，例如交办 ID 或工单号')
    return key


def plan_campaign(api, config, *, now=None):
    now = now or datetime.now(timezone.utc)
    allowed = {'brand', 'account_id', 'template_id', 'recipient_group_id', 'schedule', 'at',
               'fixed_locale', 'send_interval_seconds', 'max_daily_external', 'priority', 'default_timezone',
               'campaign_key'}
    if set(config) - allowed:
        raise EmailError('发现该发送流程未使用的参数。筛选发送请先创建显式收件人子组')
    key = campaign_key(config)
    brand = config.get('brand')
    ids = [config.get(name) for name in ('account_id', 'template_id', 'recipient_group_id')]
    if brand not in BRANDS or any(type(value) is not int or value <= 0 for value in ids):
        raise EmailError('需要品牌以及发件账号、模板、收件人组的正整数 ID')
    account_id, template_id, group_id = ids
    schedule = config.get('schedule', 'now')
    scheduled_time = resolve_schedule(schedule, config.get('at'), now)
    interval = config.get('send_interval_seconds', 30)
    cap = config.get('max_daily_external', 2000)
    priority = config.get('priority', 'normal')
    default_zone = config.get('default_timezone', 'America/Los_Angeles')
    if type(interval) is not int or not 10 <= interval <= 300 or type(cap) is not int or not 1 <= cap <= 10000:
        raise EmailError('逐封间隔须为 10–300 秒，每日外发上限须为 1–10000')
    if priority not in {'high', 'normal', 'low'}:
        raise EmailError('优先级必须为 high、normal 或 low')
    try:
        fallback_zone = ZoneInfo(default_zone)
    except (ZoneInfoNotFoundError, TypeError, ValueError):
        raise EmailError('默认时区必须是有效的 IANA 时区') from None

    account = own_account(api, account_id)
    templates = api.request('GET', '/email/templates', query={'brand': brand})
    template = visible_row(templates, template_id, '模板')
    group = visible_row(api.request('GET', '/email/recipient-groups', query={'brand': brand}), group_id, '收件人组')
    if any(row.get('brand') != brand for row in (account, template, group)):
        raise EmailError('发件账号、模板和收件人组需要属于同一品牌')
    contacts = checked_rows(api.request('GET', f'/email/recipient-groups/{group_id}/recipients'), '收件人')
    if not contacts:
        raise EmailError('收件人组为空')
    if type(group.get('recipient_count')) is not int or group['recipient_count'] != len(contacts):
        raise EmailError('收件人组人数与成员清单不一致，请重新读取')
    contacts = sorted(contacts, key=lambda row: str(row.get('id')))
    domains = Counter()
    addresses = set()
    next_day = []
    default_zone_count = 0
    local_start = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00')).replace(tzinfo=None)
    for row in contacts:
        address = row.get('email')
        if not isinstance(address, str) or not re.fullmatch(r'[^\s@]+@[^\s@]+', address):
            raise EmailError('收件人组包含无效邮箱')
        address = address.casefold()
        if address in addresses:
            raise EmailError('收件人组包含重复邮箱')
        addresses.add(address)
        domains[address.rsplit('@', 1)[1].casefold()] += 1
        if schedule == 'local':
            try:
                zone = ZoneInfo(row['timezone']) if row.get('timezone') else fallback_zone
            except (ZoneInfoNotFoundError, TypeError, ValueError):
                raise EmailError('收件人组包含无效时区，请先修正') from None
            default_zone_count += not bool(row.get('timezone'))
            recipient_now = now.astimezone(zone).replace(tzinfo=None)
            if local_start.date() < recipient_now.date():
                raise EmailError('当地日期对至少一位收件人已经过去')
            recipient_time = local_start
            if local_start <= recipient_now:
                next_day.append(address)
                recipient_time += timedelta(days=1)
            if recipient_time.replace(tzinfo=zone, fold=0).utcoffset() != recipient_time.replace(tzinfo=zone, fold=1).utcoffset():
                raise EmailError(f'{zone.key} 的发送时刻落在夏令时切换区间，请调整当地时间或指定 UTC 时刻')
    sender = account.get('email', '')
    if not isinstance(sender, str) or '@' not in sender:
        raise EmailError('发件账号地址无效')
    external = len(contacts) - domains[sender.rsplit('@', 1)[1].casefold()]
    if len(contacts) > cap:
        raise EmailError(f'逐封校验以全组 {len(contacts)} 人作为外发上界，超过任务上限 {cap}，请按日期拆分')
    translations = checked_rows(api.request('GET', f'/email/templates/{template_id}/translations'), '模板译文')
    translations = sorted(translations, key=lambda row: str(row.get('id')))
    assets = {}
    for resource in ('attachments', 'inline-images'):
        rows = checked_rows(api.request('GET', f'/email/templates/{template_id}/{resource}'), resource)
        assets[resource] = sorted(rows, key=lambda row: str(row.get('id')))
    fixed = config.get('fixed_locale')
    siblings = [row for row in templates if row.get('id') != template_id and row.get('name') == template.get('name')]
    if fixed is not None and (not isinstance(fixed, str) or fixed != template.get('locale') or translations or siblings):
        raise EmailError('统一语言要求选用目标语言的独名模板，且该模板没有译文变体')
    payload = {
        'brand': brand, 'account_id': account_id, 'template_id': template_id, 'recipient_group_id': group_id,
        'scheduled_time': scheduled_time, 'timezone_mode': 'local' if schedule == 'local' else 'worldwide',
        'scheduled_time_mode': 'time_only' if schedule == 'local' else 'datetime',
        'send_interval_seconds': interval, 'max_daily_external': cap, 'priority': priority,
        'default_timezone': default_zone, 'use_locale_language': fixed is None, 'locale_preference': fixed or 'auto',
    }
    snapshot = {
        'user': api.identity['id'], 'service': getattr(api, 'base', None), 'campaign_key': key,
        'payload': payload | ({'scheduled_time': 'now'} if schedule == 'now' else {}),
        'account': [sender, account_id, account.get('auth_type')], 'template': template,
        'translations': translations, 'assets': assets, 'contacts': contacts, 'next_day': sorted(next_day),
        'siblings': sorted(siblings, key=lambda row: str(row.get('id'))),
    }
    return {
        'fingerprint': digest(snapshot), 'recipient_digest': digest(sorted(addresses)), 'payload': payload,
        'recipient_count': len(contacts), 'external_count': external, 'campaign_key': key,
        'external_count_upper_bound': len(contacts), 'sender_auth_type': account.get('auth_type'),
        'local_next_day_count': len(next_day), 'fallback_timezone_count': default_zone_count,
        'template': template.get('name'), 'group': group.get('name'), 'schedule': schedule,
        'template_locales': [template.get('locale')] + [row.get('locale') for row in translations],
    }


def own_task(api, task_id):
    task = api.request('GET', f'/email/tasks/{task_id}')
    if not isinstance(task, dict) or task.get('id') != task_id:
        raise EmailError('任务回读身份或 ID 不匹配')
    own_account(api, task.get('account_id'))
    return task


def task_rows(api, task_id):
    task = own_task(api, task_id)
    detail = api.request('GET', f'/email/tasks/{task_id}/progress/detail')
    rows = detail.get('emails') if isinstance(detail, dict) else None
    if not isinstance(rows, list) or detail.get('task_id') != task_id:
        raise EmailError('逐封进度响应无效')
    return task, checked_rows(rows, '逐封进度')


def write_progress_csv(csv_path, rows):
    fields = ('id', 'email', 'status', 'calculated_send_time', 'sent_at', 'recipient_timezone', 'template_locale_used')
    fd = os.open(csv_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(fields)
        for row in rows:
            cells = [str(row.get(key) or '') for key in fields]
            writer.writerow(["'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value for value in cells])


def summarize_task(task, rows):
    counts = dict(Counter(row.get('status') or 'unknown' for row in rows))
    languages = dict(Counter(value for row in rows if (value := row.get('template_locale_used'))))
    return {'task_id': task['id'], 'task_status': task.get('status'), 'counts': counts,
            'account_id': task.get('account_id'), 'template_locale_counts': languages,
            'recipient_count': len(rows), 'all_terminal': bool(rows) and set(counts) <= TERMINAL}


def task_progress(api, task_id, *, expected_recipients=None, csv_path=None):
    task, rows = task_rows(api, task_id)
    result = summarize_task(task, rows)
    if expected_recipients is not None:
        addresses = [(row.get('email') or '').casefold() for row in rows]
        result['recipients_match'] = digest(sorted(addresses)) == expected_recipients
    if csv_path:
        write_progress_csv(csv_path, rows)
        result['csv'] = csv_path
    return result


def cancel_pending(api, task_id):
    _, rows = task_rows(api, task_id)
    ids = [row['id'] for row in rows if row.get('status') == 'pending']
    failures = {}
    for progress_id in ids:
        try:
            api.request('DELETE', f'/email/tasks/{task_id}/progress/{progress_id}')
        except EmailError as exc:
            failures[progress_id] = str(exc)
    task, rows = task_rows(api, task_id)
    errors = []
    finished = []
    states = {row['id']: row.get('status') for row in rows}
    for progress_id, error in failures.items():
        status = states.get(progress_id)
        if status in TERMINAL:
            finished.append({'progress_id': progress_id, 'status': status})
        else:
            errors.append({'progress_id': progress_id, 'status': status, 'error': error})
    return {'requested': len(ids), 'errors': errors, 'finished_before_cancel': finished,
            'progress': summarize_task(task, rows)}


def existing_submission(receipt, fingerprint):
    if receipt is None:
        return None
    try:
        saved = json.loads(receipt.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return None
    except ValueError:
        raise EmailError('已有提交记录正在写入或无法解析，请先核对任务列表') from None
    if not isinstance(saved, dict) or saved.get('fingerprint') != fingerprint:
        raise EmailError('该 campaign_key 已用于一个发送计划，先核对原任务')
    if not saved.get('result'):
        raise EmailError('该交办的提交结果待核实，请先核对任务列表')
    return saved['result'] | {'replayed': True}


def save_submission(receipt, fingerprint, result=None):
    values = {'fingerprint': fingerprint, 'result': result}
    if result is None:
        fd = os.open(receipt, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as file:
            json.dump(values, file)
            file.flush()
            os.fsync(file.fileno())
        return
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=receipt.parent, delete=False) as file:
        temporary = Path(file.name)
        json.dump(values, file)
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(receipt)


def submit_campaign(api, config, fingerprint, *, now=None, state=None):
    key = campaign_key(config)
    receipt = None
    if state is not None:
        state.mkdir(parents=True, exist_ok=True, mode=0o700)
        receipt = state / (digest([getattr(api, 'base', None), api.identity['id'], key]) + '.json')
        previous = existing_submission(receipt, fingerprint)
        if previous is not None:
            return previous
    plan = plan_campaign(api, config, now=now)
    if fingerprint != plan['fingerprint']:
        raise EmailError('发送计划已变化，请重新预览')
    check_sender(api, own_account(api, plan['payload']['account_id']))
    payload = plan['payload']
    schedule = plan['schedule']
    if schedule != 'local':
        payload = payload | {'scheduled_time': resolve_schedule(schedule, config.get('at'), now or datetime.now(timezone.utc))}
    elif now is None and plan_campaign(api, config)['fingerprint'] != fingerprint:
        raise EmailError('发件账号验证期间当地发送计划已变化，请重新预览')
    if receipt is not None:
        try:
            save_submission(receipt, fingerprint)
        except FileExistsError:
            raise EmailError('同一交办已有提交记录，请先核对任务列表') from None
    try:
        task = api.request('POST', '/email/tasks', body=payload)
    except EmailError as exc:
        candidates = []
        try:
            rows = api.request('GET', '/email/tasks', query={'brand': payload['brand']})
            requested_at = datetime.fromisoformat(payload['scheduled_time'].replace('Z', '+00:00'))
            for row in checked_rows(rows, '任务'):
                if not all(row.get(field) == payload[field] for field in ('account_id', 'template_id', 'recipient_group_id')):
                    continue
                value = row.get('scheduled_time')
                if isinstance(value, str) and datetime.fromisoformat(value.replace('Z', '+00:00')) == requested_at:
                    candidates.append(row['id'])
        except (EmailError, KeyError, ValueError):
            pass
        hint = f'。同配置的候选任务 ID: {candidates}，请核对' if candidates else '。未能找到对应任务，请先对账'
        raise EmailError(f'{exc}{hint}') from None
    if not isinstance(task, dict) or type(task.get('id')) is not int:
        raise EmailError('创建请求已发出，服务端未返回任务 ID。先列表回读，避免重复提交')
    result = {'task': {key: task.get(key) for key in ('id', 'status', 'scheduled_time', 'account_id')},
              'verified': False, 'expected_count': plan['recipient_count']}
    if receipt is not None:
        try:
            save_submission(receipt, fingerprint, result)
        except OSError:
            result['receipt_error'] = '任务已返回 ID，本机回执保存失败，请先对账'
    try:
        progress = task_progress(api, task['id'], expected_recipients=plan['recipient_digest'])
        account_matches = task.get('account_id') == progress['account_id'] == payload['account_id']
        fixed = config.get('fixed_locale')
        locale_matches = fixed is None or progress['template_locale_counts'] == {fixed: plan['recipient_count']}
        result.update(progress=progress, account_matches=account_matches, locale_matches=locale_matches,
                      verified=account_matches and locale_matches and progress['recipients_match'])
    except EmailError as exc:
        result['readback_error'] = str(exc)
    if receipt is not None:
        try:
            save_submission(receipt, fingerprint, result)
        except OSError:
            result['receipt_error'] = '任务已返回 ID，本机回执保存失败，请先对账'
    return result


def run_operation(api, name, ids, body, query, *, apply, upload=None, download=None):
    method, route = OPERATIONS[name]
    id_count = max((int(value) + 1 for value in re.findall(r'\{([0-9]+)\}', route)), default=0)
    if len(ids) != id_count or any(type(value) is not int or value <= 0 for value in ids):
        raise EmailError('资源 ID 数量不匹配或 ID 无效，请查看 operations')
    if (method != 'GET' or name == 'oauth-status') and not apply:
        raise EmailError('此操作需要 --apply')
    if method == 'GET' and body is not None:
        raise EmailError('只读操作不接受 --body')
    if set(query) - QUERY_FIELDS.get(name, set()):
        raise EmailError('不支持的查询参数')
    if name in {'account-update', 'account-delete', 'oauth-refresh', 'oauth-disconnect'}:
        own_account(api, ids[0])
    if name == 'account-test':
        if not isinstance(body, dict) or type(body.get('account_id')) is not int or not body.get('recipient'):
            raise EmailError('测试邮件需要 account_id 和已授权的测试 recipient')
        check_sender(api, own_account(api, body['account_id']))
    if name == 'task-delete':
        own_task(api, ids[0])
    if name == 'message-cancel':
        _, messages = task_rows(api, ids[0])
        visible_row(messages, ids[1], '逐封任务')
    if id_count and route.startswith('templates/'):
        visible_row(api.request('GET', '/email/templates'), ids[0], '模板')
        if route.startswith('templates/versions/'):
            visible_row(api.request('GET', f'/email/templates/{ids[0]}/versions'), ids[1], '模板版本')
        if route.startswith('templates/translations/'):
            visible_row(api.request('GET', f'/email/templates/{ids[0]}/translations'), ids[1], '译文')
            if id_count == 3:
                versions = api.request('GET', f'/email/templates/translations/{ids[1]}/versions')
                visible_row(versions, ids[2], '译文版本')
        if name in {'attachment-download', 'attachment-delete', 'inline-image-delete'}:
            resource = 'inline-images' if name == 'inline-image-delete' else 'attachments'
            visible_row(api.request('GET', f'/email/templates/{ids[0]}/{resource}'), ids[1], resource)
    if id_count and route.startswith('recipient-groups/'):
        visible_row(api.request('GET', '/email/recipient-groups'), ids[0], '收件人组')
        if name == 'recipient-remove':
            visible_row(api.request('GET', f'/email/recipient-groups/{ids[0]}/recipients'), ids[1], '收件人')
    if name in {'template-version-create', 'template-version-restore', 'translation-version-create', 'translation-version-restore'}:
        body = (body or {}) | {'editor_id': api.identity['username']}
    if name in {'translation-create', 'translation-update'}:
        values = {'editor_id': api.identity['username']}
        if name == 'translation-create':
            values.update(source_id=ids[0], source_type='template')
        body = (body or {}) | values
    path = '/email/' + route.format(*ids)
    if name in {'attachment-upload', 'inline-image-upload'}:
        if not upload or (body and (name != 'attachment-upload' or set(body) != {'description'})):
            raise EmailError('附件或图片上传需要 --upload')
        file = Path(upload)
        if not re.fullmatch(r'[^"\x00-\x1f\x7f]+', file.name):
            raise EmailError('文件名包含不支持的字符')
        mime = mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
        if name == 'inline-image-upload' and not mime.startswith('image/'):
            raise EmailError('行内图片需要有效的图片文件类型')
        max_size = 5 if name == 'inline-image-upload' else 25
        if file.stat().st_size > max_size * 1024**2:
            raise EmailError(f'上传文件不得超过 {max_size} MB')
        boundary = os.urandom(24).hex()
        prefix = f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{file.name}"\r\nContent-Type: {mime}\r\n\r\n'.encode()
        data = prefix + file.read_bytes()
        if body:
            description = body['description']
            if not isinstance(description, str):
                raise EmailError('附件 description 必须是字符串')
            data += f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="description"\r\n\r\n{description}'.encode()
        return api.request(method, path, data=data + f'\r\n--{boundary}--\r\n'.encode(),
                           content_type=f'multipart/form-data; boundary={boundary}')
    if name == 'attachment-download':
        if not download:
            raise EmailError('附件下载需要 --download')
        content = api.request(method, path, raw=True)
        with Path(download).open('xb') as target:
            target.write(content)
        return {'file': download, 'bytes': len(content)}
    return api.request(method, path, query=query, body=body)


def read_json(path):
    data = json.load(sys.stdin) if path == '-' else json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise EmailError('输入必须是 JSON 对象')
    return data


CONTACT_FIELDS = {'email', 'name', 'locale', 'country_no', 'timezone', 'app', 'sid', 'factory', 'model',
                  'model_name', 'manufacturer_id', 'min_score', 'moment', 'registration_time', 'customer_id', 'user_sn'}


def read_recipient_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file, strict=True)
        columns = [field.strip().lower() for field in reader.fieldnames or []]
        if 'email' not in columns or len(set(columns)) != len(columns) or set(columns) - CONTACT_FIELDS:
            raise EmailError('CSV 必须包含 email，且列名需为不重复的收件人字段')
        reader.fieldnames = columns
        rows = []
        for row in reader:
            if None in row or any(value is None for value in row.values()) or not row['email'].strip():
                raise EmailError(f'CSV 第 {reader.line_num} 行的列数或邮箱无效')
            rows.append({name: value.strip() for name, value in row.items() if value.strip()})
    if not rows:
        raise EmailError('CSV 里没有收件人')
    return {'recipients': rows}


def operation_exit(name, result, ids=()):
    if name in {'account-test', 'translate-one'}:
        return 0 if isinstance(result, dict) and result.get('success') is True else 2
    if name == 'translate-batch':
        return 0 if isinstance(result, dict) and result and all(
            isinstance(item, dict) and item.get('success') is True for item in result.values()
        ) else 2
    if name == 'oauth-refresh':
        return 0 if oauth_ready(result, ids[0]) else 2
    return 0


def main():
    cli = argparse.ArgumentParser(description='CS Workspace 批量邮件和模板操作')
    sub = cli.add_subparsers(dest='command', required=True)
    sub.add_parser('whoami')
    sub.add_parser('operations')
    progress = sub.add_parser('progress')
    progress.add_argument('task_id', type=int)
    progress.add_argument('--csv')
    cancel = sub.add_parser('cancel-pending')
    cancel.add_argument('task_id', type=int)
    cancel.add_argument('--apply', required=True, action='store_true')
    sub.add_parser('plan').add_argument('config', help='JSON 文件或 -（stdin）')
    submit = sub.add_parser('submit')
    submit.add_argument('config', help='与 plan 相同的 JSON')
    submit.add_argument('--expect', required=True, help='plan 返回的 fingerprint')
    op = sub.add_parser('operation')
    op.add_argument('name', choices=OPERATIONS)
    op.add_argument('ids', nargs='*', type=int)
    source = op.add_mutually_exclusive_group()
    source.add_argument('--body', help='JSON 文件或 -（stdin）')
    source.add_argument('--csv', help='收件人 CSV，仅用于 recipients-add')
    op.add_argument('--query', action='append', default=[], metavar='KEY=VALUE')
    op.add_argument('--apply', action='store_true')
    op.add_argument('--upload')
    op.add_argument('--download')
    args = cli.parse_args()
    try:
        if args.command == 'operations':
            result = {key: f'{method} /api/v1/email/{route}' for key, (method, route) in OPERATIONS.items()}
        else:
            api = Client()
            if args.command == 'whoami':
                result = {key: api.identity[key] for key in ('id', 'username')}
            elif args.command in {'progress', 'cancel-pending'}:
                if args.task_id <= 0:
                    raise EmailError('任务 ID 必须是正整数')
                result = task_progress(api, args.task_id, csv_path=args.csv) if args.command == 'progress' else cancel_pending(api, args.task_id)
            elif args.command == 'plan':
                result = plan_campaign(api, read_json(args.config))
                result.pop('recipient_digest')
            elif args.command == 'submit':
                state = Path(os.environ.get('CS_WORKSPACE_EMAIL_STATE_DIR', Path.home() / '.local/state/cs-workspace/email'))
                result = submit_campaign(api, read_json(args.config), args.expect, state=state)
            else:
                pairs = [item.partition('=') for item in args.query]
                query = {key: value for key, _, value in pairs}
                if any(not key or not separator for key, separator, _ in pairs) or len(query) != len(pairs):
                    raise EmailError('--query 每项传入一个不重复的 KEY=VALUE')
                if args.csv and args.name != 'recipients-add':
                    raise EmailError('--csv 只能用于 recipients-add')
                body = read_json(args.body) if args.body else None
                if args.csv:
                    body = read_recipient_csv(args.csv)
                result = run_operation(api, args.name, args.ids, body, query, apply=args.apply,
                                       upload=args.upload, download=args.download)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.command == 'operation':
            return operation_exit(args.name, result, args.ids)
        if args.command == 'cancel-pending' and result['errors']:
            return 2
        return 2 if args.command == 'submit' and not result['verified'] else 0
    except (EmailError, OSError, ValueError, csv.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
