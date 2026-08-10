'''Command line interface for promptlint.'''

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
import sys

from .linter import Report, lint_paths
from .store import record_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='promptlint', description='Lint Markdown prompt files.')
    parser.add_argument('paths', nargs='+', help='Markdown files or glob patterns')
    parser.add_argument('--max-tokens', type=int, default=800, help='token budget per file')
    parser.add_argument('--max-line', type=int, default=120, help='maximum characters per line')
    parser.add_argument('--db', help='SQLite file for recording the run')
    parser.add_argument('--json', action='store_true', help='emit JSON instead of text')
    return parser


def expand_paths(patterns: list[str]) -> list[Path]:
    found: list[Path] = []
    for pattern in patterns:
        matches = [Path(item) for item in glob.glob(pattern)]
        if matches:
            found.extend(matches)
        else:
            found.append(Path(pattern))
    return sorted({path for path in found if path.is_file()})


def _text_output(reports: list[Report]) -> str:
    chunks: list[str] = []
    for report in reports:
        for issue in report.issues:
            chunks.append(f'{issue.path}:{issue.line}: {issue.code}: {issue.message}')
    if not chunks:
        return f'ok: {len(reports)} file(s) passed'
    return chr(10).join(chunks)


def _json_output(reports: list[Report]) -> str:
    payload = [
        {
            'path': report.path,
            'lines': report.line_count,
            'tokens': report.tokens,
            'issues': [
                {'line': issue.line, 'code': issue.code, 'message': issue.message}
                for issue in report.issues
            ],
        }
        for report in reports
    ]
    return json.dumps(payload, indent=2)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_tokens < 1 or args.max_line < 1:
        parser.error('--max-tokens and --max-line must be positive')
    paths = expand_paths(args.paths)
    if not paths:
        print('promptlint: no input files', file=sys.stderr)
        return 2
    try:
        reports = lint_paths(paths, args.max_tokens, args.max_line)
        if args.db:
            record_run(args.db, reports, args.max_tokens, args.max_line)
    except OSError as error:
        print(f'promptlint: {error}', file=sys.stderr)
        return 2
    output = _json_output(reports) if args.json else _text_output(reports)
    print(output)
    return 1 if any(report.issues for report in reports) else 0


if __name__ == '__main__':
    raise SystemExit(main())
