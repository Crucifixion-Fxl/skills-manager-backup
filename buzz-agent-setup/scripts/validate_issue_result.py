#!/usr/bin/env python3
"""Check a human-facing Issue result before sending; never send or echo its text."""
import argparse
import json
import re
import sys


MARKERS = {
    'meeting': '[minutes-issue-result:v1]',
    'discussion': '[channel-issue-result:v1]',
}
INTERNAL = re.compile(
    r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
    r'|[0-9a-f]{64}'
    r'|\[\s*(?:batch|channel|window)\s*[:=]', re.IGNORECASE,
)


def validate(text, mode):
    marker = MARKERS[mode]
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    errors = []
    if not lines or lines[-1] != marker or sum(text.count(m) for m in MARKERS.values()) != 1:
        errors.append('marker_must_be_last_line')
    if not text.replace(marker, '').strip():
        errors.append('human_body_required')
    if len(lines) > 6 or len(text) > 1000:
        errors.append('result_too_long')
    if INTERNAL.search(text):
        errors.append('internal_identifier')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', required=True, choices=MARKERS)
    args = parser.parse_args()
    text = sys.stdin.read(1001)
    errors = validate(text, args.mode)
    print(json.dumps({'result': 'FAIL' if errors else 'PASS', 'errors': errors}))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
