#!/usr/bin/env python3
"""
test_status_path.py — Test 'git cl status --path'.

Covers:
    Filter by directory        — only files in that directory, assigned or not
    Directory boundaries       — src/foo does not include src/foobar
    Filter by file             — a single file
    Several paths              — --path can be given more than once
    Relative to the current directory — '.' in a subdirectory, '../docs'
    With changelist names      — both filters apply; No Changelist only
                                 with --include-no-cl
    Stashed changelists        — shown last, and hidden with --path
    Nothing to show            — a message instead of empty output
    Merge conflicts            — still reported outside the path
    Paths after '--'           — read as changelist names, with a hint
    Path outside the repository — error, exit code 1

What you'll learn:
    - 'git cl st --path src/foo' shows which changed files in src/foo are
      in which changelist, and which are in none yet
    - The filter only changes what is shown; changelists stay as they are
    - Paths are plain paths relative to the current directory, not patterns

Run:
    ./test_status_path.py

Export as shell walkthrough:
    ./test_status_path.py --export > walkthrough_status_path.sh
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_helpers import TestRepo


def run_tests(repo: TestRepo):

    # =================================================================
    # Prepare: files in neighbouring directories, some in changelists
    # =================================================================

    repo.section("Setup: changed files in several directories")

    repo.mkdir("src")
    repo.mkdir("src/foo")
    repo.mkdir("src/foobar")
    repo.mkdir("docs")
    files = ["src/foo/a.py", "src/foo/b.py", "src/foobar/c.py",
             "docs/guide.md", "top.txt"]
    for name in files:
        repo.write_file(name, "first\n")
    repo.run(["git", "add"] + files)
    repo.run(["git", "commit", "--quiet", "-m", "Add files"])
    for name in files:
        repo.write_file(name, "second\n")
    repo.write_file("src/foo/new.py", "new\n")

    repo.run("git cl add feature src/foo/a.py docs/guide.md")
    repo.run("git cl add other src/foobar/c.py")
    repo.run("git cl add later top.txt")
    repo.run("git cl stash later")
    repo.assert_exit_code(0, "changelist 'later' is stashed")

    # =================================================================
    # Test: Filter by directory
    # =================================================================

    repo.section("Filter by directory")

    output = repo.run("git cl st --path src/foo")
    repo.assert_exit_code(0, "status --path succeeds")
    repo.assert_in("feature:", output, "changelist with a file in src/foo")
    repo.assert_in("src/foo/a.py", output, "assigned file in src/foo shown")
    repo.assert_in("No Changelist:", output,
                   "files in no changelist are shown with --path alone")
    repo.assert_in("src/foo/b.py", output, "unassigned file shown")
    repo.assert_in("src/foo/new.py", output, "untracked file shown")
    repo.assert_not_in("docs/guide.md", output,
                       "file of the same changelist outside the path hidden")
    repo.assert_not_in("top.txt", output, "file outside the path hidden")

    # =================================================================
    # Test: Directory boundaries
    # =================================================================

    repo.section("Directory boundaries: src/foo does not include src/foobar")

    repo.assert_not_in("src/foobar/c.py", output,
                       "src/foobar is not part of src/foo")
    repo.assert_not_in("other:", output,
                       "changelist without files in the path hidden")

    output = repo.run("git cl st --path src/fo")
    repo.assert_in("No files to show in 'src/fo'.", output,
                   "a partial directory name matches nothing")

    # =================================================================
    # Test: Filter by file, several paths
    # =================================================================

    repo.section("Filter by file and by several paths")

    output = repo.run("git cl st --path src/foo/a.py")
    repo.assert_in("src/foo/a.py", output, "the file itself is shown")
    repo.assert_not_in("src/foo/b.py", output, "other files hidden")

    output = repo.run("git cl st --path src/foo --path docs")
    repo.assert_in("src/foo/a.py", output, "file from the first path")
    repo.assert_in("docs/guide.md", output, "file from the second path")
    repo.assert_not_in("src/foobar/c.py", output, "other files hidden")

    # =================================================================
    # Test: Paths relative to the current directory
    # =================================================================

    repo.section("Paths relative to the current directory")

    output = repo.run_in("src/foo", "git cl st --path .")
    repo.assert_exit_code(0, "--path . in a subdirectory succeeds")
    repo.assert_in("a.py", output, "file in the current directory shown")
    repo.assert_not_in("../", output,
                       "no files outside the current directory")

    output = repo.run_in("src", "git cl st --path ../docs")
    repo.assert_in("../docs/guide.md", output,
                   "a path with ../ is resolved from the current directory")

    # =================================================================
    # Test: Together with changelist names
    # =================================================================

    repo.section("Together with changelist names")

    output = repo.run("git cl st feature --path src")
    repo.assert_in("src/foo/a.py", output,
                   "file of the named changelist in the path shown")
    repo.assert_not_in("docs/guide.md", output,
                       "file of the named changelist outside the path hidden")
    repo.assert_not_in("No Changelist:", output,
                       "with names, files in no changelist stay hidden")

    output = repo.run("git cl st feature --path src --include-no-cl")
    repo.assert_in("src/foo/b.py", output,
                   "--include-no-cl adds files in no changelist")
    repo.assert_not_in("top.txt", output,
                       "--include-no-cl still respects the path")

    output = repo.run("git cl st other --path src/foo")
    repo.assert_in("No files to show in 'src/foo'.", output,
                   "message when the named changelist has nothing there")

    # =================================================================
    # Test: Stashed changelists and empty results
    # =================================================================

    repo.section("Stashed changelists hidden, message for empty results")

    output = repo.run("git cl st")
    repo.assert_in("Stashed Changelists:", output,
                   "stashed section shown without --path")
    repo.assert_true(output.index("No Changelist:")
                     < output.index("Stashed Changelists:"),
                     "stashed section comes last, after No Changelist")
    output = repo.run("git cl st --path src")
    repo.assert_not_in("Stashed Changelists:", output,
                       "stashed section hidden with --path")

    output = repo.run("git cl st --path no-such-dir")
    repo.assert_exit_code(0, "a path without files is not an error")
    repo.assert_in("No files to show in 'no-such-dir'.", output,
                   "message instead of empty output")

    output = repo.run("git cl st")
    repo.assert_in("other:", output,
                   "the filter did not change the changelists")

    # =================================================================
    # Test: Paths after '--' and paths outside the repository
    # =================================================================

    repo.section("Paths after '--' and paths outside the repository")

    repo.run("git cl st -- src/foo")
    repo.assert_exit_code(0, "unknown changelist name is a warning")
    repo.assert_in("No active changelist 'src/foo'", repo.last_stderr,
                   "a path after -- is read as a changelist name")
    repo.assert_in("git cl status --path src/foo", repo.last_stderr,
                   "hint points to --path")

    repo.run("git cl st --path ..")
    repo.assert_exit_code(1, "a path outside the repository is an error")
    repo.assert_in("is not a path inside the repository", repo.last_stderr,
                   "error explains the problem")

    # =================================================================
    # Test: Merge conflicts outside the path are still reported
    # =================================================================

    repo.section("Merge conflicts outside the path are still reported")

    repo.run("git cl unstash later")
    repo.run("git cl delete --all")
    repo.run("git stash --include-untracked --quiet")
    repo.run("git checkout --quiet -b side")
    repo.write_file("top.txt", "side\n")
    repo.run(["git", "commit", "--quiet", "-am", "Change top on side"])
    repo.run("git checkout --quiet -")
    repo.write_file("top.txt", "main\n")
    repo.run(["git", "commit", "--quiet", "-am", "Change top on main"])
    repo.run("git merge --quiet side")
    output = repo.run("git cl st --path src")
    repo.assert_not_in("top.txt", output, "conflicted file outside the path "
                       "is not listed")
    repo.assert_in("merge conflicts", output,
                   "but the merge conflict is still reported")


if __name__ == "__main__":

    if "--help" in sys.argv:
        print("Usage: ./test_status_path.py [--export]\n")
        print("Options:")
        print("  --export   Print a shell walkthrough instead of test output.")
        print("  --help     Show this message.")
        sys.exit(0)

    export_mode = "--export" in sys.argv

    with TestRepo(quiet=export_mode) as repo:
        run_tests(repo)
        if export_mode:
            print(repo.export_shell("git-cl walkthrough: status --path"))
