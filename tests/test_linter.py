import tempfile
import unittest
from pathlib import Path

from promptlint.linter import estimate_tokens, lint_text
from promptlint.store import recent_runs, record_run


class LintTextTest(unittest.TestCase):
    def test_clean_prompt(self):
        text = '''# Task

Write a summary.

## Input

A paragraph.
'''
        report = lint_text('prompt.md', text, max_tokens=50, max_line=80)
        self.assertEqual(report.issues, [])
        self.assertEqual(report.line_count, 7)

    def test_empty_section(self):
        text = '''# Task

## Input

A paragraph.
'''
        report = lint_text('prompt.md', text, max_tokens=50, max_line=80)
        codes = [issue.code for issue in report.issues]
        self.assertIn('empty-section', codes)

    def test_duplicate_heading(self):
        text = '''# Task

First.

# Task

Second.
'''
        report = lint_text('prompt.md', text, max_tokens=50, max_line=80)
        codes = [issue.code for issue in report.issues]
        self.assertIn('duplicate-heading', codes)

    def test_long_line(self):
        text = f'''# Task

{('word ' * 20).strip()}
'''
        report = lint_text('prompt.md', text, max_tokens=50, max_line=20)
        codes = [issue.code for issue in report.issues]
        self.assertIn('long-line', codes)

    def test_token_budget(self):
        text = '''# Task

one two three four five six seven
'''
        report = lint_text('prompt.md', text, max_tokens=3, max_line=80)
        codes = [issue.code for issue in report.issues]
        self.assertIn('token-budget', codes)

    def test_estimate_tokens(self):
        self.assertEqual(estimate_tokens('one  two\nthree'), 3)


class StoreTest(unittest.TestCase):
    def test_record_and_read_run(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / 'promptlint.sqlite'
            report = lint_text('prompt.md', '# Task\n', max_tokens=10, max_line=20)
            run_id = record_run(database, [report], 10, 20)
            self.assertGreater(run_id, 0)
            runs = recent_runs(database)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0][2], 1)
            self.assertGreaterEqual(runs[0][3], 1)


if __name__ == '__main__':
    unittest.main()
