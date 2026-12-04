# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Prepare confirmed native approval requests; never grant GitLab membership."""

import argparse
import datetime
import json
import os
from pathlib import Path
import re
import stat
import uuid
from urllib.parse import unquote, urlsplit

def _configured_host():
    """Reuse the owner's bundled instance contract, without network discovery."""
    path = Path(__file__).resolve().parents[1] / 'references/auth-discovery.json'
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'r', encoding='utf-8') as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
                raise ValueError()
            roots = json.loads(source.read(65537))['instances']
        if not isinstance(roots, list) or len(roots) != 1 or not isinstance(roots[0], str):
            raise ValueError()
        u = urlsplit(roots[0])
        if u.scheme != 'https' or not u.hostname or u.username or u.password or u.port or u.path not in {'', '/'} or u.query or u.fragment:
            raise ValueError()
        return u.hostname
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError('GitLab owner 的实例契约缺失或有歧义，停止准备请求。') from None


HOST = _configured_host()
SEGMENT = re.compile(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*\Z')
ROUTES = {'blob', 'tree', 'merge_requests', 'issues', 'pipelines', 'jobs',
          'commit', 'commits', 'raw', 'releases', 'wikis', 'settings', 'archive'}
RESERVED = {'users', 'groups', 'dashboard', 'admin', 'explore', 'api', 'oauth', 'assets', '-'}


def build_message(command, request_id, **values):
    try:
        request_id = str(uuid.UUID(str(request_id)))
    except (ValueError, TypeError, AttributeError):
        raise ValueError('请求编号必须是有效 UUID。') from None
    if uuid.UUID(request_id).int == 0 or command not in {'request', 'status', 'withdraw'}:
        raise ValueError('请求类型或编号无效。')
    result = dict(version=1, command=command, request_id=request_id)
    if command != 'request':
        if values:
            raise ValueError('查询和撤回只接受请求编号。')
        return result
    required = {'target', 'purpose', 'role', 'expiry'}
    if not required <= values.keys() or values.keys() - required - {'today', 'pages_mapping'}:
        raise ValueError('申请字段不完整或包含额外权威字段。')
    repo = normalize_target(values['target'], values.get('pages_mapping'))
    purpose, role, expiry = values['purpose'], values['role'], values['expiry']
    if len(repo) > 512 or not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 2000:
        raise ValueError('仓库或用途无效。')
    if any(ord(c) < 32 and c not in '\n\t' for c in purpose) or type(role) is not int or role not in {10, 20, 30, 40}:
        raise ValueError('用途或申请角色无效。')
    if expiry != '长期':
        try:
            if not isinstance(expiry, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', expiry):
                raise ValueError()
            date = datetime.date.fromisoformat(expiry)
            today = values.get('today') or datetime.datetime.now(datetime.timezone.utc).date()
            if date <= today:
                raise ValueError()
        except (ValueError, TypeError):
            raise ValueError('期限须为长期或未来的 YYYY-MM-DD。') from None
    result.update(repository=repo, purpose=purpose.strip(), requested_role=role, requested_expiry=expiry)
    return result


def prepare_journal(path, **values):
    """Create a private immutable retry record. This record confers no authority."""
    path = Path(path)
    supplied_id = values.pop('request_id', None)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        message = build_message('request', supplied_id or str(uuid.uuid4()), **values)
        raw = (json.dumps(message, ensure_ascii=False, sort_keys=True) + '\n').encode()
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            return prepare_journal(path, request_id=supplied_id, **values)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        return message
    except OSError:
        raise ValueError('不能读取请求记录，请使用私有普通文件。') from None
    with os.fdopen(fd, 'r', encoding='utf-8') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid() or info.st_nlink != 1:
            raise ValueError('请求记录必须是本人持有的私有普通文件。')
        try:
            old = json.loads(stream.read(16385))
            old_id = old['request_id']
        except (ValueError, KeyError, TypeError):
            raise ValueError('请求记录不完整，先核实原申请，不重新生成编号。') from None
    if supplied_id is not None and str(supplied_id) != old_id:
        raise ValueError('请求记录已绑定其他编号。')
    message = build_message('request', old_id, **values)
    if old != message:
        raise ValueError('同一编号不能修改参数；先核实原申请，确认新申请后另建记录。')
    return message


def _repo(path):
    parts = path.strip('/').split('/')
    if parts[-1].endswith('.git'):
        parts[-1] = parts[-1][:-4]
    if len(parts) < 2 or parts[0] in RESERVED or any(
        not SEGMENT.fullmatch(x) or x == '-' or x.endswith('.') for x in parts
    ):
        raise ValueError('请填写完整且无歧义的 namespace/repo。')
    return '/'.join(parts)


def normalize_target(raw, pages_mapping=None):
    if not isinstance(raw, str) or len(raw) > 2048 or any(ord(c) < 32 or ord(c) == 127 for c in raw):
        raise ValueError('目标格式无效。')
    raw = raw.strip()
    if '\\' in raw or re.search(r'%2f|%5c|(?:^|/)(?:\.|%2e){1,2}(?:/|$|[?#])', raw, re.I):
        raise ValueError('请使用未混淆的原始仓库路径。')
    if re.fullmatch(r'[-A-Za-z0-9_.]+(?:/[-A-Za-z0-9_.]+)+', raw):
        return _repo(raw)
    if raw.startswith('git@') and ':' in raw:
        host, path = raw[4:].split(':', 1)
        raw = 'ssh://git@' + host + '/' + path
    try:
        u = urlsplit(raw)
        port = u.port
    except ValueError:
        raise ValueError('链接格式无效。') from None
    ssh = u.scheme == 'ssh'
    if u.scheme not in {'https', 'ssh'} or port or u.password or (u.username != 'git' if ssh else u.username is not None):
        raise ValueError('请使用标准 HTTPS 页面或 git SSH clone 链接，不含登录凭据。')
    if ssh and (u.query or u.fragment):
        raise ValueError('SSH clone 链接不能带额外参数。')
    if u.hostname != HOST:
        matches = []
        for prefix, repo in (pages_mapping or {}).items():
            p = urlsplit(prefix)
            if u.scheme == 'https' and (u.scheme, u.netloc) == (p.scheme, p.netloc) and (
                u.path == p.path.rstrip('/') or u.path.startswith(p.path.rstrip('/') + '/')
            ):
                matches.append((len(p.path.rstrip('/')), _repo(repo)))
        if not matches:
            raise ValueError('Pages 或外部链接没有已核验映射，请补充 GitLab repo。')
        longest = max(x[0] for x in matches)
        repos = {x[1] for x in matches if x[0] == longest}
        if len(repos) != 1:
            raise ValueError('Pages 映射有歧义，请补充 repo。')
        return repos.pop()
    parts = u.path.strip('/').split('/')
    if '-' in parts:
        at = parts.index('-')
        if len(parts) <= at + 1 or parts[at + 1] not in ROUTES:
            raise ValueError('无法确认此页面所属仓库，请提供仓库首页链接。')
        parts = parts[:at]
    elif any(x in ROUTES for x in parts[2:]):
        raise ValueError('旧式深链接有歧义，请提供仓库首页链接。')
    return _repo('/'.join(unquote(x) for x in parts))


def main():
    parser = argparse.ArgumentParser(description='规范化目标或准备私有请求记录；不发送消息、不授予权限。')
    sub = parser.add_subparsers(dest='command', required=True)
    norm = sub.add_parser('normalize')
    norm.add_argument('--target', required=True)
    prepare = sub.add_parser('prepare')
    prepare.add_argument('--target', required=True)
    prepare.add_argument('--purpose', required=True)
    prepare.add_argument('--role', required=True, type=int, choices=[10, 20, 30, 40])
    prepare.add_argument('--expiry', required=True)
    prepare.add_argument('--journal', required=True)
    prepare.add_argument('--request-id')
    for command in ['status', 'withdraw']:
        sub.add_parser(command).add_argument('--request-id', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'normalize':
            result = {'repository': normalize_target(args.target)}
        elif args.command == 'prepare':
            result = prepare_journal(args.journal, request_id=args.request_id, target=args.target,
                                     purpose=args.purpose, role=args.role, expiry=args.expiry)
        else:
            result = build_message(args.command, args.request_id)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps(result, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
