#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Hand an open Issue to a named person for a decision (status::awaiting-decision), in one step.

Does the three things references/status-workflow.md asks for, then reads them back:
  1. posts the decision comment (question, options with costs, recommendation, what happens next),
     once: a stable marker makes a rerun reuse it instead of posting again;
  2. replaces the open status::* label (and flag/blocked) with status::awaiting-decision;
  3. assigns the Issue to the decider.

It never creates labels (label-system.md governs that) and never closes or reopens anything.
Only fixed error codes are printed; CLI stderr and response bodies are not.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

# Reuse the platform-owner host, URL policy and glab client; do not introduce another auth profile.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from acceptance import Client, Error, positive, require  # noqa: E402
from check_artifact_binding import parse_issue_url  # noqa: E402

SCHEMA = 'addx.decision-request/v1'
AWAITING = 'status::awaiting-decision'
BLOCKED_FLAG = 'flag/blocked'
USERNAME = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,254}')
STATUS = re.compile(r'status::[a-z][a-z-]{0,40}')
OPTION = re.compile(r'([A-Z])=(.+)', re.DOTALL)


def clean(value, limit, code):
    """One piece of the comment: non-empty, bounded, no control characters except newlines and tabs."""
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit
            and not any(ord(c) < 32 and c not in '\n\t' for c in value), code)
    return value.strip()


def is_bot(user):
    name = str(user.get('username') or '')
    return bool(user.get('bot')) or name.endswith('-bot') or re.search(r'(^|_)bot(_|\d|$)', name) is not None


def parse_options(values, recommend):
    require(isinstance(values, list) and 2 <= len(values) <= 6, 'OPTIONS_REQUIRE_TWO_TO_SIX')
    options = []
    for raw in values:
        match = OPTION.fullmatch(raw or '')
        require(match is not None, 'INVALID_OPTION')
        options.append((match[1], clean(match[2], 500, 'INVALID_OPTION')))
    keys = [key for key, _ in options]
    require(len(set(keys)) == len(keys), 'DUPLICATE_OPTION')
    require(recommend in keys, 'RECOMMENDATION_NOT_AN_OPTION')
    return options


def request_key(repo, iid, question, options, recommend):
    value = json.dumps([repo, iid, question, options, recommend], ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def comment_body(marker, decider, question, options, recommend, reason, resume, return_to):
    lines = [marker, f'**需要你决定：** {question}', '']
    lines += [f'- **{key}：** {text}' for key, text in options]
    lines += ['', f'**我的建议：** {recommend}，因为{reason}',
              f'**决定后：** 回复选哪个（或给出别的做法），把事项改回 `{resume}` 并指派回给 @{return_to}。',
              '', f'@{decider}']
    return '\n'.join(lines)


def plan_labels(labels):
    """Labels to remove so that status::awaiting-decision is the only status and the item is not flagged."""
    return sorted(label for label in labels if isinstance(label, str)
                  and ((label.startswith('status::') and label != AWAITING) or label == BLOCKED_FLAG))


def run(client, args):
    repo, iid = parse_issue_url(args.issue)
    project = quote(repo, safe='')
    path = f'projects/{project}/issues/{iid}'
    question = clean(args.question, 300, 'INVALID_QUESTION')
    reason = clean(args.reason, 500, 'INVALID_REASON')
    options = parse_options(args.option, args.recommend)
    resume = args.resume_status
    require(STATUS.fullmatch(resume or '') is not None and resume != AWAITING, 'INVALID_RESUME_STATUS')
    require(USERNAME.fullmatch(args.decider or '') is not None, 'INVALID_DECIDER')

    actor = client.get('user')
    require(isinstance(actor, dict) and positive(actor.get('id')), 'ACTOR_UNVERIFIED')
    return_to = args.return_to or actor.get('username') or ''
    require(USERNAME.fullmatch(return_to) is not None, 'INVALID_RETURN_TO')

    issue = client.get(path)
    require(isinstance(issue, dict) and parse_issue_url(issue.get('web_url')) == (repo, iid), 'RESPONSE_IDENTITY_MISMATCH')
    require(issue.get('state') == 'opened', 'ISSUE_NOT_OPENED')
    require(positive(issue.get('project_id')), 'RESPONSE_IDENTITY_MISMATCH')

    found = client.get(f'users?username={quote(args.decider, safe="")}')
    decider = next((user for user in found if isinstance(user, dict) and user.get('username') == args.decider), None) \
        if isinstance(found, list) else None
    require(decider is not None and positive(decider.get('id')), 'DECIDER_NOT_FOUND')
    require(decider.get('state') == 'active', 'DECIDER_NOT_ACTIVE')
    require(not is_bot(decider), 'DECIDER_IS_BOT')
    try:
        member = client.get(f"projects/{issue['project_id']}/members/all/{decider['id']}")
    except Error:
        member = None   # 404: not a member of the project or its groups
    require(isinstance(member, dict) and (member.get('access_level') or 0) >= 20, 'DECIDER_CANNOT_SEE_ISSUE')

    found = client.get(f"projects/{issue['project_id']}/labels?search={quote(AWAITING, safe='')}"
                       '&include_ancestor_groups=true&per_page=100')
    require(isinstance(found, list) and any(isinstance(label, dict) and label.get('name') == AWAITING for label in found),
            'AWAITING_LABEL_MISSING')

    key = request_key(repo, iid, question, options, args.recommend)
    marker = f'<!-- {SCHEMA} key={key} -->'
    body = comment_body(marker, decider['username'], question, options, args.recommend, reason, resume, return_to)
    remove = plan_labels(issue.get('labels') or [])
    plan = {'issue': args.issue, 'decider': decider['username'], 'return_to': return_to,
            'add_label': AWAITING, 'remove_labels': remove, 'comment_key': key}
    if args.dry_run:
        return {'verdict': 'DRY_RUN', 'plan': plan, 'comment': body, 'errors': []}

    notes_path = path + '/notes'
    marked = [note for note in client.pages(notes_path) if marker in str(note.get('body') or '').splitlines()]
    require(len(marked) <= 1, 'DUPLICATE_DECISION_COMMENT')
    if marked:
        note = marked[0]
        require((note.get('author') or {}).get('id') == actor['id'] and note.get('body') == body,
                'DECISION_COMMENT_CONFLICT')
    else:
        note = client.request(notes_path, 'POST', {'body': body})
        require(isinstance(note, dict) and positive(note.get('id')), 'WRITE_OUTCOME_UNKNOWN')

    update = {'add_labels': AWAITING, 'assignee_ids': [decider['id']]}
    if remove:
        update['remove_labels'] = ','.join(remove)
    client.request(path, 'PUT', update)

    after = client.request(path)
    labels = after.get('labels') or []
    require(AWAITING in labels and not plan_labels(labels), 'LABEL_READBACK_MISMATCH')
    require([person.get('id') for person in after.get('assignees') or []] == [decider['id']], 'ASSIGNEE_READBACK_MISMATCH')
    visible = [n for n in client.pages(notes_path) if marker in str(n.get('body') or '').splitlines()]
    require(len(visible) == 1 and visible[0].get('id') == note['id'] and visible[0].get('body') == body,
            'COMMENT_READBACK_MISMATCH')
    return {'verdict': 'DONE', 'plan': plan, 'note_id': note['id'], 'reused_comment': bool(marked), 'errors': []}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--issue', required=True, help='Issue URL on the platform-owner GitLab host')
    parser.add_argument('--decider', required=True, help='username of the person who decides (not a bot)')
    parser.add_argument('--question', required=True, help='one sentence: what needs deciding')
    parser.add_argument('--option', action='append', required=True, metavar='A=做法，代价',
                        help='an option and its cost; repeat for each (2 to 6, keys A-Z)')
    parser.add_argument('--recommend', required=True, help='key of the recommended option')
    parser.add_argument('--reason', required=True, help='why that option')
    parser.add_argument('--return-to', help='username to assign back after the decision (default: you)')
    parser.add_argument('--resume-status', default='status::in-progress', help='status after the decision')
    parser.add_argument('--dry-run', action='store_true', help='read and validate only; print the plan and comment')
    parser.add_argument('--glab', default='glab')
    args = parser.parse_args(argv)
    try:
        result = run(Client(args.glab), args)
        code = 0
    except Error as error:
        result, code = {'verdict': 'BLOCKED', 'errors': [str(error)]}, 1
    except ValueError:
        result, code = {'verdict': 'BLOCKED', 'errors': ['UNTRUSTED_ISSUE_URL']}, 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
