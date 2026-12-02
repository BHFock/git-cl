# git-cl: A Pre-Staging Layer for Organising Changes in Git

Björn Hendrik Fock

## Abstract

git-cl is a command-line tool that brings changelist support to Git. It introduces a pre-staging layer — a persistent, metadata-driven abstraction between the working directory and Git's staging area — that allows developers to partition modified files into named groups before staging or committing. Changelists persist across sessions, can be stashed and restored as a group, and can be promoted to dedicated branches. Because each file belongs to at most one changelist, changelists can also serve as the stages of a lightweight review process. The tool stores its state in a local JSON file within the `.git` directory, requires no external dependencies beyond Python and Git, and integrates transparently with existing Git workflows. This paper presents a conceptual model for intent-based pre-staging in Git, describes the design and implementation of git-cl, introduces review stages as an application of this model, and discusses how file-level changelist organisation complements Git's existing mechanisms.

**Availability:** git-cl is freely available at [https://github.com/BHFock/git-cl](https://github.com/BHFock/git-cl) under the BSD-3-Clause licence and archived on Zenodo with DOI: [10.5281/zenodo.18722077](https://doi.org/10.5281/zenodo.18722077).

## 1. Introduction

A developer's workflow is seldom linear. Practitioners frequently work on multiple concerns simultaneously — a feature, a bug fix, a refactoring — within the same working directory. Git provides the staging area to prepare commits, but it is fundamentally a single, unnamed preparation state. There is no native mechanism to persistently organise multiple concurrent changes into named groups before they enter the commit history.

Centralised version control systems addressed this earlier. Subversion’s changelists allowed developers to associate modified files with named groups, functioning as lightweight organisational labels — sticky notes for changed files — that persisted until commit. Developers migrating from Subversion or Perforce to Git gained powerful branching and merging but lost this grouping mechanism. No native Git feature has since replaced it.

This paper presents git-cl, a command-line tool that introduces a pre-staging layer to Git. By allowing developers to partition their working directory into named changelists that persist across sessions, git-cl supports organising work by intent before staging or committing. Changelists can be stashed and restored as a group, promoted to dedicated Git branches, and used as the stages of a review before committing. The tool operates entirely through local metadata stored in `.git/cl.json`, requires no external dependencies beyond Python and Git, and integrates transparently with existing workflows.

The remainder of the paper is organised as follows. Section 2 reviews related approaches to managing concurrent changes in version control. Section 3 describes the design and implementation of git-cl. Section 4 illustrates key workflows and use cases. Section 5 discusses design trade-offs, availability, and future directions.

## 2. Related Work

The challenge of managing concurrent changes has been addressed at different stages of the version control workflow. This section reviews existing approaches — from changelist models in centralised systems, through Git's native mechanisms and post-commit cleanup tools, to IDE-based implementations — and situates git-cl among them.

### 2.1 Changelist Models in Other Version Control Systems

Subversion introduced changelists as a client-side feature that allows developers to associate modified files with named groups [1][2]. These groups act as local organisational filters that persist until commit, enabling developers to work on multiple logical tasks and commit them separately. Subversion changelists served as the primary model for git-cl, particularly the ability to provide structured pre-commit review by grouping files by intent. Because the feature is part of Subversion’s client tooling, it did not carry over when teams migrated to Git’s distributed model. Subversion 1.10 added a shelving feature that sets local changes aside on a named shelf; as of Subversion 1.14 it is still marked as experimental [3].

Perforce provides a more formal changelist model through numbered, server-managed pending changelists that track file groups throughout the development lifecycle [4]. The files of a pending changelist can be shelved with `p4 shelve`, which stores them on the server, where other users can also unshelve them [5]. While more powerful than Subversion's client-side approach, Perforce changelists are tightly integrated with its centralised server architecture and not transferable to Git's distributed model.

### 2.2 Native Git Mechanisms

Git offers several mechanisms that partially address the organisation of concurrent changes, though none provides persistent named grouping.

The *staging area* (index) allows selective preparation of commits, but supports only a single, unnamed state at a time. Once a commit is made, the organisational context is lost.

*git stash* [6] temporarily shelves uncommitted changes, but operates as an unnamed stack. A stash can be restricted to selected paths, but Git keeps no record of which files belong together, so the selection has to be repeated by hand. Stashing requires removing code from the working directory, disrupting the developer's working context. Retrieving a specific stash from a deep stack is cognitively taxing, and stashes carry no semantic label beyond an auto-generated message.

*git add --patch* [7] enables hunk-level staging, allowing developers to select individual changes within a file for the next commit. This is a powerful mechanism for producing atomic commits, but it operates retrospectively — the developer must reconstruct intent at commit time rather than recording it during development.

*git worktree* [8] allows multiple working directories linked to the same repository, each with its own checked-out branch. This enables genuinely parallel work, but at the cost of maintaining separate directory trees. For small, interleaved changes — a quick fix alongside a feature — a full worktree is often disproportionately heavyweight.

*Branches* are Git's primary model for isolating parallel work, and creating one is cheap. Switching between branches, however, requires a clean working directory, so uncommitted changes must first be committed or stashed. A branch also has to be chosen before work begins, often before the scope of a change is clear.

### 2.3 Post-Commit Cleanup

Rather than organising changes before committing, an alternative strategy is to commit freely and restructure history afterwards. *git rebase -i* [9] allows developers to reorder, squash, split, and edit commits after the fact. Combined with *git commit --amend* and *git commit --fixup* [10], whose fixup commits *git rebase --autosquash* folds into their targets, this enables powerful retrospective cleanup.

However, these tools place the organisational burden at the end of the workflow rather than distributing it throughout development. Rewriting history on shared branches carries risks, and interactive rebasing of complex histories demands careful attention. Post-commit cleanup and pre-staging organisation address different points in the workflow and can be used together.

### 2.4 GUI and IDE Implementations

The utility of changelists has been recognised by several integrated development environments. The JetBrains suite (IntelliJ IDEA, PyCharm) provides a "Changelists" feature that allows logical grouping of uncommitted changes within the IDE; changes can be assigned to changelists down to individual changed lines [11]. An entire changelist can also be shelved; the shelf is stored as a patch that is managed by the IDE and applied through it [12]. Various VS Code extensions attempt similar functionality.

However, these implementations are accessible only through their respective graphical interfaces. A developer who organises files into changelists within an IDE cannot access or manipulate those groupings from the command line. For workflows that rely on terminal-based Git usage — or that alternate between editors — this creates a fragmentation where changelist state depends on which tool is currently open.

git-cl addresses this by providing a CLI-native implementation whose metadata, stored in `.git/cl.json`, is accessible to any tool that can read a JSON file. This opens the possibility for IDE plugins to adopt the same metadata format, enabling a seamless experience across terminal and graphical interfaces.

### 2.5 Positioning of git-cl

git-cl occupies a distinct position among these approaches. It provides the named, persistent grouping of Subversion's changelists, adapted for Git's distributed model. It maintains organisational context across sessions — without requiring files to be committed to a branch, shelved in the stash, or separated into worktrees.

Setting a group of files aside as a whole is not unique to git-cl: Perforce and JetBrains IDEs offer this through shelving. What distinguishes git-cl is the combination: it builds on Git, works from the command line independently of any editor, and can promote a changelist to a branch. Unlike Perforce shelves, which are stored on the server, git-cl's stashes are kept in the local repository; sharing them is not part of its design. Table 1 summarises the key differences.

*Table 1: Comparison of approaches to managing concurrent changes*

| Approach | Granularity | Persistent groups | Named groups | Stash by group | Branch promotion | Interface | Editor-independent |
|---|---|---|---|---|---|---|---|
| SVN changelists | File | Yes | Yes | Experimental | No | CLI | Yes |
| Perforce changelists | File | Yes | Yes (numbered) | Yes | No | CLI/GUI | Yes |
| git stash | File or hunk | No | No | No | No | CLI | Yes |
| git add --patch | Hunk | No | No | No | No | CLI | Yes |
| git worktree | N/A | N/A | N/A | N/A | N/A | CLI | Yes |
| git rebase -i | N/A | N/A | N/A | N/A | N/A | CLI | Yes |
| JetBrains changelists | Line | Yes | Yes | Yes | No | GUI | No |
| **git-cl** | **File** | **Yes** | **Yes** | **Yes** | **Yes** | **CLI** | **Yes** |

## 3. Design and Implementation

Git traces intent through commits: each commit groups files deliberately and carries a message explaining why. But this intent is only recorded at the point of commitment. During active development — while changes are still in flux across multiple tasks — there is no native mechanism to declare which files belong together or why. git-cl introduces an intent layer before the commit: a persistent but mutable mapping from files to named purposes, stored alongside the working directory, where groupings can be declared, revised, and discarded as work evolves.

git-cl employs a sidecar metadata pattern. Rather than modifying Git's index or object database, the tool maintains state in human-readable JSON files within the `.git` directory, ensuring non-destructive and portable operation.

### 3.1 Metadata Architecture

git-cl uses two metadata stores: `cl.json` for active changelists and `cl-stashes.json` for stashed ones.

`cl.json` maps named changelists to lists of file paths relative to the repository root. This is the pre-staging layer where files are grouped before any Git operation. A typical `cl.json` might contain:

```json
{
  "feature-logic": ["src/core.py", "tests/test_core.py"],
  "config": ["io.nml", "physics.nml"]
}
```

Each file belongs to at most one changelist. Adding a file to a changelist removes it from any other, and the files of a stashed changelist cannot be assigned elsewhere until it is restored. Modified files that belong to no changelist are listed separately by `git cl status`.

`cl-stashes.json` stores metadata for stashed changelists, including the source branch, file categories, and the commit hash of the corresponding entry in Git's native stash list. The hash identifies the stash exactly, even when further stashes shift its position in the list. When a changelist is stashed, its entry moves from `cl.json` to `cl-stashes.json`; the actual file contents are held by Git's own stash mechanism. This separation ensures that git-cl's stash operations remain coordinated with Git's internal state rather than duplicating it.

Both files are stored inside `.git/` and are not version-controlled. All paths are stored relative to the repository root for portability — the repository can be moved without invalidating changelist metadata.

### 3.2 Design Principles

Four principles guided the implementation:

*Wrap, don't reimplement.* git-cl delegates all version control operations to native Git commands. Status detection uses `git status --porcelain -z`, stashing uses `git stash push`, and branch creation uses `git checkout -b`. This keeps the tool lightweight and ensures it benefits from Git's own correctness and performance.

*Single file, zero dependencies.* The entire implementation is a single Python script with no external dependencies beyond Python 3.9+ and Git. Besides installation from PyPI, this allows installation by downloading one file, making it suitable for restricted or air-gapped environments.

*Minimal footprint.* git-cl's own metadata is confined to two JSON files and is entirely separate from Git's object model. Organisational commands like `add`, `remove`, `move`, `delete`, `prune`, and `status` never alter the index, object database, or commit history. Commands that do alter Git state (`stage`, `commit`, `stash`, `branch`) delegate to native Git and behave exactly as their Git counterparts would. If the metadata files are deleted, the repository is unaffected; only the changelist groupings are lost.

*Fail safely.* Metadata files are written atomically and are never overwritten when they cannot be read. Commands that change Git state refuse to run during an unresolved merge, and `git cl branch` checks before it starts that every affected changelist can be stashed. When an operation of several steps fails part-way, git-cl restores the previous state where it can.

### 3.3 The Branch Workflow

The most architecturally involved feature is promoting a changelist to a dedicated Git branch via `git cl branch`. This automates a sequence that would otherwise require careful manual coordination:

1. All active changelists are stashed, creating a clean working directory.
2. A new branch is created and checked out.
3. Only the target changelist is restored on the new branch. Other changelists remain stashed and can be restored later.

Restoring a changelist brings back only the changes of its own files. Git's stash records the whole index, so a plain `git stash apply` would also restore files of other changelists that were staged at the time. git-cl therefore builds a copy of the stash in a temporary index that contains only the changelist's files, and applies that copy instead.

Figure 1 illustrates this workflow. If any step fails, git-cl attempts to restore all stashed changelists to their prior state, preventing partial corruption of the working directory.

<p align="center">
  <img src="git-cl_br.svg" alt="git-cl branch workflow: stash all changelists, create branch, selectively restore the target changelist" width="850"/>
</p>

*Figure 1: The git-cl branch workflow — stash all changelists, create a new branch, and selectively restore the target changelist.*

This workflow supports late-binding branching: developers are not forced to decide on branch structure before work begins. They can code freely, organise incrementally into changelists, and promote work to a formal branch once its scope becomes clear.

## 4. Workflows and Use Cases

This section illustrates three workflows enabled by git-cl: organising changes for review before staging, tracking the progress of a review with changelists as stages, and promoting changelists to dedicated branches.

### 4.1 Pre-Staging Review

In a standard Git workflow, `git status` presents a flat list of modified files. In active development across multiple concerns, this list can grow to dozens of files with no indication of which files belong to which task. The developer must reconstruct this mapping mentally at commit time.

git-cl addresses this by allowing developers to assign files to named changelists as they work. Consider a developer making changes across preprocessing logic, visualisation code, and tests. Using git-cl, they organise their working directory:

```
git cl add preprocessing clean_data.py filters.py math.py
git cl add visualisation plot.py charts.py
git cl add tests test.py
```

Running `git cl status` now shows the changed files grouped by intent rather than as a flat list. The developer can review each group, verify that no files are misplaced, and then stage and commit one changelist at a time:

```
git cl stage preprocessing
git commit -m "Refactor data preprocessing pipeline"
```

The remaining changelists stay intact for subsequent commits. Figure 2 illustrates this workflow.

<p align="center">
  <img src="git-cl-staging.svg" alt="Pre-staging review workflow: organise files into changelists, stage one changelist, commit, continue with the rest" width="850"/>
</p>

*Figure 2: The pre-staging review workflow — organise files into changelists, stage one changelist, commit, and continue with the remaining changelists.*

This amounts to a self-review step embedded in the working directory. Rather than reconstructing intent at commit time, the developer records it during development and verifies it before staging.

### 4.2 Review Stages

Section 4.1 groups files by *what* they change. The same mechanism can group them by *how far they have got*. Before a change is committed, its files typically pass several checks: the tests pass, the results match a baseline, the diff has been read. In a standard Git workflow, the progress of each file through these checks exists only in the developer's memory; `git status` reports that a file is modified, not whether it has been checked.

Review stages make this progress explicit. Each stage is a changelist named after the check its files have passed, so progress is tracked per file: a file that has passed a check moves on as a whole. Together the stages form a lightweight state machine:

- **States** are changelists. Their names, number, and order are chosen by the developer; no configuration is needed.
- **Transitions** are made with `git cl add`. Because a file belongs to at most one changelist, adding it to the next stage removes it from the previous one. `git cl move` advances a whole stage at once: it renames the changelist, or merges it into the next stage if that already exists.
- **The current state** of every file is shown by `git cl status`, which serves as a dashboard of the review.
- **The final transition** is the commit: `git cl commit` commits only the files that have reached the last stage.

Figure 3 shows such a review at one point in time. Each file is in exactly one state; `git cl add` moves a single file on, while `git cl move` advances `baseline_ok` with both of its files.

<p align="center">
  <img src="git-cl-review-stages.svg" alt="Review stages as a state machine: modified files move through the changelists tests_pass, baseline_ok and reviewed before the last stage is committed" width="420"/>
</p>

*Figure 3: Review stages as a state machine — each stage is a changelist named after a check. `git cl add` moves a file to the next stage, `git cl move` advances a whole stage, `git cl status` shows every stage at once, and `git cl commit` commits only the last one.*

A developer changing a numerical model might proceed as follows. Both files pass the tests, and the model's results are then compared with a baseline:

```
git cl add tests_pass model.py test_model.py
git cl add baseline_ok model.py
```

`git cl status` now lists `test_model.py` under `tests_pass` and `model.py` under `baseline_ok`. Once the remaining file has been checked and the diffs have been read, the stage is advanced and committed:

```
git cl add baseline_ok test_model.py
git cl move baseline_ok reviewed
git cl commit reviewed -m "Speed up the model"
```

The stage names record what has been checked. They may be numbered levels, named checks such as `linted` or `profiled`, or approvals such as `self_review_ok` and `ai_review_ok`. The last records that the file has been reviewed by an AI assistant, a check that fits naturally as a stage of its own alongside the developer's own review.

Review stages complement rather than replace continuous integration and code review. Those act on commits and pull requests; review stages act earlier, on individual files in the working directory, before anything is staged. The concept needs no dedicated support beyond the rule that a file belongs to one changelist at a time. It is a way of using the pre-staging layer rather than a separate feature, and it applies equally to other changelist implementations that follow this rule, such as Subversion's. git-cl adds the means to advance a whole stage and to commit the final one with a single command each.

### 4.3 Late-Binding Branching

In Git, the decision to create a branch is typically made before work begins. However, developers often start small changes that grow organically into larger features. By the time a dedicated branch seems warranted, uncommitted changes are already spread across the working directory.

With `git cl branch`, a developer can promote a changelist to its own branch at any point. A changelist that began as a small optimisation:

```
git cl add solver-opt src/solver.f90 src/utils_math.f90
```

can later be moved to a dedicated branch:

```
git cl branch solver-opt
```

As described in Section 3.3, this command stashes all active changelists, creates the new branch, and restores only the target changelist. The developer continues working on a clean branch with the changelist intact, while other changelists remain stashed and available for later restoration.

This workflow removes the need to predict scope upfront. Developers can organise incrementally and defer the branching decision until complexity warrants it.

## 5. Discussion and Conclusion

**File-level abstraction.** git-cl assigns whole files to changelists, whereas JetBrains IDEs can also assign individual changed lines [11]. The choice follows from where git-cl runs. An IDE observes every edit and can keep track of a changed line as the surrounding code moves; a command-line tool only sees the working directory between commands, where a hunk has no stable identity, as its position and extent change with every edit. A file path, by contrast, stays stable for as long as the file exists. File-level grouping also keeps the model easy to follow: each file is in at most one changelist, `git cl status` shows the complete state in a single listing, and every operation maps onto Git commands that accept paths. For the occasional file that contains changes for two tasks, `git add -p` remains available and complementary.

**Limitations.** git-cl targets single-user, local workflows. File locking uses platform-specific mechanisms (`fcntl` on Unix, `msvcrt` on Windows), and the tool is tested on both platforms via continuous integration. The tool does not validate changelist contents against branch state — a changelist may reference files that do not exist after switching branches. `git cl prune` removes such entries, together with entries for files that have no changes left, for example after a commit made outside git-cl; it can run automatically from a post-commit hook. Missing files are an accepted constraint for a tool designed for local developer workflows rather than shared environments.

**Availability.** git-cl is freely available at [https://github.com/BHFock/git-cl](https://github.com/BHFock/git-cl) under the BSD-3-Clause licence and archived on Zenodo (DOI: [10.5281/zenodo.18722077](https://doi.org/10.5281/zenodo.18722077)). It can be installed from PyPI as the package `git-changelists` or by downloading a single Python file, and has no dependencies beyond Python 3.9+ and Git. Documentation includes a tutorial with worked examples [13], design notes describing the technical architecture [14], a manual page, completion for bash and zsh, and a 30-minute hands-on lesson with exercises [15].

**Testing.** The repository includes an integration test suite covering all commands. Tests are implemented in Python, operate on temporary Git repositories, and run in continuous integration on Linux and Windows with the oldest and the newest supported Python version. The suite is also run by hand on macOS with the system Python and Apple's Git. A systematic review of edge cases — unusual file names, symbolic links, submodules, case-insensitive file systems, and randomised sequences of commands — added a regression test for each problem found. Tests can be exported as standalone shell scripts for use as worked examples [16].

**Future directions.** git-cl is feature complete. Further development is limited to maintenance and documentation; new commands are added only where they round off existing workflows. git-cl's JSON metadata format is deliberately simple and human-readable. IDE plugins or GUI tools could adopt this format to provide a seamless experience across terminal and graphical interfaces, without requiring git-cl itself as a dependency.

**Conclusion.** The transition from centralised to distributed version control brought powerful branching and merging but left behind lightweight organisational mechanisms found in systems like Subversion. git-cl reintroduces this capability through a pre-staging layer: a persistent, named grouping of files between the working directory and Git's staging area. By providing a CLI-native method to organise, stash, and promote changes by intent, and to track the review of each file before it is committed, git-cl supports developers in producing clean, atomic commits without requiring upfront branching decisions or retrospective history rewriting.

## References

[1] Collins-Sussman, B., Fitzpatrick, B.W., & Pilato, C.M. (2011). *Version Control with Subversion.* https://svnbook.red-bean.com/en/1.6/svn.advanced.changelists.html

[2] TortoiseSVN Documentation. *Changelists.* https://tortoisesvn.net/docs/release/TortoiseSVN_en/tsvn-dug-changelists.html

[3] Apache Subversion. *Apache Subversion 1.14 LTS Release Notes.* https://subversion.apache.org/docs/release-notes/1.14.html

[4] Perforce Software. *Helix Core — Working with Changelists.* https://www.perforce.com/manuals/cmdref/Content/CmdRef/p4_change.html

[5] Perforce Software. *p4 shelve.* https://www.perforce.com/manuals/cmdref/Content/CmdRef/p4_shelve.html

[6] Git Documentation. *git-stash.* https://git-scm.com/docs/git-stash

[7] Git Documentation. *git-add.* https://git-scm.com/docs/git-add

[8] Git Documentation. *git-worktree.* https://git-scm.com/docs/git-worktree

[9] Git Documentation. *git-rebase.* https://git-scm.com/docs/git-rebase

[10] Git Documentation. *git-commit.* https://git-scm.com/docs/git-commit

[11] JetBrains. *Group changes into changelists — IntelliJ IDEA.* https://www.jetbrains.com/help/idea/managing-changelists.html

[12] JetBrains. *Shelve or stash changes — IntelliJ IDEA.* https://www.jetbrains.com/help/idea/shelving-and-unshelving-changes.html

[13] git-cl Tutorial. https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md

[14] git-cl Design Notes. https://github.com/BHFock/git-cl/blob/main/docs/design-notes.md

[15] git-cl Lesson. https://github.com/BHFock/git-cl/blob/main/docs/lesson/README.md

[16] git-cl Test Suite. https://github.com/BHFock/git-cl/blob/main/tests/README.md

## Acknowledgement

Drafted with AI and editorial assistance provided by Claude (Anthropic).
