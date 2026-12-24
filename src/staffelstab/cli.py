import argparse
import sys
from pathlib import Path

from . import __version__
from .core import HandoffError, build, find_root, run_tests


def parser():
    p = argparse.ArgumentParser(
        prog="staffelstab",
        description="Create a handoff for the next AI coding assistant.",
    )
    p.add_argument("--goal", help="what you are building")
    p.add_argument("--next", dest="next_step", help="what the next assistant should do")
    p.add_argument("--note", action="append", default=[], help="extra fact or rule (repeatable)")
    p.add_argument("--test", metavar="COMMAND", help='test command to run, e.g. "pytest -q"')
    p.add_argument("--timeout", type=int, default=600, help="test time limit in seconds")
    p.add_argument("--since", metavar="REF", help="include changes since this commit or branch")
    p.add_argument("--no-diff", action="store_true", help="leave the code diff out")
    p.add_argument("--max-diff", type=int, default=12000, help="diff limit in characters")
    p.add_argument("-o", "--output", metavar="FILE", help="write to a file instead of the screen")
    p.add_argument("-C", "--repo", default=".", help="project folder (default: current)")
    p.add_argument("--version", action="version", version=__version__)
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        if not Path(a.repo).is_dir():
            raise HandoffError(f"folder not found: {a.repo}")
        root = find_root(a.repo)
        tests = run_tests(root, a.test, a.timeout) if a.test else None
        text, count = build(root, a.since, a.goal, a.next_step, a.note, tests,
                            not a.no_diff, a.max_diff)
        if a.output:
            Path(a.output).write_text(text, encoding="utf-8")
            print(f"Wrote {a.output}", file=sys.stderr)
        else:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            print(text, end="")
    except (HandoffError, OSError) as error:
        print(f"staffelstab: {error}", file=sys.stderr)
        return 1
    if count:
        print(f"Redacted {count} possible secret(s). Check the text before sharing.",
              file=sys.stderr)
    return 0
