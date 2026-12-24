# Staffelstab

Switch between Claude, Codex, Copilot and ChatGPT without explaining your project again.

*Staffelstab* is German for relay baton. One command turns the state of your git repository into a short Markdown handoff:
goal, next step, test result, changed files, recent commits and the diff.
Common passwords and API keys are redacted first.

- No dependencies, only Python 3.9+ and git
- Runs locally: no AI calls, no account, no telemetry
- Made for Windows, macOS and Linux (developed on Linux)

## Install

```
git clone https://github.com/u5560610257-svg/staffelstab.git
cd staffelstab
pip install .
```

## Use

Run it inside your project:

```
staffelstab --goal "Add a login page" --next "Fix the failing test" --test "pytest -q" -o HANDOFF.md
```

Then give `HANDOFF.md` to the next assistant. Without `-o`, the text is printed.

| Option | Meaning |
| --- | --- |
| `--goal`, `--next` | What you are building and what comes next |
| `--note` | Extra fact or rule, can be repeated |
| `--test` | Runs this command and reports the real result |
| `--since main` | Includes commits and changes since a branch or commit |
| `--no-diff` | Leaves the code out |
| `--max-diff` | Limits the diff length in characters (default 12000) |

If you do not pass `--test`, the handoff says that tests were not run.

## Safety

Redaction is best effort and **can miss secrets**. Read the handoff before you share it.
The contents of `.env`, `*.pem`, `*.key` and similar files are always left out of the diff.
New files that git does not track yet are listed by name only.
`--test` runs your command in a shell, so only pass commands you trust.

## Contribute

Issues and pull requests are welcome. New redaction patterns need a test.

```
pip install -e ".[dev]"
pytest
```

## License

MIT
