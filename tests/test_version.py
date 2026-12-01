#!/usr/bin/env python3
"""
test_version.py — Check that the version is recorded consistently.

Covers:
    setup.cfg, git-cl, CITATION.cff, docs/man/git-cl.1
    tools/set-version.sh     — the script that sets the version

What you'll learn:
    - The version is set in four files by tools/set-version.sh and must
      match in all of them.
    - The current version must not appear in any other tracked file, so
      that no copy goes out of date with the next release. Documentation
      shows how to find the version instead, or names a past release.
    - date-released in CITATION.cff must not lie in the future, which
      catches a wrong clock on the machine that set the version.

Run:
    ./test_version.py
"""

import datetime
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_helpers import TestRepo

ROOT = Path(__file__).resolve().parent.parent

# The files that record the version; tools/set-version.sh sets them all.
VERSION_FILES = ("setup.cfg", "git-cl", "CITATION.cff", "docs/man/git-cl.1")


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def find(pattern: str, name: str) -> str:
    match = re.search(pattern, read(name), re.MULTILINE)
    return match.group(1) if match else ""


def tracked_files() -> list[str]:
    result = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT,
                            capture_output=True, text=True, check=True)
    return [name for name in result.stdout.split("\0") if name]


def run_tests(repo: TestRepo):

    repo.section("Version matches in all files")

    version = find(r'^__version__ = "([^"]*)"$', "git-cl")
    repo.assert_true(re.fullmatch(r"\d+\.\d+\.\d+", version) is not None,
                     f"git-cl has a version X.Y.Z ('{version}')")

    found = {
        "setup.cfg": find(r"^version = (\S+)$", "setup.cfg"),
        "CITATION.cff": find(r'^version: "([^"]*)"$', "CITATION.cff"),
        "docs/man/git-cl.1": find(r'^\.TH .*"git\\-cl ([^"]*)"',
                                  "docs/man/git-cl.1"),
    }
    for name, value in found.items():
        repo.assert_equal(version, value,
                          f"{name} has version {version}; if not, run "
                          "tools/set-version.sh")

    repo.section("Release date")

    released = find(r'^date-released: "([^"]*)"$', "CITATION.cff")
    try:
        released_date = datetime.date.fromisoformat(released)
    except ValueError:
        released_date = None
    repo.assert_true(released_date is not None,
                     f"CITATION.cff has a date-released ('{released}')")
    if released_date is not None:
        # One day of slack for time zones ahead of UTC.
        latest = (datetime.datetime.now(datetime.timezone.utc).date()
                  + datetime.timedelta(days=1))
        repo.assert_true(released_date <= latest,
                         f"date-released {released} is not in the future; "
                         "if it is, the clock was wrong when the version "
                         "was set")

    repo.section("Version appears nowhere else")

    # Not part of a longer version number; a leading v still counts.
    pattern = re.compile(r"(?<![\d.])" + re.escape(version) + r"(?!\.?\d)")
    others = []
    for name in tracked_files():
        if name in VERSION_FILES:
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # binary files such as images
        for number, line in enumerate(text.splitlines(), 1):
            if pattern.search(line):
                others.append(f"{name}:{number}")
    repo.assert_equal([], others,
                      f"version {version} only in {', '.join(VERSION_FILES)}; "
                      "elsewhere it goes out of date with the next release")


if __name__ == "__main__":

    if "--help" in sys.argv:
        print("Usage: ./test_version.py\n")
        print("Checks that the version is recorded consistently.")
        sys.exit(0)

    with TestRepo() as repo:
        run_tests(repo)
