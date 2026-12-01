# git-cl Design Notes

[git-cl](https://github.com/BHFock/git-cl) is a Git subcommand for managing named changelists within a Git working directory. It allows grouping files into changelists before staging or committing. The main design goal is to help review code changes with [git cl status](tutorial.md#22-view-status-by-changelist), but the functionality also supports [stashing](tutorial.md#31-stash-and-unstash-changelists) and [branching](tutorial.md#32-create-a-branch-from-a-changelist) based on changelists.

This document describes the design of `git-cl` to help future maintenance.

## Table of Contents

- [Conceptual Model](#conceptual-model)
- [Technical Architecture](#technical-architecture)
  - [Code and Data Organisation](#code-and-data-organisation)
  - [Runtime Behaviour](#runtime-behaviour)
  - [Security and Safety](#security-and-safety)
- [Core Algorithms](#core-algorithms)
  - [Path Resolution Algorithm](#path-resolution-algorithm)
  - [Git Status Parsing](#git-status-parsing)
  - [Stash Categorisation Rules](#stash-categorisation-rules)
  - [Only the Changelist's Files Are Unstashed](#only-the-changelists-files-are-unstashed)
  - [Unstash Conflict Detection](#unstash-conflict-detection)
  - [Branching Workflow](#branching-workflow)
  - [Platform Considerations](#platform-considerations)
  - [Performance Considerations](#performance-considerations)
- [Design Decisions FAQ](#design-decisions-faq)

## Conceptual Model

[git-cl](https://github.com/BHFock/git-cl) adds a layer of changelist metadata alongside Git’s staging and commit mechanisms. While Git’s index reflects staged changes, changelists records logical groupings of files regardless of their Git status. This separation allows changelists to persist across staging, stashing, and branching.

The changelist layer supports intentional workflows: grouping related changes for review, isolating work before staging, and enabling targeted operations without relying on Git’s index or history. By decoupling file organisation from Git’s internal state, [git-cl](https://github.com/BHFock/git-cl) offers a stable and portable way to manage work-in-progress.

git-cl operates at the file level — it groups whole files by intent, not hunks or patches. Patch-level editing is intentionally left to other Git tools.

## Technical Architecture

### Code and Data Organisation

#### File Structure 

Changelists, created with [git cl add](tutorial.md#21-add-files-to-a-changelist), are stored in `.git/cl.json`. The human readable [JSON](https://en.wikipedia.org/wiki/JSON) format allows easy review of how changelists are stored. For example this `git cl st` (executed from the folder `~git-cl_test/folder1`): 

```
list1:
  [  ] ../LICENSE
  [ M] ../README.md
list2:
  [A ] file1.txt
```

is stored in `.git/cl.json` as 

```
{
  "list1": [
    "LICENSE",
    "README.md"
  ],
  "list2": [
    "folder1/file1.txt"
  ]
}
```


Storing `cl.json` in `.git/` allows moving the repository locally while keeping changelists intact, because file paths in `cl.json` are stored relative to the repository root. Changelists contain files only: `git cl add` rejects directories (see [Files, not directories](tutorial.md#files-not-directories)). `git cl st` displays paths relative to the current working directory. The details of how these paths are transformed for display or Git operations are described in the [Path Resolution Algorithm](#path-resolution-algorithm) section.

`.git/cl.json` is not part of the Git history. This keeps changelists as a "pre-staging" layer separate from Git's version control.
  
[Stash](tutorial.md#31-stash-and-unstash-changelists) metadata is stored in `.git/cl-stashes.json`. This keeps the stashes separate from the changelist files and allowed an implementation of the more advanced `git cl stash` and `git cl unstash` without impacting the implementation of the basic functions.

Using `git cl stash list2` in the above example removes `list2` from `.git/cl.json` but adds the following stash metadata to `.git/cl-stashes.json`:

```
{
  "list2": {
    "stash_ref": "stash@{0}",
    "stash_message": "git-cl-stash:list2:20250814_071516",
    "files": [
      "folder1/file1.txt"
    ],
    "timestamp": "2025-08-14T07:15:16.948160",
    "source_branch": "main",
    "file_categories": {
      "unstaged_changes": [],
      "staged_additions": [
        "folder1/file1.txt"
      ],
      "untracked": [],
      "deleted_files": []
    },
    "stash_commit": "8c1d0e3f6a2b4c5d7e9f0a1b2c3d4e5f6a7b8c9d"
  }
}
```

Note that `.git/cl-stashes.json` only contains changelist metadata - the actual file contents are stored in Git's native stash mechanism (accessible via [git stash list](https://git-scm.com/docs/git-stash#Documentation/git-stash.txt-listlog-options)). The `stash_commit` field connects git-cl's metadata to the underlying Git stash entry, enabling coordinated restoration of both file changes and changelist structure. The commit hash identifies the stash exactly; `stash_ref` is only a hint, because the reference shifts (`stash@{0}` becomes `stash@{1}`) whenever another stash is pushed. The message is not unique either: worktrees of one repository share the stash list, so a changelist of the same name stashed in another worktree within the same second gets the same message. Records written by git-cl 1.6.4 and earlier have no `stash_commit`; for them, git-cl falls back to the full stash message.

Both `cl.json` and `cl-stashes.json` are written atomically: the new contents are written to a temporary file in `.git/` and then renamed over the target via `os.replace()`. This ensures that if the process is interrupted mid-write, the original file is left intact rather than truncated.

When reading, both files are checked for valid JSON and for the structure git-cl relies on: `cl.json` must map names to lists of file paths, and each record in `cl-stashes.json` needs a `stash_ref` and a `files` list. If a file is damaged, git-cl stops with exit code 1 instead of continuing with empty data, because the next save would otherwise overwrite the file and lose its content. An empty file counts as no data.

#### Metadata Compatibility

Editors and other tools may read and write the metadata files directly; the [VS Code extension](https://github.com/WayLit/git-cl-vscode) does both. git-cl therefore treats the file format as an interface:

- **Location:** both files are stored in the directory returned by `git rev-parse --git-dir`. In a linked worktree this is `.git/worktrees/<name>/`, not the main `.git/` directory (see [Do changelists work with Git worktrees?](#do-changelists-work-with-git-worktrees)).
- **`cl.json`:** an object mapping changelist names to lists of file paths, relative to the repository root, with `/` as separator.
- **`cl-stashes.json`:** an object mapping changelist names to stash records. git-cl requires `stash_ref` (string) and `files` (list of paths), and checks the types of the optional `stash_commit` (string) and `file_categories` (lists of paths) when they are present. It uses `stash_commit` and `stash_message` to find the stash, `file_categories.untracked` to unstage files that were untracked when stashed, and `source_branch` and `timestamp` for messages. Other fields and categories are ignored.
- **Additions only:** new releases may add optional fields. Existing fields keep their meaning, and records without a newer field keep working. Removing a field or changing its meaning would require a new major version.
- **Unknown fields are kept:** git-cl does not remove fields it does not know when it rewrites a record. Tools that write the files should do the same.
- **Damaged files are not overwritten:** if a file is not valid JSON or lacks a required field, git-cl stops rather than replacing it (see above).

Format history:

| Version | Change |
|---------|--------|
| 1.6.4 | Both files are checked when read; damaged files stop git-cl instead of being overwritten. |
| 1.6.5 | New optional field `stash_commit` in stash records: the commit hash of the Git stash, which identifies it exactly. Records without it, for example from earlier versions or other tools, are still found by `stash_message`. |

#### Code Structure

The code is organised in a single file for simple installation. Code navigation is facilitated by clear section headers that group related functionality.

##### `# INTERNAL UTILITIES`

Utility functions needed to keep the CLI functions at reasonable length use the name convention `clutil_function_name` and are stored together at the beginning of the script in the `INTERNAL UTILITIES` section.

##### `# BRANCH WORKFLOW UTILITIES`

Utility functions only used by the `cl_branch` function are grouped in this section. These functions break down `cl_branch` into manageable components to maintain code readability and reduce complexity.

##### `# CLI COMMANDS`

This section includes the definition of the main functions callable in git-cl. The functions provide interactions with the changelist metadata and the git repository.

| Changelist Command Function | Tutorial                                                  | Type of Command                  |
|-----------------------------|-----------------------------------------------------------|----------------------------------|
| `cl_add`                    | [cl add](tutorial.md#21-add-files-to-a-changelist)        | Changelist Organisation Commands |
| `cl_remove`                 | [cl rm](tutorial.md#26-remove-files-from-changelists)     |                                  |
| `cl_move`                   | [cl mv](tutorial.md#34-rename-or-merge-changelists)       |                                  |
| `cl_delete`                 | [cl del](tutorial.md#27-delete-changelists)               |                                  |
| `cl_prune`                  | [cl prune](tutorial.md#33-prune-stale-entries)            |                                  |
| `cl_status`                 | [cl st](tutorial.md#22-view-status-by-changelist)         | Display Commands                 |
| `cl_diff`                   | [cl diff](tutorial.md#23-diff-a-changelist)               |                                  |
| `cl_stage`                  | [cl stage](tutorial.md#stage-a-changelist)                | State Changing Commands          |
| `cl_unstage`                | [cl unstage](tutorial.md#unstage-a-changelist)            |                                  |
| `cl_checkout`               | [cl co](tutorial.md#28-checkout-a-changelist)             |                                  |
| `cl_commit`                 | [cl ci](tutorial.md#25-commit-a-changelist)               |                                  |
| `cl_stash`                  | [cl stash](tutorial.md#stash-a-changelist)                | Advanced Workflow Commands       |
| `cl_unstash`                | [cl unstash](tutorial.md#unstash-a-changelist)            |                                  |
| `cl_branch`                 | [cl br](tutorial.md#32-create-a-branch-from-a-changelist) |                                  |

##### `# MAIN ENTRY POINT`

This section includes the `main` function which serves as the entry point. It uses [argparse](https://docs.python.org/3/library/argparse.html) to define the user interface for subcommands like add, status, commit, branch, etc.

This section also includes the definition of the command-line help, shown by `git cl help` and `git cl <command> -h`. The man page [docs/man/git-cl.1](https://github.com/BHFock/git-cl/blob/main/docs/man/git-cl.1) is generated from this help by `docs/man/generate.sh` and installed with the PyPI package, so that `git help cl` can show the same text; the test suite checks that it is up to date.

### Runtime Behaviour

#### Concurrency and Locking

`git-cl` uses platform-specific file locking (fcntl on Unix, msvcrt on Windows) to lock metadata files, so that a file is never read while another git-cl process is writing it. The lock covers each read and each write, not a whole command, so two git-cl commands running at the same time can still overwrite each other's changes. It is designed for single-user interactive use rather than shared accounts or scripts.

`clutil_file_lock` implements a [context manager](https://book.pythontips.com/en/latest/context_managers.html) that creates temporary `.lock` files (e.g., `cl.json.lock`) with exclusive locks. All metadata read/write operations are wrapped in these locks, with automatic cleanup on exit or exception.

#### Error Handling and Exit Codes

`git-cl` follows Git's conventions so that it can be used in scripts and by integrations:

* **Exit codes** — `0` on success, `1` when a command fails, and `2` for invalid usage such as an unknown command or a missing argument (reported by `argparse` before any command runs). Every `cl_*` command function returns `True` or `False`, and `main()` turns this into the exit code.
* **Nothing to do is success** — a command that finds nothing to act on, such as `git cl stage` on a changelist without tracked files or `git cl prune` without stale entries, exits with `0`.
* **Opt-in result codes** — `git cl prune --exit-code` follows `git diff --exit-code`: `0` if there are no stale entries, `1` if there are, and `2` on error. Errors that would normally exit with `1` are mapped to `2` in `cl_prune()`, so that a script can tell "stale entries found" apart from a failure.
* **Partial failure is failure** — commands that take several names or paths (`add`, `remove`, `delete`, `diff`, `checkout`) still handle the valid ones, but exit with `1` if any of them was rejected, as `rm` does for a missing file. Commands that change Git state across several changelists (`stage`, `unstage`, `commit`) change nothing at all if one name is missing.
* **Streams** — regular output goes to `stdout`. Errors, warnings and the hints that belong to them go to `stderr` via `clutil_print_error()`. Warnings alone do not change the exit code.
* **Text output is for people** — the wording of messages and the layout of `git cl status` may change in any release. Scripts and integrations should rely only on exit codes and on the metadata files (see [Metadata Compatibility](#metadata-compatibility)).

A few helpers terminate execution immediately on fatal errors, such as running outside a Git repository, using [sys.exit()](https://docs.python.org/3/library/sys.html#sys.exit), ensuring no partial metadata changes are written.

#### Command Categories and Git State

`git-cl` commands fall into three categories based on what they touch:

* **Metadata-only** (`add`, `remove`, `move`, `delete`, `prune`) — modify `cl.json` (and, for `prune`, `cl-stashes.json`) without affecting Git state.
* **Read-only** (`status`, `diff`) — inspect Git state but do not modify it.
* **State-mutating** (`stage`, `unstage`, `commit`, `stash`, `unstash`, `checkout`, `branch`) — call Git commands that change repository state.

This distinction matters during unresolved merges. State-mutating commands detect merge-conflict status codes (`UU`, `AA`, `DD`, `AU`, `UA`, `DU`, `UD`) and refuse cleanly with a message pointing at manual resolution, and at `git commit` or `git merge --abort` when a merge is in progress. Conflicts can also come from `git cl unstash` or `git stash apply`, where there is no operation to complete or abort. Without this guard, the underlying Git calls would either fail with cryptic errors or, worse, proceed with partial operations that leave the repository in an unclear state.
Metadata-only commands are deliberately exempt: a user mid-merge may legitimately want to reorganise changelists — for example, to pull a conflicted file out of a changelist so they can resolve it separately. Read-only commands surface conflicts in their output rather than refusing.

### Security and Safety

`git-cl` implements multiple security layers to protect against malicious input and filesystem vulnerabilities whilst maintaining safe operation across different environments.

#### Path Safety and Traversal Protection

All user-provided file paths undergo strict validation through `clutil_sanitize_path()`:

- **Directory traversal prevention** - Rejects `../../../etc/passwd` style attacks through path resolution
- **Repository boundary enforcement** - Ensures paths remain within the Git repository using `Path.relative_to(git_root)`
- **Dangerous character filtering** - Blocks `;`, `|`, `&`, backticks, `$`, newlines, and null bytes
- **Path normalisation** - Converts to absolute paths, then repo-relative for consistent storage
- **Symbolic links are not followed** - Like Git, git-cl treats a symlink as a file of its own. `clutil_resolve_file()` resolves only the directories before the last path component, so `link.txt` stays `link.txt` instead of becoming its target. A symlink to a directory, to a file outside the repository or to a missing file is therefore a valid file path. Symlinked directories earlier in the path are resolved, because Git does not accept paths beyond a symlink

#### Input Validation

Beyond path safety, all user inputs are validated:

- **Changelist names** - `clutil_validate_name()` restricts to alphanumeric characters, hyphens, underscores, and dots
- **Git reserved words** - Prevents conflicts with `HEAD`, `FETCH_HEAD`, `index`, etc.
- **Commit message files** - `clutil_read_commit_message_file()` enforces 64KB size limits
- **Length restrictions** - Changelist names capped at 100 characters

#### Control Characters in Output

File names can contain control characters such as ESC, which a terminal reads as the start of a command: to move the cursor, clear the screen or set the window title. Such names can come from a cloned repository, an unpacked archive or a metadata file edited by hand or by another tool. Printed as they are, they could hide or fake parts of the output.

git-cl therefore escapes control characters (C0, DEL and C1) in everything it prints, in the form `git status` uses: `\t`, `\n` and similar for common ones, the octal value of each byte for the others (`\033` for ESC). Non-ASCII letters are shown as they are.

- **Where** - `main()` wraps `sys.stdout` and `sys.stderr` in `ClutilEscapingStream`, so every message is covered, including those of argparse. Only the newlines of git-cl's own messages are kept
- **Coloured status lines** - `clutil_format_file_status()` escapes the path itself, and `clutil_print_status_line()` writes the line without escaping it again, so that the colour codes still work
- **Output of Git** - Commands that Git writes to the terminal directly, such as `git diff` in `git cl diff`, are left to Git, which quotes such names itself
- **Hints** - A suggested command such as `git cl rm '<path>'` shows the escaped name as well, so for such a file it cannot be copied as it is. In Bash, `$'…'` quoting turns the escapes back into the characters: `git cl rm $'clear\033[2J.txt'`

#### Filesystem and Git Safety

Operations use defensive programming patterns:

- **Atomic metadata updates** - `clutil_file_lock()` provides exclusive access with automatic cleanup
- **Rollback capabilities** - If a stash cannot be recorded, its changes are put back first, and the Git stash is dropped only once they are restored
- **Non-destructive checkout** - `git cl checkout` reverts only files that exist in HEAD. Untracked and newly added files are never deleted, because their content is stored nowhere else; they are skipped with a warning
- **Command injection prevention** - Uses `subprocess.run()` with list arguments, never shell strings
- **Safe argument handling** - All paths passed to Git are pre-validated

#### Security Limitations

`git-cl` targets single-user interactive use with intentional limitations:

- **Single-user file locking** — Uses `fcntl` (Unix) / `msvcrt` (Windows); unsuitable for shared accounts or concurrent automation
- **Local threat model** - Assumes trusted Git repository and filesystem
- **No cryptographic validation** - JSON metadata lacks signatures or checksums

The security model prioritises preventing common accidents and basic attacks whilst maintaining simplicity for typical single-developer workflows.

## Core Algorithms

### Path Resolution Algorithm

File paths in `git-cl` need to work consistently whether you're in a subdirectory or the repository root, and whether the repository is moved between machines. The path resolution system handles this by maintaining three distinct representations throughout the codebase:

- **Repo-root relative** - stored in `.git/cl.json` (e.g., `src/main.py`)
- **CWD relative** - used for Git commands and display (e.g., `../src/main.py`)
- **Absolute** - used for internal validation and checks

#### Key Functions:

- `clutil_sanitize_path()` - validates user input and converts to repo-root relative format for storage
- `clutil_match_case()` - uses the spelling Git knows for a path typed in another case, when Git ignores case
- `clutil_format_file_status()` - converts stored paths to CWD-relative format for display

#### Conversion Pipeline:

**1. Input Validation** - `clutil_sanitize_path()` takes user-provided paths, resolves relative components (like ../), ensures they're within the Git repository, and rejects dangerous characters.

**Case Matching** - On case-insensitive file systems (usually macOS and Windows), Git sets `core.ignorecase` to true, and `readme.md` opens the file `README.md`. Git still compares paths case-sensitively in `git status`, diffs and pathspecs, so an entry stored as `readme.md` would never match the file. When `core.ignorecase` is true, `git cl add` therefore stores the spelling Git knows (tracked, changed or already stored paths), or else the spelling on disk, via `clutil_match_case()`. `git cl remove` matches the stored entries the same way. With `core.ignorecase` false, `git-cl` does not look for another spelling.

**2. Storage Normalisation** - The system converts all validated paths to repo-root relative format using [Path.relative_to](https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.relative_to)(git_root).[as_posix()](https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.as_posix) before storing in `.git/cl.json`.

**3. Display Conversion** - `clutil_format_file_status()` converts stored repo-root relative paths back to CWD-relative paths using `os.path.relpath()` for user display and Git command compatibility.

**Literal Pathspecs** - Git reads paths after `--` as pathspecs, in which `*`, `?` and `[` are wildcards and a leading `:` starts pathspec magic. A changelist entry `[ab].txt` would otherwise also stage, stash or commit `a.txt`. `clutil_literal_pathspecs()` therefore adds the `:(literal)` prefix to every stored path that `git-cl` passes to Git. The prefix applies to each path only; the global `--literal-pathspecs` option would also reach Git hooks run by `git cl commit` through the environment.

This three-stage approach ensures repository portability (paths work regardless of where the repo is moved) while maintaining compatibility with standard Git commands that expect CWD-relative paths

### Git Status Parsing

Git's `status --porcelain` output needs to be transformed into changelist-grouped display. The transformation has four stages: collection, parsing with filtering, changelist grouping, and display formatting.

`clutil_get_git_status` runs `git status --porcelain -z`, with `--untracked-files=all` when untracked files are included and `--untracked-files=no` when they are not (for example `git cl status --no-untracked`), and returns one entry per file: the two-character status code, the path and, for a rename or copy, the original path. The `-z` form gives paths exactly as they are, separated by NUL bytes; without it, Git quotes paths with spaces and writes non-ASCII characters such as umlauts as octal escapes, so they would not match the paths stored in changelists. `clutil_get_file_status_map` then maps each path to its status code. For a rename, the new path gets the rename status and the original path is recorded as a staged deletion (`D `), as it is in the index. Paths are converted to repository-root-relative form using `Path.relative_to(git_root).as_posix()` for consistent internal representation, and the result is returned as a `dict[str, str]` mapping paths to status codes.

Every status code is kept, as `git status` reports it. Up to version 1.6.x, codes were filtered against an allowlist of common states and merge conflicts, and rare codes such as type changes (`T `), `MD` or intent-to-add (` A`) were only shown with `--all`. That made a file in a changelist with such a code look unchanged (`[  ]`) or missing (`[XX]`), while `git cl prune` and `git cl stage`, which always used every code, treated it correctly. Version 1.7.0 removed the filter; `--all` is still accepted and has no effect.

`cl_status` iterates through loaded changelists, looks up each file's status in the map, and passes it to `clutil_format_file_status` for display. The formatter converts repo-relative paths back to current-working-directory-relative using `os.path.relpath()`, applies colour, and returns a string with the `[XX]` status prefix.

The colour rules are:

- `??` — blue (untracked)
- Staged-only (`X `) — green (ready to commit)
- Unstaged-only (` X`) — red (working-directory changes)
- Merge conflict (`UU`, `AA`, etc.) — red (blocking state, matches git's own convention)
- Mixed staged+unstaged (`XX`, for example `MM` or `AM`) — magenta (both staged and unstaged changes in the same file)

The merge-conflict branch sits at the top of the colour-selection chain in `clutil_format_file_status`. Without that placement, codes like `AA` would fall through to the mixed branch and render magenta like an ordinary file with staged and unstaged changes, hiding that it actually needs resolving.

If the `colorama` module isn't available, the formatter falls back to plain text via dummy colour objects, so output works uncoloured rather than failing.

### Stash Categorisation Rules

`git cl stash` will only stash files that `git stash push` can actually handle. Categorising files up front, before any Git command runs, means failures are reported against the changelist rather than surfacing as cryptic errors from a half-completed stash.

`clutil_categorize_files_for_stash` checks each file's Git status and sorts it into one of these buckets:

| Git status                                                | Stashable?    |
|----------------------------------------------------------|---------------|
| Unstaged changes (modified/deleted in working directory) | stashable     |
| Staged additions (newly added to index)                  | stashable     |
| Untracked files (if explicitly in changelist)            | stashable     |
| Staged modifications (only staged changes, no unstaged)  | not stashable |
| Clean files (no changes)                                 | not stashable |

Files must have unstaged changes, be newly added to the index, or be untracked (but explicitly included in the changelist) to be stashable. This matches `git stash push` behaviour, which cannot stash files that only have staged modifications without unstaged changes.

### Only the Changelist's Files Are Unstashed

`git stash push -- <paths>` limits the working-tree changes to the given paths, but it records the whole index: files outside the changelist that were staged at the time are part of the stash as well. Applied as it is, the stash would bring these staged changes back, for example a file deleted since then, or a conflict in a file that another changelist has staged again. `clutil_stash_for_files()` therefore builds a copy of the stash, with the same parent commits, in which every file outside the changelist is as in the commit the stash was made on. `git cl unstash` applies this copy and then drops the real stash. Stashes made by earlier versions are handled the same way. If the copy cannot be built, the stash is applied as it is.

### Unstash Conflict Detection

Unstashing a changelist needs to distinguish file states that genuinely block `git stash apply` from states that merely look concerning but are fine. Being too conservative here would make unstash refuse in cases where it would actually succeed; being too permissive would let users hit cryptic Git errors mid-operation.

`clutil_check_unstash_conflicts_optimized` performs this check using a lookup table (`UNSTASH_STATUS_ANALYSIS`) keyed on the two-character status code. Real blocking conflicts are untracked files at the target path (which would be overwritten by the stash restoration) and working-directory modifications or deletions (which would conflict with the stashed changes). Staged changes and clean files are safe — the stash applies on top without collision. Missing files are treated as ideal: the stash will restore them with no conflict at all.

With `--force`, this check is skipped, and `git stash apply` itself decides; it still refuses to overwrite changes it would lose. When conflicts are detected, `clutil_suggest_workflow_actions` produces context-specific advice — for example, suggesting `git checkout -- <file>` for working-directory modifications or `git rm` for files deleted in the working directory. The suggestions are tailored to the stash→branch→unstash workflow that `cl_branch` automates, since that's where most unstash operations happen in practice.

### Branching Workflow

`cl_branch` automates the stash→branch→unstash sequence in a single operation, so users can move a changelist to its own branch without manually coordinating the three steps.

Before stashing anything, the command performs these safety checks. `clutil_validate_changelists_stashable` checks that every active changelist can be stashed, not only the target one, because all of them are stashed; with more than one changelist it also refuses files with staged changes, since a path-limited stash records the whole index and would carry them into every stash. `clutil_validate_branch_preconditions` ensures the target changelist exists and is active (not already stashed). `clutil_check_branch_exists` refuses if a branch with the target name already exists, and `git check-ref-format --branch` rejects names that Git would not accept. The repository needs at least one commit. `clutil_check_unassigned_changes` detects uncommitted changes that aren't assigned to any changelist, including a submodule that points to a new commit, and aborts with an error. Only changelists are stashed, so unassigned changes would otherwise be carried onto the new branch and mix unrelated work into it. Untracked files and uncommitted changes inside a submodule do not stop it.

Once the checks pass, `clutil_stash_all_changelists` stashes every active changelist (including the target), leaving a clean working directory. `clutil_create_branch` creates and checks out the new branch from the specified base, or from the current HEAD if `--from` wasn't given. `clutil_unstash_changelist` then restores only the target changelist onto the new branch. The other changelists stay stashed and can be restored later with `git cl unstash`.

If branch creation or the final unstash fails, `clutil_handle_branch_creation_failure` attempts to restore all stashed changelists by calling `cl_unstash --all --force`. This isn't a perfect rollback — if the failure happened after the branch checkout, the restoration lands on the new branch rather than the original one — but it avoids leaving changelists stranded in the stash with no obvious recovery path. Partial failures are reported for manual cleanup.

#### Example

Starting on `main` with two changelists:

```
feature-a  (5 files)
bugfix     (3 files)
```

After `git cl branch feature-a`:

```
main:       feature-a and bugfix both stashed
feature-a:  feature-a unstashed, ready for development
```

The other changelists are available via `git cl unstash` whenever needed.

### Platform Considerations

#### Path Handling Differences
`git-cl` normalises all paths to forward slashes (Git standard) via `.as_posix()` for consistent storage across platforms. The [pathlib.Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) module abstracts away OS-specific path handling differences.

#### Terminal Colour Detection  
Colour output depends on [colorama](https://pypi.org/project/colorama/) for cross-platform compatibility. The implementation gracefully degrades to plain text when colour support is unavailable.

#### File Locking Differences
Uses `fcntl` on Unix and `msvcrt` on Windows for metadata locking. On Unix, `fcntl.flock` blocks indefinitely; on Windows, `msvcrt.locking` retries for approximately ten seconds before raising an error. Both are advisory locks suitable for single-user interactive usage, where race conditions are unlikely.

### Performance Considerations

#### Large Repository Handling
`git-cl` has been tested with repositories containing ~250k lines of code across ~1600 files without performance issues. The design avoids loading entire repository state into memory, instead relying on `git status --porcelain` for file state queries and processing changelists incrementally.

#### Memory Usage Patterns
Memory usage scales with the number of files in active changelists rather than total repository size. Metadata is stored in lightweight JSON files and loaded only when needed. The largest memory consumers are Git subprocess calls and status parsing, which are handled efficiently by the standard library.

#### Git Command Optimisation

Leverages Git's native commands (`git status`, `git stash`, etc.) rather than reimplementing Git functionality. File operations are batched where possible (e.g., `git add` with multiple files) to minimise subprocess overhead. Within commands that iterate over changelist files, the result of `git status --porcelain` is fetched once and reused rather than re-queried per file.

## Design Decisions FAQ

### Why store metadata in .git/ instead of tracked files?
- Keeps changelists separate from version control as a "pre staging area"
- Survives repository moves while staying private to local development

### Why use a single file instead of a Python package?
- Zero-dependency installation and easy deployment
- Self-contained for air-gapped systems
- Easy to vendor into other projects

The single-file structure is preserved deliberately in future refactoring.

### Why JSON for metadata storage?
- Human readable with native [Python support](https://docs.python.org/3/library/json.html) for read and write operations
  
### Why relative paths in cl.json?
- Repository portability (can move anywhere)
- Works regardless of mount points
- Consistent with Git's internal path handling

### Why fcntl/msvcrt locking instead of Git's index locking?
- Simpler implementation using platform-native advisory locks
- Independent of Git's internal mechanisms
- Sufficient for single-user interactive use case

### Why use argparse instead of a more modern CLI framework?
- Part of Python standard library with automatic help generation
- Sufficient for git-cl's simple command structure

### Do changelists work with Git worktrees?

Each worktree maintains its own independent set of changelists. This follows naturally from how `git rev-parse --git-dir` works: in a linked worktree it returns a worktree-specific path inside `.git/worktrees/<name>/` rather than the main `.git/` directory, so cl.json is stored and read independently per worktree. Changelists created in one worktree are not visible in another, which is consistent with worktrees representing separate working contexts on separate branches.

