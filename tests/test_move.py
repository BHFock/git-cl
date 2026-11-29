#!/usr/bin/env python3
"""
test_move.py — Test renaming changelists and merging them into another.

Covers:
    git cl move <old> <new>          — rename when <new> does not exist
    git cl move <old> <existing>     — merge all files into <existing>
    git cl mv                        — alias for move
    Changelists as review stages     — move a whole stage forward
    Errors: unknown, stashed, same name, invalid name

What you'll learn:
    - Moving to a new name renames the changelist and keeps its place
    - Moving to an existing changelist merges the files into it and
      deletes the source
    - Files, the staging area and Git history are never touched
    - Stashed changelists cannot be moved, and no changelist can be
      moved onto the name of a stashed one

Run:
    ./test_move.py

Export as shell walkthrough:
    ./test_move.py --export > walkthrough_move.sh
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_helpers import TestRepo


def run_tests(repo: TestRepo):

    # =================================================================
    # Prepare: four modified files
    # =================================================================

    repo.section("Setup: create files and changelists")

    for name in ("a.txt", "b.txt", "c.txt", "d.txt"):
        repo.write_file(name, "original")
    repo.run("git add a.txt b.txt c.txt d.txt", check=True)
    repo.run(["git", "commit", "--quiet", "-m", "Add files"], check=True)
    for name in ("a.txt", "b.txt", "c.txt", "d.txt"):
        repo.write_file(name, "modified")

    repo.run("git cl add first a.txt")
    repo.run("git cl add tests_pass b.txt c.txt")
    repo.run("git cl add last d.txt")

    # =================================================================
    # Test: Rename a changelist
    # =================================================================

    repo.section("Rename a changelist")

    output = repo.run("git cl move tests_pass reference_ok")
    repo.assert_exit_code(0, "git cl move should succeed")
    repo.assert_in("Renamed changelist 'tests_pass' to 'reference_ok'",
                   output, "rename is reported")

    cl = repo.load_cl_json()
    repo.assert_true("tests_pass" not in cl, "old name is gone")
    repo.assert_equal(["b.txt", "c.txt"], cl.get("reference_ok"),
                      "files keep their order under the new name")
    repo.assert_equal(["first", "reference_ok", "last"], list(cl),
                      "renamed changelist keeps its place")

    # Files are not touched
    repo.assert_equal("modified", repo.read_file("b.txt").strip(),
                      "file content unchanged")
    repo.assert_equal([], repo.get_staged_files(), "nothing staged")

    # =================================================================
    # Test: Merge into an existing changelist
    # =================================================================

    repo.section("Merge into an existing changelist")

    output = repo.run("git cl move reference_ok last")
    repo.assert_exit_code(0, "merging into an existing changelist succeeds")
    repo.assert_in("Merged changelist 'reference_ok' into 'last'", output,
                   "merge is reported")
    repo.assert_in("b.txt c.txt", output, "merged files are listed")

    cl = repo.load_cl_json()
    repo.assert_true("reference_ok" not in cl, "source changelist deleted")
    repo.assert_equal(["d.txt", "b.txt", "c.txt"], cl.get("last"),
                      "files appended to the target")

    output = repo.run("git cl st")
    repo.assert_in("last:", output, "target visible in status")
    repo.assert_not_in("reference_ok:", output, "source gone from status")

    # =================================================================
    # Test: Review stages — move a whole stage forward
    # =================================================================

    repo.section("Review stages: move a whole stage forward")

    repo.run("git cl delete --all")
    repo.run("git cl add tests_pass a.txt b.txt")
    repo.run("git cl add reviewed c.txt")

    output = repo.run("git cl mv tests_pass reviewed")
    repo.assert_exit_code(0, "'mv' alias works")

    cl = repo.load_cl_json()
    repo.assert_equal({"reviewed": ["c.txt", "a.txt", "b.txt"]}, cl,
                      "whole stage moved on")

    # =================================================================
    # Test: Errors leave everything unchanged
    # =================================================================

    repo.section("Unknown changelist")

    before = repo.load_cl_json()
    repo.run("git cl move no-such-list other")
    repo.assert_exit_code(1, "moving an unknown changelist fails")
    repo.assert_in("'no-such-list' not found", repo.last_stderr,
                   "error names the changelist")

    repo.section("Same source and target")

    repo.run("git cl move reviewed reviewed")
    repo.assert_exit_code(1, "moving onto itself fails")
    repo.assert_in("both 'reviewed'", repo.last_stderr,
                   "error explains the problem")

    repo.section("Invalid target name")

    repo.run("git cl move reviewed HEAD")
    repo.assert_exit_code(1, "invalid target name fails")
    repo.assert_in("Invalid changelist name", repo.last_stderr,
                   "error explains the name rules")

    repo.assert_equal(before, repo.load_cl_json(),
                      "failed moves change nothing")

    # =================================================================
    # Test: Stashed changelists
    # =================================================================

    repo.section("Stashed changelists")

    repo.run("git cl add parked d.txt")
    repo.run("git cl stash parked", check=True)

    repo.run("git cl move parked other")
    repo.assert_exit_code(1, "a stashed changelist cannot be moved")
    repo.assert_in("is stashed", repo.last_stderr, "error says why")
    repo.assert_in("git cl unstash parked", repo.last_stderr,
                   "error suggests unstash")

    repo.run("git cl move reviewed parked")
    repo.assert_exit_code(1, "cannot move onto a stashed changelist")
    repo.assert_in("'parked' is stashed", repo.last_stderr,
                   "error names the stashed changelist")

    cl = repo.load_cl_json()
    repo.assert_true("reviewed" in cl and "parked" not in cl,
                     "changelists unchanged after refused moves")
    repo.assert_true("parked" in repo.load_stash_json(),
                     "stash record unchanged")


if __name__ == "__main__":

    if "--help" in sys.argv:
        print("Usage: ./test_move.py [--export]\n")
        print("Options:")
        print("  --export   Print a shell walkthrough instead of test output.")
        print("  --help     Show this message.")
        sys.exit(0)

    export_mode = "--export" in sys.argv

    with TestRepo(quiet=export_mode) as repo:
        run_tests(repo)
        if export_mode:
            print(repo.export_shell("git-cl walkthrough: move"))
