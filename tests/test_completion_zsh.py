#!/usr/bin/env python3
"""
test_completion_zsh.py — Test the zsh completion in contrib/completion.

Covers:
    git cl <Tab>                 — commands
    git c<Tab>                   — 'cl' among Git's commands
    git cl stash <Tab>           — active changelists
    git cl unstash <Tab>         — stashed changelists
    git cl add one <Tab>         — file names
    git cl move one <Tab>        — active changelists to merge into
    git cl commit --<Tab>        — options of the command
    git cl branch one --from <Tab> — branch names
    git-cl <Tab>                 — the command typed on its own
    git cl st<Tab> in a subdirectory and outside a repository

What you'll learn:
    - contrib/completion/_git-cl plugs into the Git completion that comes
      with zsh: zsh calls the function _git-cl for 'git cl'.
    - Changelist names are read from cl.json and cl-stashes.json.

The test starts an interactive zsh in a pseudo-terminal (module zsh/zpty),
presses Tab and records what zsh offers. It is skipped where zsh is not
found (for example on Windows).

Run:
    ./test_completion_zsh.py

Export as shell walkthrough:
    ./test_completion_zsh.py --export > walkthrough_completion_zsh.sh
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_helpers import TestRepo

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "contrib" / "completion"

# Lines typed into the interactive zsh before Tab is pressed: load the
# completion system with contrib/completion added to $fpath, print each
# match offered, then exit when the completion is done. The markers are
# split ("@@""HIT@@") so that the echo of these lines does not contain them.
SETUP = r'''
PS1=
fpath=($GIT_CL_FPATH $fpath)
autoload -Uz compinit; compinit -u -D
zstyle ':completion:*' insert-tab false
bindkey '^I' complete-word
_capture_setup () { compadd () { if [[ ${@[1,(i)(-|--)]} == *-(O|A|D)\ * ]]; then builtin compadd "$@"; return $?; fi; local -a __hits; builtin compadd -A __hits "$@"; local h; for h in $__hits; do print -r -- "@@""HIT@@$h"; done; builtin compadd "$@" }; comppostfuncs=( _capture_done ) }
_capture_done () { print -r -- "@@""END@@"; exit }
compprefuncs=( _capture_setup )
'''

# Run an interactive zsh in a pseudo-terminal, type $1 and press Tab
HARNESS = r'''
zmodload zsh/zpty || exit 2
zpty z zsh -f -i
local setup_line
for setup_line in "${(@f)GIT_CL_SETUP}"; do
    [[ -n $setup_line ]] && zpty -w z "$setup_line"
done
zpty -n -w z "$1"$'\t'
local out
while zpty -r z out; do
    print -r -- "$out"
    [[ $out == *@@END@@* ]] && break
done
zpty -d z
'''


def complete(cwd: Path, line: str) -> list[str]:
    """Return the completions zsh offers for line, run in cwd."""
    env = {**os.environ, "GIT_CL_FPATH": str(SCRIPT_DIR),
           "GIT_CL_SETUP": SETUP}
    try:
        result = subprocess.run(["zsh", "-f", "-c", HARNESS, "harness", line],
                                capture_output=True, text=True, cwd=cwd,
                                env=env, timeout=30)
    except subprocess.TimeoutExpired:
        return ["<timeout>"]
    words = set()
    for chunk in result.stdout.replace("\r", "").split("@@HIT@@")[1:]:
        words.add(chunk.split("\n", 1)[0])
    return sorted(words)


def run_tests(repo: TestRepo):

    if os.name == "nt" or not shutil.which("zsh"):
        print("  SKIP: zsh not found")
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

    words = complete(root, "git cl ")
    repo.assert_true("status" in words and "unstash" in words,
                     "commands are offered")
    repo.assert_true("st" not in words, "aliases are not offered")

    repo.assert_equal(["stage", "stash", "status"],
                      complete(root, "git cl st"),
                      "commands starting with 'st'")
    repo.assert_true("cl" in complete(root, "git c"),
                     "Git's own completion offers 'cl'")
    repo.assert_true("status" in complete(root, "git-cl "),
                     "git-cl typed on its own offers the commands")
    repo.assert_equal(["one"], complete(root, "git cl stash "),
                      "stash offers the active changelist")
    repo.assert_equal(["two"], complete(root, "git cl unstash "),
                      "unstash offers the stashed changelist")
    repo.assert_equal(["one"], complete(root, "git cl add "),
                      "add offers changelists first")
    repo.assert_true("a.txt" in complete(root, "git cl add one "),
                     "then file names")
    repo.assert_equal(["one"], complete(root, "git cl move "),
                      "move offers the changelist to rename")
    repo.assert_equal(["one"], complete(root, "git cl mv one "),
                      "then the changelists to merge into")
    repo.assert_equal([], complete(root, "git cl move one one "),
                      "and nothing after the target")
    repo.assert_true("--keep" in complete(root, "git cl commit --"),
                     "commit offers its options")
    repo.assert_equal(["--dry-run"], complete(root, "git cl prune --d"),
                      "prune offers --dry-run")
    repo.assert_equal(["--path"], complete(root, "git cl st --pa"),
                      "status offers --path")
    repo.assert_true("feature-x" in complete(root, "git cl br one --from "),
                     "branch --from offers branch names")

    repo.section("Completion from a subdirectory and outside a repository")

    repo.mkdir("sub")
    repo.assert_equal(["one"], complete(root / "sub", "git cl stash "),
                      "changelists are found from a subdirectory")
    repo.assert_equal([], complete(root.parent, "git cl stash "),
                      "outside a repository nothing is offered")


# =================================================================
# Entry point
# =================================================================

if __name__ == "__main__":

    if "--help" in sys.argv:
        print("Usage: ./test_completion_zsh.py [--export]\n")
        print("Options:")
        print("  --export   Print a shell walkthrough instead of test output.")
        print("  --help     Show this message.")
        sys.exit(0)

    export_mode = "--export" in sys.argv

    with TestRepo(quiet=export_mode) as repo:
        run_tests(repo)
        if export_mode:
            print(repo.export_shell("git-cl walkthrough: zsh completion"))
