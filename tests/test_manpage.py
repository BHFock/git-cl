#!/usr/bin/env python3
"""
test_manpage.py — Check that the man page matches the command-line help.

Covers:
    docs/man/git-cl.1        — generated from build_parser() in git-cl
    docs/man/generate.sh     — the script that generates it

What you'll learn:
    - The man page is generated from the same parser as 'git cl help',
      so the two cannot drift apart unnoticed.
    - After changing a help text, option or command, run
      docs/man/generate.sh and commit docs/man/git-cl.1.

The test regenerates the page into a temporary file and compares it with
the committed one. It ignores the header line with date and version, and
the 'usage:' lines, which argparse formats differently in different
Python versions; changed options still show up in the option sections. It
needs bash and argparse-manpage (or pipx, which runs it); it is skipped
where they are not found (for example on Windows).

Run:
    ./test_manpage.py
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_helpers import TestRepo

ROOT = Path(__file__).resolve().parent.parent
GENERATE = ROOT / "docs" / "man" / "generate.sh"
MANPAGE = ROOT / "docs" / "man" / "git-cl.1"


def can_generate() -> bool:
    if os.name == "nt" or shutil.which("bash") is None:
        return False
    return bool(shutil.which("pipx") or shutil.which("argparse-manpage"))


def body(text: str) -> list[str]:
    """
    The page without the lines that depend on more than the help texts:
    the .TH header (date and version) and the 'usage:' lines (Python
    version).
    """
    return [line for line in text.splitlines()
            if not line.startswith((".TH ", "usage: "))]


def run_tests(repo: TestRepo):

    if not can_generate():
        print("  SKIP: bash, or argparse-manpage and pipx, not found")
        return

    repo.section("Man page is up to date")

    repo.assert_true(MANPAGE.is_file(), "docs/man/git-cl.1 exists")

    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "git-cl.1"
        result = subprocess.run(["bash", str(GENERATE), str(fresh)],
                                capture_output=True, text=True)
        repo.assert_equal(0, result.returncode,
                          "generate.sh runs: " + result.stderr.strip())
        generated = fresh.read_text(encoding="utf-8") if fresh.exists() else ""

    committed = MANPAGE.read_text(encoding="utf-8")
    repo.assert_true(body(generated) == body(committed),
                     "docs/man/git-cl.1 matches the help; if not, run "
                     "docs/man/generate.sh and commit the result")

    repo.section("Man page content")

    for command in ("add", "remove", "move", "delete", "prune", "status",
                    "diff", "checkout", "stage", "unstage", "commit",
                    "stash", "unstash", "branch"):
        repo.assert_in(f"COMMAND \\fI\\,'git cl {command}'", committed,
                       f"section for 'git cl {command}'")
    for section in ("FILES", "EXIT STATUS", "SEE ALSO"):
        repo.assert_in(f".SH {section}", committed, f"{section} section")


if __name__ == "__main__":

    if "--help" in sys.argv:
        print("Usage: ./test_manpage.py\n")
        print("Checks that docs/man/git-cl.1 matches the command-line help.")
        sys.exit(0)

    with TestRepo() as repo:
        run_tests(repo)
