#!/usr/bin/env python3
"""
test_completion.py — Test the bash completion in contrib/completion.

Covers:
    git cl <Tab>                 — commands
    git cl stash <Tab>           — active changelists
    git cl unstash <Tab>         — stashed changelists
    git cl add one <Tab>         — nothing, so bash completes file names
    git cl move one <Tab>        — active changelists to merge into
    git cl commit --<Tab>        — options of the command
    git cl branch one --from <Tab> — branch names
    git cl st<Tab> in a subdirectory and outside a repository

What you'll learn:
    - contrib/completion/git-cl.bash plugs into Git's own bash completion:
      Git calls the function _git_cl for 'git cl'.
    - Changelist names are read from cl.json and cl-stashes.json.
    - Where no list is offered, bash falls back to file name completion.

The test needs bash and Git's bash completion; it is skipped where they
are not found (for example on Windows).

Run:
    ./test_completion.py

Export as shell walkthrough:
    ./test_completion.py --export > walkthrough_completion.sh
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_helpers import TestRepo

SCRIPT = Path(__file__).resolve().parent.parent / "contrib" / "completion" \
    / "git-cl.bash"

# Simulate pressing Tab at the end of the line given as $1
HARNESS = r'''
source "$GIT_COMPLETION"
source "$GIT_CL_COMPLETION"
line="$1"
read -ra COMP_WORDS <<< "$line"
[[ "$line" == *" " ]] && COMP_WORDS+=("")
COMP_CWORD=$(( ${#COMP_WORDS[@]} - 1 ))
COMP_LINE="$line"
COMP_POINT=${#line}
__git_wrap__git_main
printf '%s\n' "${COMPREPLY[@]}"
'''


def find_git_completion():
    """Return the path of Git's bash completion, or None."""
    if os.name == "nt" or not shutil.which("bash"):
        return None
    candidates = [
        "/usr/share/bash-completion/completions/git",
        "/etc/bash_completion.d/git",
        "/opt/homebrew/etc/bash_completion.d/git-completion.bash",
        "/usr/local/etc/bash_completion.d/git-completion.bash",
    ]
    exec_path = subprocess.run(["git", "--exec-path"], capture_output=True,
                               text=True).stdout.strip()
    if exec_path:
        candidates.append(str(Path(exec_path).parent.parent / "share"
                              / "git-core" / "contrib" / "completion"
                              / "git-completion.bash"))
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return None


def complete(cwd: Path, line: str, git_completion: str) -> list[str]:
    """Return the completions bash offers for line, run in cwd."""
    env = {**os.environ, "GIT_COMPLETION": git_completion,
           "GIT_CL_COMPLETION": str(SCRIPT)}
    result = subprocess.run(["bash", "-c", HARNESS, "harness", line],
                            capture_output=True, text=True, cwd=cwd, env=env)
    return [word.strip() for word in result.stdout.splitlines() if word]


def run_tests(repo: TestRepo):

    git_completion = find_git_completion()
    if git_completion is None:
        print("  SKIP: bash or Git's bash completion not found")
        return

    # =================================================================
    # Setup: two changelists, one of them stashed, and a second branch
    # =================================================================

    repo.section("Setup: changelists and a branch")

    repo.write_file("a.txt", "a")
    repo.write_file("b.txt", "b")
    repo.run("git add a.txt b.txt", check=True)
    repo.run(["git", "commit", "--quiet", "-m", "Add files"], check=True)
    repo.run("git branch feature-x", check=True)
    repo.write_file("a.txt", "a changed")
    repo.write_file("b.txt", "b changed")
    repo.run("git cl add one a.txt", check=True)
    repo.run("git cl add two b.txt", check=True)
    repo.run("git cl stash two", check=True)
    root = repo.repo_dir

    # =================================================================
    # Commands, changelists, options and branches
    # =================================================================

    repo.section("Completion of commands, changelists, options, branches")

    words = complete(root, "git cl ", git_completion)
    repo.assert_true("status" in words and "unstash" in words,
                     "commands are offered")
    repo.assert_true("st" not in words, "aliases are not offered")

    repo.assert_equal(["stage", "stash", "status"],
                      sorted(complete(root, "git cl st", git_completion)),
                      "commands starting with 'st'")
    repo.assert_equal(["one"], complete(root, "git cl stash ", git_completion),
                      "stash offers the active changelist")
    repo.assert_equal(["two"], complete(root, "git cl unstash ",
                                        git_completion),
                      "unstash offers the stashed changelist")
    repo.assert_equal(["one"], complete(root, "git cl add ", git_completion),
                      "add offers changelists first")
    repo.assert_equal([], complete(root, "git cl add one ", git_completion),
                      "then nothing, so bash completes file names")
    repo.assert_equal(["one"], complete(root, "git cl move ", git_completion),
                      "move offers the changelist to rename")
    repo.assert_equal(["one"], complete(root, "git cl mv one ",
                                        git_completion),
                      "then the changelists to merge into")
    repo.assert_equal([], complete(root, "git cl move one one ",
                                   git_completion),
                      "and nothing after the target")
    repo.assert_true("--keep" in complete(root, "git cl commit --",
                                          git_completion),
                     "commit offers its options")
    repo.assert_equal(["--dry-run"], complete(root, "git cl prune --d",
                                              git_completion),
                      "prune offers --dry-run")
    repo.assert_equal(["--path"], complete(root, "git cl st --pa",
                                           git_completion),
                      "status offers --path")
    repo.assert_true("feature-x" in complete(root, "git cl br one --from ",
                                             git_completion),
                     "branch --from offers branch names")

    repo.section("Completion from a subdirectory and outside a repository")

    repo.mkdir("sub")
    repo.assert_equal(["one"], complete(root / "sub", "git cl stash ",
                                        git_completion),
                      "changelists are found from a subdirectory")
    repo.assert_equal([], complete(root.parent, "git cl stash ",
                                   git_completion),
                      "outside a repository nothing is offered")


# =================================================================
# Entry point
# =================================================================

if __name__ == "__main__":

    if "--help" in sys.argv:
        print("Usage: ./test_completion.py [--export]\n")
        print("Options:")
        print("  --export   Print a shell walkthrough instead of test output.")
        print("  --help     Show this message.")
        sys.exit(0)

    export_mode = "--export" in sys.argv

    with TestRepo(quiet=export_mode) as repo:
        run_tests(repo)
        if export_mode:
            print(repo.export_shell("git-cl walkthrough: completion"))
