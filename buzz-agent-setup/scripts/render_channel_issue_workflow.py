#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Render the disabled daily discussion Workflow. No SaaS writes or grant decisions."""
import argparse
from pathlib import Path
import re

TEMPLATE = Path(__file__).resolve().parents[1] / 'references/workflows/channel-issue-progress.yaml'


def render(agent, *, issue_mode='update-existing'):
    if not isinstance(agent, str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', agent):
        raise ValueError('agent must be the exact verified registered name')
    if issue_mode not in ('update-existing', 'create-or-update'):
        raise ValueError('unknown issue mode')
    issue_action = '仅更新已有 Issue' if issue_mode == 'update-existing' else '按 owner 已明确授权的范围更新或创建 Issue'
    return TEMPLATE.read_text().replace('__AGENT_NAME__', agent).replace('__ISSUE_ACTION__', issue_action)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', required=True)
    parser.add_argument('--issue-mode', choices=['update-existing', 'create-or-update'], default='update-existing', help='creation requires existing owner authorization; this flag does not grant it')
    args = parser.parse_args()
    try:
        print(render(args.agent, issue_mode=args.issue_mode), end='')
    except ValueError as exc:
        parser.error(str(exc))
