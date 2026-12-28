#!/usr/bin/env python3
"""Count user-agent labels in Combined access logs without printing log fields."""
import argparse
import json
import re
import sys
from contextlib import nullcontext

# Read the final quoted field only from the expected log layout. Escaped quotes
# in earlier fields must never move a URL into the user-agent position.
QUOTED = rb'"(?:[^"\\\r\n]|\\.)*"'
LINE = re.compile(
    rb'\S+\s+\S+\s+\S+\s+\[[^\]\r\n]+\]\s+' + QUOTED
    + rb'\s+\d{3}\s+(?:\d+|-)\s+' + QUOTED + rb'\s+(' + QUOTED + rb')\s*'
)
RULES = (
    ('ai', re.compile(rb'\b(?:GPTBot|OAI-SearchBot|ChatGPT-User|ClaudeBot|Claude-User|Claude-SearchBot|PerplexityBot|Perplexity-User)\b', re.I)),
    ('search', re.compile(rb'\b(?:Googlebot(?:-Image|-News|-Video)?|bingbot|DuckDuckBot|Applebot|YandexBot)\b', re.I)),
    ('other', re.compile(rb'\b(?:curl|wget|python-requests|HeadlessChrome|Slackbot|facebookexternalhit|AhrefsBot|SemrushBot)\b', re.I)),
)


def summarize(lines):
    counts = dict.fromkeys(('ai', 'search', 'other', 'unknown', 'missing'), 0)
    skipped = 0
    for line in lines:
        match = LINE.fullmatch(line)
        if not match:
            skipped += 1
            continue
        agent = match.group(1)[1:-1].strip()
        if agent in (b'', b'-'):
            label = 'missing'
        else:
            label = next((name for name, rule in RULES if rule.search(agent)), 'unknown')
        counts[label] += 1
    total = sum(counts.values())
    tagged = counts['ai'] + counts['search'] + counts['other']
    return dict(parsed=total, skipped=skipped, **counts, recognized=tagged,
                recognized_percent=round(100 * tagged / total, 2) if total else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', nargs='?', default='-', help='Combined log file or - for stdin')
    parser.add_argument('--json', action='store_true', help='emit one JSON object')
    args = parser.parse_args()
    try:
        with (nullcontext(sys.stdin.buffer) if args.log == '-' else open(args.log, 'rb')) as stream:
            result = summarize(stream)
    except OSError:
        parser.exit(2, 'Unable to read input.\n')
    if args.json:
        print(json.dumps(result))
    else:
        for label, value in result.items():
            print(f"{label:21} {value if value is not None else 'n/a'}")
    return 0 if result['parsed'] else 1


if __name__ == '__main__':
    sys.exit(main())
