---
marp: true
theme: git-cl
paginate: true
html: true
footer: 'git-cl · Changelists in practice'
---

<!--
  Slides for a 30-minute hands-on lesson on git-cl.
  Build with ./build.sh [tag]; links to /blob/main/ are rewritten to the tag.
-->

<!-- _class: title -->
<!-- _paginate: false -->
<!-- _footer: '' -->

# Changelists in practice

A 30-minute hands-on introduction to git-cl

<p class="meta">git-cl · main<br><a href="https://github.com/BHFock/git-cl">github.com/BHFock/git-cl</a></p>

---

## Before we start

You need basic Git (staging, commits, branches) and:

```
git cl --version          # git-cl is installed
python3 --version         # Python 3 for the practice repository
```

Download the practice script:

```
curl -O https://raw.githubusercontent.com/BHFock/git-cl/main/docs/lesson/setup-exercise.sh
chmod +x setup-exercise.sh
```

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#1-installation">1 Installation →</a></p>

---

<span class="tag">The problem</span>

## Which changes belong together?

An hour of work on a numerical model:

```
$ git status --short
 M docs/namelist.md
 M src/dynamics/advection.f90
 M src/io/write_netcdf.f90
 M src/physics/radiation.f90
?? scratch/test_case.nml
```

Git shows a flat list. Only you know the intent behind each file.

---

<span class="tag">The problem</span>

## Common workarounds

- **`git add -p`** — precise, but you pick hunk by hunk, every time
- **`git stash`** — hides work away, without a name for its intent
- **WIP commits** — record half-done work that needs cleaning up later

Each works. None lets you *see* your work grouped by intent.

---

<span class="tag">The idea</span>

## Name the piles

<pre><code><span class="cmd">$ git cl st</span>
<span class="cl">advection:</span>
  <span class="u">[ M]</span> src/dynamics/advection.f90
  <span class="u">[ M]</span> src/io/write_netcdf.f90
<span class="cl">radiation-fix:</span>
  <span class="u">[ M]</span> src/physics/radiation.f90
<span class="cl">docs:</span>
  <span class="u">[ M]</span> docs/namelist.md
<span class="cl">No Changelist:</span>
  <span class="n">[??]</span> scratch/test_case.nml</code></pre>

A changelist is a named group of files — a sticky note on a pile of work.

---

<span class="tag">The idea</span>

## Three rules

1. **Local only.** Changelists live in `.git/cl.json`; they are never committed or shared.
2. **One file, one changelist.** Adding a file to another changelist moves it.
3. **History stays untouched** until you stage or commit.

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#why-git-cl">Why git-cl? →</a></p>

---

<!-- _class: figure -->

<span class="tag">The idea</span>

## A layer above the staging area

![h:400](../git-cl-staging.svg)

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#how-changelists-fit-into-git-workflows">How changelists fit into Git →</a></p>

---

<span class="tag">Core workflow</span>

## The practice repository

`wind-profile` — a tiny Python model of the logarithmic wind profile

<div class="columns">
<div>

<p>Files</p>

```
log_wind_profile.py   model
test_wind_profile.py  tests
plot_profile.py       text chart
params.txt            parameters
README.md
```

</div>
<div>

<p>In progress</p>

- a **height check** in the model, with a test
- a wrong **unit** in the README
- a temporary **debug print** in the chart

</div>
</div>

The science is deliberately simple: the point is git-cl.

---

<span class="tag">Core workflow</span>

## Group files by intent

<pre><code><span class="cmd">git cl add</span> height-check log_wind_profile.py test_wind_profile.py
<span class="cmd">git cl add</span> docs-fix README.md
<span class="cmd">git cl add</span> debug plot_profile.py
<span class="cmd">git cl st</span>
<span class="cl">height-check:</span>
  <span class="u">[ M]</span> log_wind_profile.py
  <span class="u">[ M]</span> test_wind_profile.py
<span class="cl">docs-fix:</span>
  <span class="u">[ M]</span> README.md
<span class="cl">debug:</span>
  <span class="u">[ M]</span> plot_profile.py</code></pre>

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#21-add-files-to-a-changelist">2.1 Add files →</a></p>

---

<span class="tag">Core workflow</span>

## Review, then commit

<pre class="small"><code><span class="cmd">git cl diff</span> docs-fix
 - `u_star`: friction velocity in m/s
<span class="u">-- `z0`: roughness length in cm</span>
<span class="s">+- `z0`: roughness length in m</span>
 - `heights`: heights above ground in m

<span class="cmd">git cl commit</span> docs-fix -m "Fix unit of roughness length in README"</code></pre>

- `git cl commit` stages and commits the changelist in one step
- The changelist is deleted afterwards — add `--keep` to keep it
- Prefer two steps? `git cl stage docs-fix`, then `git commit`

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#25-commit-a-changelist">2.5 Commit a changelist →</a></p>

---

<span class="tag">Core workflow</span>

## Discard by intent

<pre><code><span class="cmd">git cl checkout</span> debug --delete
This will discard local changes in 1 file:
  plot_profile.py

Proceed? [y/N]: y</code></pre>

- Reverts every file in the changelist to its last commit
- Asks before discarding anything
- `--delete` also removes the now empty changelist

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#28-checkout-a-changelist">2.8 Checkout a changelist →</a></p>

---

<!-- _class: exercise -->

<span class="tag ex">Exercise 1 · 5 min</span>

## Three changes, three changelists

```
./setup-exercise.sh 1 ex1 && cd ex1
```

1. Group the four modified files into `height-check`, `docs-fix` and `debug`
2. Review `docs-fix` with `git cl diff`, then commit it
3. Discard the debug print with `git cl checkout debug --delete`
4. Check the result with `git cl st` and `git log --oneline`

---

<span class="tag">Review stages</span>

## Changelists as a state machine

Group by **how far a file has got**, not by feature:

<pre><code>tests_pass  →  reference_ok  →  reviewed  →  commit</code></pre>

- A file moves on with `git cl add <next-stage> <file>`
- It leaves the previous stage automatically
- A whole stage moves on with `git cl mv <stage> <next-stage>`
- Name the stages after your own checks

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#42-changelists-as-review-stages">4.2 Review stages →</a></p>

---

<span class="tag">Review stages</span>

## `git cl st` as the dashboard

<pre><code><span class="cmd">git cl add</span> reference_ok log_wind_profile.py
Added to 'reference_ok': log_wind_profile.py
  moved from 'tests_pass': log_wind_profile.py

<span class="cmd">git cl st</span>
<span class="cl">tests_pass:</span>
  <span class="u">[ M]</span> test_wind_profile.py
<span class="cl">reference_ok:</span>
  <span class="u">[ M]</span> log_wind_profile.py</code></pre>

At a glance: which file has passed which check.

<p class="more">Paper: <a href="https://github.com/BHFock/git-cl/blob/main/docs/paper.md#42-review-stages">4.2 Review stages as a state machine →</a></p>

---

<!-- _class: exercise -->

<span class="tag ex">Exercise 2 · 4 min</span>

## Through the stages, then commit

```
./setup-exercise.sh 2 ex2 && cd ex2
```

1. Run `python3 -m unittest`; if green, add both files to `tests_pass`
2. Run `python3 log_wind_profile.py`; is u(10 m) = 4.3569 m/s? Move on to `reference_ok`
3. Read `git cl diff reference_ok`; move both files on to `reviewed`
4. Commit: `git cl commit reviewed -m "Reject heights below z0"`

---

<!-- _class: figure -->

<span class="tag">Late-binding branching</span>

## Decide on the branch later

Start on one branch. Promote a changelist once it proves worth its own.

![h:300](../git-cl_br.svg)

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#32-create-a-branch-from-a-changelist">3.2 Branch from a changelist →</a></p>

---

<span class="tag">Late-binding branching</span>

## `git cl branch` in action

<pre class="small"><code><span class="cmd">git cl branch</span> displacement
Creating branch 'displacement' with changelist 'displacement'
Stashing 2 active changelists...
Switched to a new branch 'displacement'
Restored changelist 'displacement' (3 files)
Still stashed: plot-style (restore with: git cl unstash &lt;name&gt;)</code></pre>

- Only the chosen changelist comes along to the new branch
- The others wait in the stash, still grouped by name
- Nothing half-finished is committed on the way

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#43-late-binding-branching-with-git-cl-branch">4.3 Late-binding branching →</a></p>

---

<!-- _class: exercise -->

<span class="tag ex">Exercise 3 · 4 min</span>

## Promote an experiment to a branch

```
./setup-exercise.sh 3 ex3 && cd ex3
```

1. Group `log_wind_profile.py`, `params.txt` and `test_wind_profile.py` into `displacement`, and `plot_profile.py` into `plot-style`
2. `git cl branch displacement`, then commit it there
3. `git switch main` and `git cl unstash plot-style`
4. Look at `git log --oneline --all --graph`

---

<span class="tag">Limits</span>

## Good to know

- **Whole files only.** To split changes within a file, use `git add -p`.
- **Untracked files** (`[??]`) are skipped by `stage` and `commit` — `git add` them first.
- **Personal.** Changelists are not shared with your team.
- **Short-lived.** They organise the next commits, not the next weeks.

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#5-faq--common-pitfalls">5 FAQ &amp; common pitfalls →</a></p>

---

<!-- _class: cheatsheet -->

## Cheat sheet

| Task | Command |
|------|---------|
| Group files | `git cl add <name> <files...>` |
| Show status by changelist | `git cl st` |
| Review | `git cl diff <name>` |
| Commit | `git cl commit <name> -m "..."` |
| Discard | `git cl checkout <name> --delete` |
| Set aside / restore | `git cl stash <name>` / `git cl unstash <name>` |
| Rename or merge | `git cl mv <name> <target>` |
| Promote to a branch | `git cl branch <name>` |
| Tidy up after a plain `git commit` | `git cl prune` |
| Help | `git cl help`, `git cl <command> -h` |

<p class="more">Tutorial: <a href="https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md#6-command-summary">6 Command summary →</a></p>

---

<!-- _class: message -->

## Changelists live for minutes, not days

Group, check, commit — then carry on.

Tutorial: [docs/tutorial.md](https://github.com/BHFock/git-cl/blob/main/docs/tutorial.md) · Project: [github.com/BHFock/git-cl](https://github.com/BHFock/git-cl)
