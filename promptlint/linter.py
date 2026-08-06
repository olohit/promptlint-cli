'''Markdown prompt linting rules.'''

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Issue:
    path: str
    line: int
    code: str
    message: str


@dataclass
class Report:
    path: str
    line_count: int
    tokens: int
    issues: list[Issue] = field(default_factory=list)


def estimate_tokens(text: str) -> int:
    return len(text.split())


def _headings(lines: list[str]) -> list[tuple[int, str, str]]:
    headings: list[tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        if not line.startswith('#'):
            continue
        stripped = line.lstrip('#')
        level = len(line) - len(stripped)
        if level < 1 or level > 6 or not stripped.startswith(' '):
            continue
        title = stripped.strip()
        if title:
            headings.append((index, '#' * level, title))
    return headings


def lint_text(path: str, text: str, max_tokens: int = 800, max_line: int = 120) -> Report:
    lines = text.splitlines()
    report = Report(path=path, line_count=len(lines), tokens=estimate_tokens(text))
    if report.tokens > max_tokens:
        report.issues.append(Issue(path, 0, 'token-budget', f'{report.tokens} tokens exceeds {max_tokens}'))
    for number, line in enumerate(lines, start=1):
        if len(line) > max_line:
            report.issues.append(Issue(path, number, 'long-line', f'line has {len(line)} characters; limit is {max_line}'))
    headings = _headings(lines)
    seen: dict[str, int] = {}
    for position, (index, marks, title) in enumerate(headings):
        key = ' '.join(title.lower().split())
        if key in seen:
            report.issues.append(Issue(path, index + 1, 'duplicate-heading', f'heading {title!r} repeats line {seen[key]}'))
        else:
            seen[key] = index + 1
        end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        body = lines[index + 1:end]
        if not any(part.strip() for part in body):
            report.issues.append(Issue(path, index + 1, 'empty-section', f'section {title!r} has no content'))
    return report


def lint_paths(paths: Iterable[Path], max_tokens: int = 800, max_line: int = 120) -> list[Report]:
    reports: list[Report] = []
    for path in paths:
        text = path.read_text(encoding='utf-8')
        reports.append(lint_text(str(path), text, max_tokens, max_line))
    return reports
