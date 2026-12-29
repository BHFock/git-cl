<!--
git-cl: A Git subcommand to manage changelists in Git. Group files by intent, manage partial commits cleanly, and improve your Git workflow.
-->

# git-cl: A Git Subcommand for Changelist Management

[git-cl](https://github.com/BHFock/git-cl) is a command-line tool that brings changelists to Git — like sticky notes for your working directory. It lets you group files into named changelists before staging or committing, acting as a pre-staging review layer for managing multiple parallel changes with intent and clarity.

Changelists can be stashed selectively and promoted to dedicated branches — an approach called late-binding branching.

## Why git-cl?

`git-cl` is a Git subcommand that lets you group related file changes under a named changelist — similar to changelists in [Subversion](https://subversion.apache.org/), but tailored for [Git](https://git-scm.com) workflows.

<p align="left">
  <img src="git-cl-workflow-comparison.svg" alt="Traditional Git workflow vs git-cl workflow comparison" width="700"/>
</p>

This helps when:

- Working on several features or fixes in parallel
- Wanting to break down a messy working directory into logical units
- Staging or committing changes by intent rather than file

Changelists are saved locally in `.git/cl.json`. They’re private to your workspace and not shared or committed. Think of them as quick labels on piles of work.

Read more: [Why git-cl exists](why-git-cl.md) for the personal history, and the [concept paper](https://github.com/BHFock/git-cl/blob/main/docs/paper.md) for design and related work.

## How changelists fit into Git workflows

Changelists act as a layer above Git's [staging area](https://git-scm.com/about/staging-area) — helping you group related edits before deciding what to stage or commit:

<p align="left">
  <img src="git-cl-staging.svg" alt="Changelists staging flow: from working directory to commit" width="850"/>
</p>

They work alongside Git's core concepts, not in place of them:


| Concept          | Description                                                                                 | Role in Workflow                    |
|------------------|---------------------------------------------------------------------------------------------|-------------------------------------|
| **Changelist**   | A named group of modified files                                                             | Organise uncommitted work           |
| **Staging Area** | Selects what goes into the next commit ([Git docs](https://git-scm.com/docs/git-add))       | Prepare commit content              |
| **Branch**       | A line of development with commit history ([Git docs](https://git-scm.com/docs/git-branch)) | Isolate long-running or shared work |

Use changelists as your own labelled workspace, keep unrelated edits separate, or manage overlapping work — all without affecting Git history.

## 1. Installation

### Method 1: Install from PyPI

With [pipx](https://pipx.pypa.io/), which installs command-line tools in an environment of their own:

```
pipx install git-changelists
```

To upgrade later, run `pipx upgrade git-changelists`; to remove git-cl, run `pipx uninstall git-changelists`.

With pip:

```
pip install git-changelists
```

Many Linux distributions and Homebrew protect their Python installation, and pip then stops with the error `externally-managed-environment`. In that case, use pipx, or pip inside a [virtual environment](https://docs.python.org/3/library/venv.html).

#### PowerShell on Windows

With Git for Windows and Python on your `PATH`, you can install git-cl in a virtual environment. Start in a directory where you want to keep the environment, outside your repository:

```powershell
python -m venv git-cl-venv
.\git-cl-venv\Scripts\Activate.ps1
python -m pip install git-changelists
git cl --version
```

Activation puts the environment's `Scripts` directory on `PATH` for this session. You can now change to your repository and run `git cl`. In a new PowerShell session, run the activation command again from the directory where you created the environment.

If `git cl add` reports `[WinError 267] The directory name is invalid` in a repository with non-ASCII characters in its path, Python may be reading Git's UTF-8 output using a different encoding. Try enabling Python's UTF-8 mode for the current session and retry the command:

```powershell
$env:PYTHONUTF8 = '1'
```

### Method 2: Download the script

Download the script directly from the [git-cl repository](https://github.com/BHFock/git-cl):

```
mkdir -p ~/bin
curl -fsSL https://raw.githubusercontent.com/BHFock/git-cl/main/git-cl -o ~/bin/git-cl
chmod +x ~/bin/git-cl
```

If you prefer wget, replace the `curl` line with `wget https://raw.githubusercontent.com/BHFock/git-cl/main/git-cl -O ~/bin/git-cl`.

Make sure `~/bin` is in your `$PATH`. You can add this line to your shell config file if needed:

```
export PATH="$HOME/bin:$PATH"
```

This downloads the current state of `main`, which can include changes that are not released yet. For a released version, replace `main` in the URL with a tag from the [releases page](https://github.com/BHFock/git-cl/releases). Installing from PyPI always gives you the latest release.

### Method 3: Clone the repository

Clone the complete [git-cl project](https://github.com/BHFock/git-cl) including documentation and [tests](https://github.com/BHFock/git-cl/blob/main/tests/README.md):

```
git clone https://github.com/BHFock/git-cl.git ~/opt/git-cl
chmod +x ~/opt/git-cl/git-cl
```

Add the cloned directory to your `$PATH`:

```
export PATH="$HOME/opt/git-cl:$PATH"
```

You can add this line to your shell profile (`~/.bashrc`, `~/.zshrc`, etc.) to make it permanent.

The clone is on `main`. To use the latest release instead, check out its tag:

```
git -C ~/opt/git-cl checkout "$(git -C ~/opt/git-cl describe --tags --abbrev=0)"
```


### Verify Installation

Then confirm it's working:

```
git cl --version
git cl help
```

Git will recognise `git-cl` as a [subcommand](https://git.github.io/htmldocs/howto/new-command.html): you can now run `git cl` just like `git commit` or `git status`.

### Optional: Prune automatically after every commit

When you commit with plain `git commit` — or an IDE or AI assistant commits for you — the committed files stay in their changelist with nothing left to change. A post-commit hook that runs [git cl prune](#33-prune-stale-entries) removes them automatically, however the commit was made.

With Git 2.54 or later, set up the hook once for all your repositories:

```
git config --global hook.git-cl-prune.event post-commit
git config --global hook.git-cl-prune.command "git cl prune --quiet"
```

To use it in a single repository only, run the same commands inside that repository without `--global`. To turn the hook off again — globally, or for a single repository — run:

```
git config [--global] hook.git-cl-prune.enabled false
```

With older Git versions, create the file `.git/hooks/post-commit` in each repository where you want the hook:

```
#!/bin/sh
git cl prune --quiet
```

Then make it executable with `chmod +x .git/hooks/post-commit`.

Good to know:

- Hooks in `.git/hooks/` are not shared when you push or clone, so other people working on the repository are not affected.
- In repositories without changelists, the hook does nothing.
- The hook only acts on commits made outside git-cl. During [git cl commit](#25-commit-a-changelist), `git cl prune` does nothing, so a changelist committed with `--keep` is kept as usual.
- Files you add to a changelist before editing them are removed by the next commit, because they have no changes yet. Leave the hook off if you plan changelists ahead like this.

### Optional: Tab completion in bash

[contrib/completion/git-cl.bash](https://github.com/BHFock/git-cl/blob/main/contrib/completion/git-cl.bash) completes the commands of `git cl`, their options, changelist names (active ones for `stash`, stashed ones for `unstash`) and branch names after `--from`. For file names, bash's usual file name completion applies. It builds on Git's own bash completion, which most Linux distributions load already.

If your system has the bash-completion package, save the file under the name `git-cl` where it is loaded on first use:

```
mkdir -p ~/.local/share/bash-completion/completions
curl -fsSL https://raw.githubusercontent.com/BHFock/git-cl/main/contrib/completion/git-cl.bash \
     -o ~/.local/share/bash-completion/completions/git-cl
```

Otherwise, for example in Git Bash on Windows, save it anywhere and add `source /path/to/git-cl.bash` to your `~/.bashrc`, after the line that loads Git's completion. Open a new terminal, then try `git cl <Tab>`. To remove it, delete the file (and the `source` line).

### Optional: Tab completion in zsh

[contrib/completion/_git-cl](https://github.com/BHFock/git-cl/blob/main/contrib/completion/_git-cl) does the same for zsh, the default shell on macOS, and shows a short description next to each command and option. It builds on the Git completion that comes with zsh.

Save the file under the name `_git-cl` in a directory of your choice:

```
mkdir -p ~/.zsh/completions
curl -fsSL https://raw.githubusercontent.com/BHFock/git-cl/main/contrib/completion/_git-cl \
     -o ~/.zsh/completions/_git-cl
```

Then add the directory to `fpath` in your `~/.zshrc`, before the line that runs `compinit`. If your `~/.zshrc` has no such line, add both:

```
fpath=(~/.zsh/completions $fpath)
autoload -Uz compinit && compinit
```

Open a new terminal, then try `git cl <Tab>`. zsh caches the completions it has found; if nothing is offered, run `rm -f ~/.zcompdump*` and open another terminal. To remove it, delete the file and the `fpath` line.

If you load Git's own `git-completion.zsh` instead of the completion that comes with zsh, this file is not used.

Neither completion file is part of the PyPI package or has a version number; they are taken from `main`.


[↑ Back to top](#git-cl-a-git-subcommand-for-changelist-management)

## 2. Basic Commands

The following commands are the core of `git-cl`. Each helps you manage your changelists as you prepare your working directory for staging or commits.

### 2.1 Add files to a changelist

```
git cl add <changelist-name> <file1> <file2> ...
```

- Groups files under a named changelist. Names may contain letters, digits, `-`, `_` and `.` (at most 100 characters), for example `my-feature`.
- A file can only belong to one changelist at a time; it will be moved if already assigned elsewhere.
- Files and names of a [stashed changelist](#31-stash-and-unstash-changelists) cannot be added until it is unstashed.

#### Example

```
git cl add docs README.md docs/index.md
```

#### Files, not directories

Changelists contain files only. If you pass a directory, `git cl add` lists the changed files under it, with their status, and the command to add them by name:

```
$ git cl add docs docs
Error: 'docs' is a directory. Changelists contain files only.
Changed files under 'docs':
  [ M] docs/index.md
  [??] docs/new-page.md
To add them, run:
  git cl add docs docs/index.md docs/new-page.md
```

Copy the command, leaving out any file you do not want. With more than 10 changed files, only their number is shown; use [git cl status](#22-view-status-by-changelist) to see them. Other files in the same command are still added, but the command exits with 1.

A symbolic link to a directory is a single file for Git, so `git cl add docs linkdir` adds the link itself, for example after you change where it points. To add the contents instead, give the files under the real directory. With a trailing slash (`linkdir/`), `git cl add` lists them for you, as Git also rejects such a path.

Changelists created with versions before 1.6.0 may contain a directory. `git cl status` points such entries out with the same list of files.

### 2.2 View status by changelist

```
git cl status
# or
git cl st
```

- Like [git status --porcelain](https://git-scm.com/docs/git-status), but grouped by changelist.
- Shows Git’s precise two-letter status codes, grouped under each changelist.
- Files not assigned to any changelist appear under 'No Changelist'.

#### Filtering by changelist name

You can pass one or more changelist names to show only those specific groups:

```
git cl st docs tests
```

This limits the output to the specified changelists. By default, unassigned files (those in 'No Changelist') and the 'Stashed Changelists' section are hidden in this mode. A name that is not an active changelist, because of a typing mistake or because it is stashed, is reported with a warning.

If you want to include unassigned files alongside named changelists, use the `--include-no-cl` flag:

```
git cl st docs --include-no-cl
```

#### Filtering by path

To see only the files in one part of the repository, use `--path` with a directory or a file, relative to the current directory:

```
git cl st --path src/solver
```

This shows which changed files in `src/solver` are in which changelist, and which are in none yet, so you can check that everything in that area is assigned. From inside a directory, `git cl st --path .` shows only that directory. `--path` can be given more than once. It takes plain paths, not patterns such as `*.py`, and `src/solver` does not include `src/solver_old`. The 'Stashed Changelists' section is hidden in this mode.

Together with changelist names, `--path` narrows them further: `git cl st docs --path docs/api` shows only the files of `docs` in `docs/api`. As without `--path`, files in no changelist then appear only with `--include-no-cl`.

Paths after `--`, as in `git status -- src/solver`, are read as changelist names; `git cl status` then points to `--path`.

#### All Git status codes

`git cl status` shows every status code that Git reports, just like `git status`: the common ones such as `[M ]`, `[??]` and `[ D]`, merge conflicts such as `[UU]`, and rarer ones such as a type change (`[ T]`). [Section 6.2](#62-git-status-code-reference) explains them. The `--all` option of earlier versions is still accepted, but no longer needed.

#### Example

Example output of `git cl st`, showing files grouped by changelist with standard Git status codes.

<img src="git-cl.png"
     alt="git cl st output showing changelists feature1, feature2, and No Changelist with colour-coded status codes"
     width="200"/>

#### Hiding untracked files

If your repository has many untracked files that clutter the output, you can hide them with `--no-untracked`:

```
git cl st --no-untracked
```

This is useful when working on a focused task and you only want to see files already known to Git.

#### Coloured output

Status codes are colour-coded (see the [colour key](#colour-key)) when the optional [colorama](https://pypi.org/project/colorama/) package is installed. `git-cl` itself has no dependencies, so installing git-cl does not install colorama for you. To get colour, install it separately:

```
pip install colorama
```

After a pipx installation, add colorama to git-cl's own environment instead:

```
pipx inject git-changelists colorama
```

If pip stops with `externally-managed-environment`, install your distribution's package, for example `sudo apt install python3-colorama` on Debian and Ubuntu.

Without colorama, `git cl status` works the same but prints plain text.

### 2.3 Diff a changelist

```
git cl diff <changelist-name>
git cl diff <changelist1> <changelist2>
git cl diff <changelist-name> --staged
git cl diff <changelist-name> --both
```

- Shows a unified diff ([git diff](https://git-scm.com/docs/git-diff)) of the files in the changelist. Like `git diff`, it shows only unstaged changes by default, so after [git cl stage](#stage-a-changelist) use `--staged` or `--both`.
- When you specify multiple changelists, shows a combined diff of all files from those changelists.
- Uses `git diff --cached` when `--staged` is provided.
- With `--both`, shows the unstaged changes first and then the staged ones, each under its own heading.
- Deleted files are shown as deletions.

#### Example

```bash
git cl diff docs          # Show diff for 'docs' changelist only
git cl diff docs tests    # Show combined diff for both 'docs' and 'tests'
git cl diff docs --staged # Show staged changes for 'docs' changelist
git cl diff docs --both   # Show unstaged, then staged changes
```

### 2.4 Stage and Unstage a Changelist

#### Stage a changelist

```
git cl stage <changelist-name> [<changelist-name> ...]
```

- Stages all tracked files in the changelist that have changes.
- Untracked files ([??]) are ignored unless added with git add.
- Several changelists can be staged at once. If any of the named changelists does not exist, nothing is staged.
- By default, the changelist is kept unless `--delete` is used.

#### Example

```
git cl stage docs
git commit -m "Refactor docs"
```

To stage several changelists in one go:

```
git cl stage docs tests
```

Tip: Run [git cl diff](#23-diff-a-changelist) first if you want to review changes.

#### Unstage a changelist

```
git cl unstage <changelist-name> [<changelist-name> ...]
```

- Unstages files from the changelist (i.e. removes them from the index).
- Only applies to staged files — unchanged or unstaged files are ignored.
- Files remain in the changelist and your working directory.
- Several changelists can be unstaged at once, just like with `git cl stage`.

#### Example

```
git cl unstage docs
# or several at once
git cl unstage docs tests
```

This is useful when you've staged something too early and want to pull it back without losing the changelist group.

### 2.5 Commit a changelist

```
git cl commit <changelist-name> [<changelist-name> ...] -m "Message"
git cl commit <changelist-name> [<changelist-name> ...] -F commit.txt
```

- Automatically stages and commits all tracked files in the changelist — no need to run [git add](https://git-scm.com/docs/git-add) or [git cl stage](#stage-a-changelist) first.
- Untracked files ([see status codes](#common-status-codes)) are ignored unless you add them first with `git add`. Files without changes are left out; if no file has changes, nothing is committed and the changelist is kept.
- Several changelists can be combined into a single commit. If any of the named changelists does not exist, nothing is committed.
- The changelist is deleted after committing, unless you use `--keep`.

This allows you to commit grouped changes directly, without touching the Git staging area manually.

#### Example

```
git cl commit tests -m "Add test environment"
# or
git cl commit tests -F message.txt
```

If you want to reuse the changelist (e.g. for further edits), use:


```
git cl commit tests -m "Partial commit" --keep
```

To combine several changelists into one commit:

```
git cl commit tests docs -m "Add tests and update documentation"
```

### 2.6 Remove files from changelists

```
git cl remove <file1> <file2> ...
```

- Removes the given files from any changelist.
- Files remain unchanged in your working directory.

### 2.7 Delete changelists

```
git cl delete <changelist1> <changelist2> ...
```

- Deletes one or more named changelists.
- Files remain in the working directory and will appear under “No Changelist” next time you run [git cl st](#22-view-status-by-changelist).
- A stashed changelist is not deleted. [Unstash](#31-stash-and-unstash-changelists) it first.

You can also delete all changelists at once with:

```
git cl delete --all
```

- This clears all changelists from your workspace, leaving files untouched.

Only changelist metadata is deleted — no file content or Git history is lost.

### 2.8 Checkout a Changelist

```
git cl checkout <changelist-name> [<changelist-name> ...]
# or
git cl co <changelist-name>
```

- Reverts all files in the changelist to their last committed state ([HEAD](https://git-scm.com/book/en/v2/Git-Tools-Reset-Demystified.html#_the_head)).
- Useful for discarding local changes by intent, not just by filename.
- Accepts one or more changelist names.
- Prompts for confirmation before proceeding; use `--force` (or `-f`) to skip the prompt, for example in scripts.
- Deleted files (`[ D]`, `[D ]`) are restored. Files without changes are left out.
- Untracked files (`[??]`) and new files (`[A ]`, `[AM]`) are skipped with a warning, because they have no committed state to revert to. They stay as they are: `git cl checkout` never deletes a file.
- Shows a summary of reverted files.
- The changelist is kept unless you pass `--delete`.

Warning: checkout discards your local changes to those files. Run [git cl diff](#23-diff-a-changelist) first if you are unsure.

### 2.9 Getting Help from the Command Line

You can explore all available commands directly from your terminal:

```
git cl help
```

`git cl -h` shows the same.

To see help for a specific command — including its available options — add `-h` after the command name:

```
git cl commit -h
git cl branch -h
```

When git-cl is installed with pip or pipx, it also comes with a man page, so the usual Git ways to read documentation work too:

```
git help cl
git cl --help
man git-cl
```

The man page covers every command and option in one place. If these commands report that no manual entry exists — for example when you use the downloaded script, or when `man` does not search the directory pip installed into — use `git cl help` instead.

[↑ Back to top](#git-cl-a-git-subcommand-for-changelist-management)


## 3. Advanced Commands

These commands build on the [Basic Commands](#2-basic-commands) - make sure you're familiar with [adding files](#21-add-files-to-a-changelist) and [viewing status](#22-view-status-by-changelist) first.

### 3.1 Stash and Unstash Changelists

Sometimes you’re in the middle of a changelist but need to switch branches or pause your work — without committing it.

Stash saves those changes aside, and unstash brings them back later.

#### Stash a changelist

```
git cl stash <changelist-name>
```

- Saves files with unstaged changes, newly added files (`[A ]`) and untracked files from the changelist.
- The stash is named after your changelist and timestamped.
- While a changelist is stashed, [git cl status](#22-view-status-by-changelist) lists it under 'Stashed Changelists', and its name and files cannot be used for another changelist until you unstash it.
- Refuses to stash the changelist if any of its files has only staged changes (e.g. `[M ]`) or no changes at all, and lists those files. Git's stash cannot set them aside on their own, so commit or unstage them first, or [remove](#26-remove-files-from-changelists) them from the changelist.

#### Unstash a changelist

```
git cl unstash <changelist-name>
```

- Restores the previously stashed changes, including which of them were staged: a file with staged and unstaged changes comes back as `[MM]`, an untracked file as `[??]`.
- If a file has changed on the current branch since it was stashed, its staged changes are restored as unstaged changes, and git-cl lists the file.
- Refuses, and lists the files, if a file of the changelist has changes in your working directory or an untracked file is in its place. Commit, stash or discard those changes first. With `--force`, git-cl skips this check, but Git still refuses to overwrite changes it would lose.
- Also refuses in a detached HEAD state, for example during a rebase, or when you unstash onto another branch whose working directory has uncommitted changes, unless you use `--force`.
- If the stash was popped or dropped with plain `git stash`, unstash cannot restore it and points to [git cl prune](#33-prune-stale-entries).
- If applying the stash stops with conflicts, the changelist is restored and its changes are in the working directory with conflict markers, as with `git stash pop`. Resolve the files and mark them as resolved with `git add`. The stash is kept until you drop it with `git stash drop`.

#### Stash all changelists

```
git cl stash --all
```

- Stashes all active changelists at once.
- `git cl unstash --all` restores all stashed changelists.

Tip: Your files aren’t deleted — they’re just “put in a box” until you bring them back with unstash.

<p align="left">
  <img src="git-cl-stash.svg" alt="Stashing and unstashing changelists: stash all, then selectively restore" width="750"/>
</p>

### 3.2 Create a branch from a changelist

You can turn a changelist into its own branch in one step — great for separating work mid-feature or starting a dedicated branch for a new idea.

```
git cl branch <changelist-name> [<branch-name>] [--from <base-branch>]
```

What happens under the hood:

1. Saves (stashes) all active changelists.
2. Creates and checks out the new branch.
3. Restores only the chosen changelist on that branch — the other changelists remain stashed and can be restored with `git cl unstash` later ([How do I get my other changelists back?](#how-do-i-get-my-other-changelists-back-after-git-cl-branch)).

Before it starts, `git cl branch` checks that every modified tracked file belongs to a changelist. Only files in changelists are stashed, so unassigned changes would stay in your working directory and be carried onto the new branch, mixing unrelated work into it. If any changes are not assigned to a changelist, it stops without changing anything. Add them to a changelist (or commit or discard them), then run the command again.

Because `git cl branch` stashes all your changelists, each of them must be stashable: a changelist with files that have only staged changes or no changes stops it, even if it is not the one you are branching ([Why does git cl stash refuse my changelist?](#why-does-git-cl-stash-refuse-my-changelist)). With more than one changelist, files with staged changes of any kind (`[M ]`, `[A ]`, `[MM]`) stop it too, because Git would carry them into every stash. Unstage them first with `git cl unstage`.

Untracked files (`[??]`) that are not in any changelist do not stop `git cl branch`. They are not stashed, so they stay in your working directory and follow you to the new branch, just as they would with `git checkout -b`.

See [Section 4.3](#43-late-binding-branching-with-git-cl-branch) for a worked example.

<p align="left">
  <img src="git-cl_br.svg"
       alt="Branching from a changelist using git cl branch"
       width="850"/>
</p>

### 3.3 Prune stale entries

```
git cl prune [--dry-run] [--quiet] [--exit-code]
```

When you commit with plain `git commit` — or an IDE or AI assistant commits for you — the committed files stay in their changelist with nothing left to change. Files you delete and commit stay listed as `[XX]`. `git cl prune` tidies this up across all changelists in one go:

- It removes every entry that Git reports no status for: files without changes (`[  ]`) and files that no longer exist (`[XX]`).
- It keeps every file that has a Git status — modified, staged, deleted, untracked or conflicted — and a directory entry as long as any file inside it has changes.
- It deletes changelists that end up empty.
- It never touches file contents.

Stashed changelists are left alone, unless their stash was popped or dropped with plain `git stash`. Such a record can never be unstashed and blocks its files from other changelists, so `git cl prune` removes it and shows how to group the files again.

Use `--dry-run` (or `-n`) to see what would be removed without changing anything, and `--quiet` (or `-q`) to suppress the output.

For scripts and editor integrations, `--exit-code` reports through the exit code whether there are stale entries, as `git diff --exit-code` does for changes: `0` if there are none, `1` if there are (removed, or only listed with `--dry-run`), and `2` on error. A quick check that prints nothing:

```
if ! git cl prune --dry-run --quiet --exit-code; then
    echo "Changelists have stale entries"
fi
```

#### Example

```
git cl add feature app.py util.py
git commit -m "Update app" app.py    # plain Git commit
git cl prune
```

`app.py` is removed from `feature`, and `util.py`, which still has changes, stays.

Note: `git cl prune` only runs when you call it. git-cl never prunes on its own, because you may add a file to a changelist before you start editing it. To prune automatically after every commit, see [Optional: Prune automatically after every commit](#optional-prune-automatically-after-every-commit).

Two cases to be aware of:

- Changelists are shared across branches, so a file that exists only on another branch is shown as `[XX]` and is pruned too.
- Files excluded by `.gitignore` have no Git status either, so they are pruned as well.

### 3.4 Rename or merge changelists

```
git cl move <changelist> <target>
# or
git cl mv <changelist> <target>
```

- If `<target>` does not exist, the changelist is renamed. It keeps its files and its place in `git cl status`.
- If `<target>` already exists, all files move into it and `<changelist>` is deleted.
- Only changelist metadata changes: files, the staging area and Git history are left alone.
- Stashed changelists cannot be moved. Unstash them first.

#### Example

```
git cl mv docs-fix docs          # rename: 'docs' does not exist yet
git cl mv typo-fix docs          # merge: 'docs' now holds both
```

Merging is handy when changelists are [review stages](#42-changelists-as-review-stages) and a whole stage passes its check at once.

[↑ Back to top](#git-cl-a-git-subcommand-for-changelist-management)

## 4. Example Workflows

Changelists adapt to your mental model: group parallel tasks by intent, move files through a personal review pipeline, or promote a changelist to its own branch when it outgrows the workspace.

### 4.1 Changelists as Named Staging Areas

Git gives you one staging area. Everything you `git add` lands there, waiting for a single commit. That works fine when your changes all belong together — but less well when you’re mid-feature and notice a typo, some whitespace to clean up, or a stray `print` statement.

Changelists are groups of files you *plan to commit together*. They’re not commits themselves, and nothing about them touches Git’s index or history until you decide to stage and commit. Unlike the staging area, you can have as many changelists as you need, side by side, all labelled by intent.

Let’s say you’re implementing a feature across `src/core.py`, `src/helpers.py`, and `tests/test_core.py`, and along the way you notice a typo in the README and some whitespace to clean up in a utility file. Group them:

```
git cl add feature src/core.py src/helpers.py tests/test_core.py
git cl add typo-fix README.md
git cl add whitespace src/utils.py
```

All three sets of edits live in your working directory at once — you can run tests, see the full picture, keep editing. Nothing is staged yet. At any point, [git cl status](#22-view-status-by-changelist) shows you what’s grouped where:

```
$ git cl status
feature:
  [ M] src/core.py
  [ M] src/helpers.py
  [ M] tests/test_core.py
typo-fix:
  [ M] README.md
whitespace:
  [ M] src/utils.py
```

When you’re ready, stage and commit one changelist at a time:

```
git cl stage feature
git commit -m "Implement core feature"
```

`git cl stage` moves all three files of the `feature` changelist into Git’s staging area in one step; `git commit` then turns them into a single commit. You can also use `git cl commit` as a shortcut that stages and commits in one step:

```
git cl commit typo-fix -m "Fix typo in README"
git cl commit whitespace -m "Clean up whitespace in utils"
```

Three focused commits, each from its own changelist, without ever switching branches or shuffling the staging area manually.

This is where changelists shine over branches: when the work is small, related in *context* but unrelated in *intent*, and doesn’t warrant the overhead of a separate line of development. For larger or longer-running work, branches are still the right tool — and [git cl branch](#43-late-binding-branching-with-git-cl-branch) helps when a changelist grows into something that deserves one.

### 4.2 Changelists as Review Stages

Changelists can also track where each file is in your review process. Instead of grouping by feature, you group by review stage — files move from one changelist to the next as they pass each check.

Start with all modified files in `review_1`:

```
git cl add review_1 src/core.py src/utils.py tests/test_core.py
```

Do whatever your first check is — linter, formatting, self-review. As each file passes, move it on:

```
git cl add review_2 src/core.py
```

The file is now in `review_2` and automatically removed from `review_1`. Continue through as many stages as you need. `git cl status` shows the state of every file at a glance:

```
$ git cl status
review_1:
  [ M] src/utils.py
review_2:
  [ M] tests/test_core.py
review_3:
  [ M] src/core.py
```

When a whole stage passes at once, move all its files on in one step:

```
git cl mv review_1 review_2
```

If `review_2` does not exist yet, `review_1` is simply renamed. See [Rename or merge changelists](#34-rename-or-merge-changelists).

When files reach the final stage, commit just that changelist:

```
git cl commit review_3 -m "Implement core feature"
```

What each stage means is up to you — numbered (`review_1`, `review_2`), named by what’s been checked (`linted`, `tested`, `profiled`), or by what’s been approved (`self_review_ok`, `ai_review_ok`, `ready_to_commit`). The pattern is the same: changelists as a lightweight state machine, with `git cl status` as the dashboard.

### 4.3 Late-Binding Branching with git cl branch

Sometimes you’re deep in the middle of a changelist — maybe tweaking numerical algorithms or refactoring simulation code — and you realise it would be cleaner to finish the work on a separate branch.
`git cl branch` makes that move painless, without committing incomplete work.

Let’s say you’re improving the performance of a weather simulation in Fortran. You’ve grouped your edits into a changelist:

```
git cl add solver-opt src/solver.f90 src/utils_math.f90
```

You’re not ready to commit, but you decide this optimisation deserves its own branch. Use:

```
git cl branch solver-opt
```

Your workspace will now look like you never left, but you’re on a dedicated branch:

```
$ git cl st
solver-opt:
  [ M] src/solver.f90
  [ M] src/utils_math.f90
```

This preserves your work-in-progress and the changelist grouping — so you can pick up right where you left off. Unlike [git stash](https://git-scm.com/docs/git-stash), [git cl branch](#32-create-a-branch-from-a-changelist) is changelist-aware. You don’t lose file intent or grouping across branches.

If you prefer a custom branch name or base branch, you can specify them:

```
git cl branch solver-opt feature/fortran-speedup --from main
```

This workflow is especially handy when experimental work — like optimising a finite-difference solver or changing file I/O routines — starts to grow beyond the original scope of your current branch.
It keeps unrelated changes isolated and easy to review later.

For more step-by-step examples, each test script in the [test suite](https://github.com/BHFock/git-cl/blob/main/tests/README.md) can be exported as a standalone shell walkthrough you can follow in your terminal.

[↑ Back to top](#git-cl-a-git-subcommand-for-changelist-management)

## 5. FAQ & Common Pitfalls

### Organising changelists

#### How do I move a file from one changelist to another?

Just run [git cl add](#21-add-files-to-a-changelist) with the new changelist name. You don't need to remove it from the old one manually.

```
git cl add new-list path/to/file
```

This automatically reassigns the file to new-list.

#### How do I rename a changelist?

Use [git cl mv](#34-rename-or-merge-changelists) with the new name. If a changelist with that name already exists, the files are merged into it instead.

```
git cl mv old-name new-name
```

#### Can I reuse a changelist name later?

Yes. If the changelist was deleted after a stage or commit, you can create a new one with the same name — it's just a label, not a persistent identity.

#### How do I add currently staged files to a changelist?

`git-cl` doesn't have a dedicated command for this, but you can use git's own tooling:

```
git cl add my-changelist $(git diff --staged --name-only)
```

Run it from the repository root, because `git diff --name-only` prints paths relative to the root. The shell splits the list at spaces, so for file names with spaces add those files by name. This is useful when you've already staged a meaningful set of changes and want to capture that grouping as a changelist. The files remain staged in git's index — if you also want to unstage them, follow up with git cl unstage my-changelist.

#### Can git-cl split changes within a single file across multiple changelists?

No. A file can only belong to one changelist at a time. For patch-level splitting within a file, select hunks with `git add -p` and finish with a plain `git commit`:

```
git add -p src/core.py
git commit -m "Fix typo"
```

The file stays in its changelist with its remaining changes. Note that `git cl stage`, `git cl commit`, `git cl unstage` and `git cl stash` always act on whole files and override a hunk selection, so commit the selection first.

#### Are changelists shared between team members?

No. Changelists are stored locally in `.git/cl.json` and are not version-controlled or shared via Git. They’re like personal sticky notes on your working directory and visible only to you.

### Staging and committing

#### Why are changelists deleted after I commit?

[git cl commit](#25-commit-a-changelist) always deletes the changelist after committing, unless you explicitly use the `--keep` flag:

```
git cl commit my-list -m "Implement my feature" --keep
```

[git cl stage](#24-stage-and-unstage-a-changelist), [git cl unstage](#unstage-a-changelist), and [git cl checkout](#28-checkout-a-changelist) behave differently — they keep the changelist by default. If you want to remove it in those cases, pass `--delete`:

```
git cl stage my-list --delete
git cl unstage my-list --delete
git cl checkout my-list --delete
```

This way, you can choose whether the changelist sticks around after staging or reverting.

#### How do I keep changelists up to date automatically?

Set up a post-commit hook that runs [git cl prune](#33-prune-stale-entries) after every commit. See [Optional: Prune automatically after every commit](#optional-prune-automatically-after-every-commit) in the installation section.

#### Why aren’t untracked files included when I stage or commit a changelist?

`git cl` only stages or commits files already tracked by Git.

If a file is untracked (`[??]`), it will show up in `git cl st`, but won’t be included when staging or committing.

To include it:

```
git add my-file.txt
git cl stage my-changelist
```

#### How do I commit a deleted or renamed file?

A deleted tracked file (`[ D]` or `[D ]`) is a change like any other. Add it to a changelist, and `git cl stage` and `git cl commit` include the deletion.

A rename has two sides: the old path is deleted and the new path is added. Git only records a rename when both are committed together, so add **both paths** to the changelist:

```
git mv old-name.txt new-name.txt
git cl add my-changelist old-name.txt new-name.txt
git cl commit my-changelist -m "Rename old-name.txt"
```

`git cl status` shows the old path as `[D ]` and the new path as `[R ]`. If only one of them is in a changelist, `git cl status` and `git cl commit` print a note with the `git cl add` command for the other side. Committing only one side commits just the deletion or just the new file, and leaves the other side staged.

### Branches, stashes and worktrees

#### Do changelists persist when switching branches?

Yes — changelists are local and independent of [branches](https://git-scm.com/docs/git-branch). This means:

- You can keep working on the same files across branches
- But beware: a changelist may reference files that don't exist in the new branch. They are shown as `[XX]`, and [git cl prune](#33-prune-stale-entries) would remove them.

If things get messy, delete a stale changelist:

```
git cl delete old-list
```

#### How do I pause work in progress without committing?

Use `git cl stash <name>`, then switch branches and [git cl unstash](#31-stash-and-unstash-changelists) when ready.

#### Why does git cl branch refuse to run?

[git cl branch](#32-create-a-branch-from-a-changelist) stops if you have modified tracked files that are not in any changelist. It only stashes the files in changelists, so unassigned changes would be carried onto the new branch along with the changelist you chose. Untracked files outside any changelist do not stop it; they simply stay in your working directory. Run [git cl status](#22-view-status-by-changelist) to see what is listed under 'No Changelist', then add those files to a changelist, commit them, or discard them, and try again. It also stops if one of your changelists cannot be stashed; the message lists the files, and [Section 3.2](#32-create-a-branch-from-a-changelist) explains why.

#### How do I get my other changelists back after git cl branch?

[git cl branch](#32-create-a-branch-from-a-changelist) leaves the other changelists stashed; `git cl status` lists them under 'Stashed Changelists'. To continue one of them where it came from, commit or stash the work on the new branch, switch back and unstash it:

```
git cl commit solver-opt -m "Optimise solver"   # or: git cl stash solver-opt
git checkout main
git cl unstash tests
```

On the branch a changelist was stashed from, `git cl unstash` works even if you have other changes there. Onto any other branch, including the new one, it refuses while that branch has uncommitted changes, so that the two pieces of work do not mix. If you want them together, use `git cl unstash <name> --force`.

#### Why does git cl stash refuse my changelist?

Git's stash can only set aside files with unstaged changes, newly added files and untracked files. If a changelist contains a file that has only staged changes or no changes at all, [git cl stash](#31-stash-and-unstash-changelists) refuses the whole changelist and lists the files that are in the way. Commit or unstage them, or move them out of the changelist with [git cl remove](#26-remove-files-from-changelists). If the files have no changes left, [git cl prune](#33-prune-stale-entries) removes them from all changelists at once.

Git cannot stash at all while a file is marked with `git add -N` (`[ A]`), even if the file is in another changelist or in none. `git cl stash` and `git cl branch` therefore refuse and list such files. Add them with `git add`, or unmark them with `git rm --cached`, which leaves the file in place as untracked.

#### Do changelists work with Git worktrees?

Yes. Each worktree has its own independent set of changelists — changes made in one worktree are not visible in another. This means you can use git-cl freely in each worktree without them interfering with each other.

### Problems and limits

#### Why do git-cl commands refuse during a merge conflict?

While any file in the repository has a merge conflict (`[UU]`, `[AA]` and similar), `git cl stage`, `unstage`, `commit`, `checkout`, `stash` and `unstash` refuse to run, even for changelists that do not contain the conflicted file. Running Git commands on a half-merged repository would fail with unclear errors or leave it in an unclear state. Resolve the conflicts first and mark them as resolved with `git add`; the message tells you how to complete or abort the merge, rebase or cherry-pick if one is in progress. `git cl status`, `diff`, `add`, `remove` and `delete` keep working, so you can still reorganise your changelists.

#### Why don’t I see all files in git cl status?

[git cl status](#22-view-status-by-changelist) shows every file that Git reports a status for, with every status code. A file can still be missing from the output for one of these reasons:

- You passed changelist names, for example `git cl st docs`. Files in no changelist are then hidden unless you add `--include-no-cl`.
- You used `--path`, which shows only the files in the given directories or files.
- You used `--no-untracked`, which hides untracked files (`[??]`).
- The file is ignored by `.gitignore`. Like `git status`, git-cl does not list ignored files.
- The file has no changes and is in no changelist. Only files in a changelist are shown without changes, as `[  ]`.

#### Can I add a submodule to a changelist?

No. A submodule is a separate repository, and changelists contain files only, just as they never contain directories. To group files inside a submodule, run git-cl in the submodule itself; it keeps its own changelists there. To record a new commit of the submodule in this repository, use plain Git: `git add <submodule>` and `git commit`.

`git cl branch` ignores uncommitted changes inside a submodule, because they belong to the submodule's own repository. A new commit in the submodule does stop it, as it would otherwise move to the new branch unnoticed.

#### What if git-cl reports that cl.json cannot be used?

git-cl stops when `.git/cl.json` or `.git/cl-stashes.json` is damaged, for example after editing it by hand, so that it does not overwrite the file and lose your changelists. Repair the file, or move it aside as the error message suggests, for example:

```
mv .git/cl.json .git/cl.json.broken
```

git-cl then starts without changelists; your files are not affected. If you move `cl-stashes.json` aside, git-cl forgets its stashed changelists, but their changes stay in `git stash list`.

#### How do I check which version of git-cl is installed?

Run:

```
git cl --version
```

This prints `git-cl` followed by the installed version number. [git cl help](#29-getting-help-from-the-command-line) shows it as well. It is useful when [reporting a bug](https://github.com/BHFock/git-cl/issues/new?template=bug_report.md) or checking whether you have the [latest release](https://github.com/BHFock/git-cl/releases/latest).

[↑ Back to top](#git-cl-a-git-subcommand-for-changelist-management)

## 6. Command Summary

### 6.1 Command Summary Table

**Note:** Many commands have short aliases (shown in "Alias" column) for faster typing.

| Task                            | Command                                                   | Alias         | 
| ------------------------------- | --------------------------------------------------------- | ------------- |
| Add files to a changelist       | `git cl add <name> <files...>`                            | `git cl a`    |
| View grouped status             | `git cl status [<name>...] [--path <path>]... [--include-no-cl] [--no-untracked] [--no-color]` | `git cl st`, `git cl s` |
| Show diff for changelist(s)     | `git cl diff <name1> [<name2> ...] [--staged \| --both]`  |               |
| Stage a changelist              | `git cl stage <name>... [--delete]`                       |               |
| Unstage a changelist            | `git cl unstage <name>... [--delete]`                     |               |
| Commit with inline message      | `git cl commit <name>... -m "Message" [--keep]`           | `git cl ci`   |
| Commit using message from file  | `git cl commit <name>... -F message.txt [--keep]`         |               |
| Revert changelist to HEAD       | `git cl checkout <name>... [--force] [--delete]`          | `git cl co`   |
| Remove files from changelists   | `git cl remove <file1> <file2> ...`                       | `git cl rm`, `git cl r` |
| Delete changelists              | `git cl delete <name1> <name2> ...` or `git cl delete --all` | `git cl del`  |
| Rename or merge a changelist    | `git cl move <name> <target>`                             | `git cl mv`   |
| Prune stale entries             | `git cl prune [--dry-run] [--quiet] [--exit-code]`        |               |
| Stash a changelist              | `git cl stash <name>` or `git cl stash --all`            | `git cl sh`   |
| Unstash a changelist            | `git cl unstash <name> [--force]` or `git cl unstash --all` | `git cl us`   |
| Create branch from changelist   | `git cl branch <name> [<branch>] [--from <base>]`         | `git cl br`   |
| Show help                       | `git cl help` or `git cl -h`                              |               |

### 6.2 Git Status Code Reference

`git cl status` uses standard Git status codes — shown as two-character prefixes (e.g. `[M ]`, `[??]`).

#### Common Status Codes

| Code   | Status                 | Description                                         |
|--------|------------------------|-----------------------------------------------------|
| `[??]` | Untracked              | New file, not yet tracked by Git                   |
| `[M ]` | Staged                 | Change staged and ready to commit                  |
| `[ M]` | Unstaged               | Change made but not yet staged                     |
| `[MM]` | Mixed                  | Staged change with additional unstaged modification|
| `[A ]` | Added                  | New file added and staged                          |
| `[AM]` | Added + Modified       | File added and then further modified               |
| `[D ]` | Deletion (staged)      | File deletion staged, or old path of a rename      |
| `[ D]` | Deletion (unstaged)    | File deleted but not yet staged                    |
| `[R ]` | Renamed                | File renamed and staged                            |
| `[RM]` | Renamed + Modified     | Renamed and then modified before staging           |
| `[UU]` | Unmerged (conflict)    | Both sides modified; resolve before staging        |

#### Additional Codes

These are rarer, but `git cl status` shows them as well:

| Code   | Description                                                                 |
| ------ | --------------------------------------------------------------------------- |
| `[ T]` | Type change, for example a file replaced by a symbolic link (`[T ]` once staged) |
| `[MD]` | Change staged, then the file deleted in the working directory (`[AD]` for a new file) |
| `[ A]` | Marked with `git add -N` (intent to add): Git knows the file, but its content is not staged yet |
| `[  ]` | No changes — the file is in a changelist but has nothing to stage or commit |
| `[XX]` | Missing — the file is in a changelist but does not exist (git-cl only)      |

Both `[  ]` and `[XX]` entries can be removed with [git cl prune](#33-prune-stale-entries).

#### Colour Key

| Colour   | Meaning                       |
|---------|-------------------------------|
| Green   | Staged changes (`[M ]`, `[A ]`)|
| Red     | Needs attention: unstaged changes (`[ M]`, `[ D]`) or merge conflicts (`[UU]`, `[AA]`, …) |
| Magenta | Both staged and unstaged (`[MM]`, `[AM]`)|
| Blue    | Untracked (`[??]`)            |

You can disable colour output with:

```
git cl status --no-color
```

or set `NO_COLOR=1` in your environment. Colour is also off when the output goes to a pipe or a file, and in terminals that report `TERM=dumb`, such as the Emacs shell.

See also: [Git status documentation](https://git-scm.com/docs/git-status)


[↑ Back to top](#git-cl-a-git-subcommand-for-changelist-management)
