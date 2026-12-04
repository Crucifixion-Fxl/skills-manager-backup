#!/usr/bin/env python3
"""Render a disabled URL-triggered Workflow; no SaaS access or permission decisions."""
import argparse
import json
from pathlib import Path
import re

TEMPLATE = Path(__file__).resolve().parents[1] / 'references/workflows/minutes-issue-wake.yaml'


def render(agent, minute_hosts, *, issue_mode='update-existing'):
    if not isinstance(agent, str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', agent):
        raise ValueError('agent must be the verified registered name')
    if not minute_hosts or any(not isinstance(h, str) or not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)*\.feishu\.cn', h) for h in minute_hosts):
        raise ValueError('explicit tenant minute hosts required')
    if issue_mode not in ('update-existing', 'create-or-update'):
        raise ValueError('unknown issue mode')
    issue_action = '仅更新已有 Issue' if issue_mode == 'update-existing' else '按 owner 已明确授权的范围更新或创建 Issue'
    prefixes = [f'https://{h}/minutes/' for h in sorted(set(minute_hosts))]
    links = ' || '.join(f'str_contains(trigger_text, {json.dumps(p)})' for p in prefixes)
    # URL presence is only a candidate selector. The worker validates the exact
    # source identity and parsed URL; a body marker or sender name grants nothing.
    expression = f'({links})'
    return (TEMPLATE.read_text()
            .replace('__FILTER_JSON_STRING__', json.dumps(expression, ensure_ascii=False))
            .replace('__AGENT_NAME__', agent)
            .replace('__ISSUE_ACTION__', issue_action))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', required=True)
    parser.add_argument('--minutes-host', action='append', required=True)
    parser.add_argument('--issue-mode', choices=['update-existing', 'create-or-update'], default='update-existing',
                        help='creation requires existing owner authorization; this flag does not grant it')
    args = parser.parse_args()
    try:
        print(render(args.agent, args.minutes_host, issue_mode=args.issue_mode), end='')
    except ValueError as exc:
        parser.error(str(exc))
