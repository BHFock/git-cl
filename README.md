<!--
git-cl is a minimal Git subcommand that brings changelist support to Git. Organise modified files into named changelists before staging or committing.
-->
# git-cl

> A pre-staging layer for organising changes in Git

[![Tutorial](https://img.shields.io/badge/Tutorial-View-4D90FE)](https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.18722077-1F5DB3)](https://doi.org/10.5281/zenodo.18722077)
[![PyPI](https://img.shields.io/pypi/v/git-changelists?color=6E6E6E)](https://pypi.org/project/git-changelists/)
[![Tests](https://github.com/BHFock/git-cl/actions/workflows/test.yml/badge.svg?style=flat&color=0D6E99)](https://github.com/BHFock/git-cl/actions/workflows/test.yml)

## Git Changelists

`git-cl` is a command-line tool that brings changelist support to Git, inspired by Subversion. It adds a pre-staging review layer that lets you organise modified files into named groups before staging or committing. Changelists can be stashed selectively and promoted to dedicated branches — enabling a late-binding branching workflow where the branch decision follows the code, not the other way around.

## Features

### Workflow  
- Pre-staging review: group changed files by intent before staging
- Track review progress before staging
- Organise multiple concerns on a single branch 
- Stage and commit changes by intent  
- Stash changelists and resume work later  
- Late-binding branching: promote a changelist to a dedicated branch

*Scope: operates at file level — patch-level editing is left to other Git tools.*

### Technical  
- Local-only metadata (`.git/cl.json`, `.git/cl-stashes.json`)
- Simple CLI: `git cl <command>`  

## Demo 

<a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md">
  <img src="https://raw.githubusercontent.com/BHFock/git-cl/refs/heads/main/docs/demo/git-cl-demo.gif" alt="git-cl demo: creating changelists, viewing status, and branching" width="750"/>
</a>

## Quick Start

### Install via pipx

```
pipx install git-changelists
```

The PyPI package is named [git-changelists](https://pypi.org/project/git-changelists) to avoid namespace conflicts; it installs the git-cl command. `pip install git-changelists` works too, for example in a virtual environment.

### Install via curl
```
mkdir -p ~/bin
curl -fsSL https://raw.githubusercontent.com/BHFock/git-cl/main/git-cl -o ~/bin/git-cl
chmod +x ~/bin/git-cl
```
Make sure `~/bin` is listed in your `$PATH`.

This downloads the current state of `main`, which can include changes that are not released yet. For a released version, replace `main` in the URL with a tag from the [releases page](https://github.com/BHFock/git-cl/releases).

### Verify installation
```
git cl --version
git cl help
```

### Optional: prune automatically after every commit
Files committed with plain `git commit` stay in their changelist. With Git 2.54 or later, this hook removes them after every commit, in all your repositories:
```
git config --global hook.git-cl-prune.event post-commit
git config --global hook.git-cl-prune.command "git cl prune --quiet"
```
For older Git versions and how to turn the hook off, see the [tutorial](https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#optional-prune-automatically-after-every-commit).

### Use changelists inside a Git repository
```bash
git cl add fixup file1.py
git cl status
git cl commit fixup -m "Fix file1"
```

## Common Commands
```bash
# Add files to a changelist
git cl add docs-fix README.md docs/index.md

# See changes grouped by changelist
git cl status

# Stage or commit changelists
git cl stage docs-fix
git cl commit docs-fix -m "Update documentation layout and intro"

# Keep the changelist after committing
git cl commit docs-fix -m "Fix bug" --keep

# Remove a file from its changelist
git cl remove README.md

# Rename a changelist, or merge it into an existing one
git cl mv docs-fix docs

# Delete a changelist
git cl delete docs-fix

# Remove files without changes from all changelists
git cl prune

# Set a changelist aside and restore it later
git cl stash docs-fix
git cl unstash docs-fix

# Late-binding branching: create a branch from a changelist (auto-stash/unstash)
git cl br docs-fix
```

## Documentation

📘 [Tutorial](https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md): Guide with examples and FAQ

📘 [Lesson](https://github.com/BHFock/git-cl/blob/main/docs/lesson/README.md): 30-minute hands-on lesson with slides and exercises

📘 [Design Notes](https://github.com/BHFock/git-cl/blob/main/docs/design-notes.md): Technical architecture

📘 [Tests](https://github.com/BHFock/git-cl/blob/main/tests/README.md): Test suite and shell walkthroughs

📘 [Why git-cl exists](https://github.com/BHFock/git-cl/blob/main/docs/why-git-cl.md): History and motivation

📘 [Paper](https://github.com/BHFock/git-cl/blob/main/docs/paper.md): Design, workflow, and related work

## Ecosystem

git-cl is CLI-only by design. Its stable metadata files and command interface allow editors and other tools to build on it. The [metadata compatibility rules](https://github.com/BHFock/git-cl/blob/main/docs/design-notes.md#metadata-compatibility) describe the file format, what may change between releases, and the format history.

- VS Code: [git-cl-vscode](https://github.com/WayLit/git-cl-vscode) (community maintained)

Further independently maintained integrations are welcome, see [integration guidance](https://github.com/BHFock/git-cl/blob/main/CONTRIBUTING.md#external-integrations).

git-cl was mentioned in [Git Rev News Edition #140](https://git.github.io/rev_news/2026/10/31/edition-140/).

## Notes

- Requires Python 3.9+ and Git 2.23 or later
- Coloured `git cl status` output needs the optional [colorama](https://pypi.org/project/colorama/) package (`pip install colorama`, or `pipx inject git-changelists colorama` after a pipx installation); without it, output is plain text
- Local-only; designed for single-user workflows
- Tested by [CI](https://github.com/BHFock/git-cl/actions/workflows/test.yml) on Linux (Python 3.9 and 3.15) and Windows (Python 3.15), and by hand on macOS (system Python 3.9 and Apple Git)
- Changes in each version are listed in the [release notes](https://github.com/BHFock/git-cl/releases)
- Always inspect downloaded scripts before executing, see [source](https://github.com/BHFock/git-cl/blob/main/git-cl)
- For security concerns, see [SECURITY](https://github.com/BHFock/git-cl/blob/main/SECURITY.md)

## License

BSD 3-Clause, see [LICENSE](https://github.com/BHFock/git-cl/blob/main/LICENSE) | [CONTRIBUTING](https://github.com/BHFock/git-cl/blob/main/CONTRIBUTING.md).

<!--
Keywords: git changelist, svn changelist, group files, perforce, git extension, organise changes, subversion, named staging area, pre-staging, commit logical units, late-binding branching
-->
