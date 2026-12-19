# promptlint-cli

promptlint-cli checks Markdown prompt files for empty sections, duplicate headings, oversized lines, and token budgets. It keeps a local SQLite record when you pass `--db`, so repeated prompt edits are easy to compare.

## Quick start

Run the linter against a prompt directory:

```sh
python -m promptlint.cli prompts/*.md --max-tokens 800 --db .promptlint.sqlite
```

A clean run prints:

```text
ok: 3 file(s) passed
```

A failing run lists one line per issue:

```text
prompts/review.md:0: token-budget: 914 tokens exceeds 800
prompts/review.md:7: duplicate-heading: heading 'Context' repeats line 3
prompts/review.md:12: empty-section: section 'Output' has no content
prompts/review.md:19: long-line: line has 143 characters; limit is 120
```

The command exits with `0` when every file passes, `1` when lint issues are found, and `2` for usage or file errors.

## What it checks

- `empty-section`: a heading has no non-empty content before the next heading.
- `duplicate-heading`: two headings normalize to the same text, ignoring case and extra spacing.
- `long-line`: a source line is longer than `--max-line` characters.
- `token-budget`: whitespace-separated tokens exceed `--max-tokens`.

Token counts are deliberately approximate. They are a fast guardrail, not a model-specific tokenizer.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `--max-tokens` | `800` | Token budget per file. |
| `--max-line` | `120` | Maximum characters in a line. |
| `--db` | unset | SQLite file used to record the run. |
| `--json` | off | Emit machine-readable JSON. |

Paths may be literal files or glob patterns. Missing files are ignored only when a glob expands to nothing; literal missing paths are treated as file errors.

## Output

Text output is line-oriented and easy to pipe into an editor quickfix list:

```text
prompts/plan.md:4: long-line: line has 131 characters; limit is 120
```

JSON mode returns an array of file objects. Each object reports the path, line count, token count, and a list of issue records with line, code, and message fields. Both text and JSON output use the same exit codes.

## Store

`--db` creates two tables: `runs` stores the budget and issue count for each invocation, and `issues` stores the individual findings. The store is plain SQLite and can be queried with any SQLite client.

## Development and tests

```sh
python -m unittest discover -s tests
```

The implementation uses only the Python standard library. The package is small: `linter.py` holds the rules, `cli.py` handles arguments and output, and `store.py` records runs.

Source: https://github.com/olohit/promptlint-cli
