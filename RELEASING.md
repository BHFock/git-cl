# Releasing git-cl

This document describes how to cut a new release of git-cl and publish it to
[PyPI](https://pypi.org/project/git-changelists/). It is intended for
maintainers.

Releases are published by the [release workflow](.github/workflows/release.yml)
with [Trusted Publishing](https://docs.pypi.org/trusted-publishers/): pushing a
tag builds and checks the package, and the upload to PyPI waits until a
maintainer approves it in GitHub. No PyPI token is stored anywhere, and PyPI
shows an attestation that each package was built from this repository.
Releases are tagged without a `v` prefix (`X.Y.Z`, not `vX.Y.Z`).

> **Setup:** the workflow relies on two settings outside this repository. On
> PyPI, `git-changelists` lists the workflow `release.yml` of `BHFock/git-cl`
> with the environment `pypi` as a trusted publisher (TestPyPI likewise, with
> the environment `testpypi`). On GitHub, the environment `pypi` requires a
> reviewer and accepts version tags only (`*.*.*`). If either setting is
> changed, the upload fails or no longer waits for approval.

## 1. Set the version

The version number is recorded in four files, and they must all match:
`setup.cfg`, `git-cl` (the `__version__` string), `CITATION.cff` (together
with `date-released:`) and the header of the man page `docs/man/git-cl.1`.
[`tools/set-version.sh`](tools/set-version.sh) sets all of them and
regenerates the man page:

```bash
V=X.Y.Z                      # the new version, without a v prefix
tools/set-version.sh "$V"
```

The commands in the following steps use `$V`, so run them in the same shell.

> **Check the release date.** The script takes `date-released:` from the
> system clock and prints it. It stops if that date is earlier than the last
> commit or lies in the year after next or later, but a clock that is off by
> days or months goes through unnoticed. If the date is wrong, or the script
> stops after a long pause without commits, give the date yourself:
> `tools/set-version.sh "$V" YYYY-MM-DD`. A date given this way is not
> compared with the last commit. The test suite also fails if
> `date-released:` lies in the future, so CI catches a clock that runs ahead
> before you tag.

Do not write the new version anywhere else. `tests/test_version.py` fails if
the current version appears in any other file. Documentation that needs a
version should show how to find it, for example with
`git describe --tags --abbrev=0`, or name a fixed past release.

The release workflow also checks that `setup.cfg`, `git-cl` and
`CITATION.cff` match the tag, and stops before the upload if they do not.

Review the changes, then commit the version and push it to `main` before
tagging, so that `main` and the release tag carry the same version:

```bash
git diff
git commit -am "Set version $V"
git push origin main
```

Pushing only the tag (step 3) leaves `main` on the previous version.

## 2. Pre-release checks

Make sure everything is merged and the working tree is clean:

```bash
git checkout main
git pull
git status          # should report a clean tree
```

Run the test suite and confirm it is fully green:

```bash
./tests/run_tests.py
```

### Optional: TestPyPI dry run

To verify the build and upload path without touching the real index, start
the release workflow by hand: **Actions → Release → Run workflow** on `main`.
It builds the package and uploads it to TestPyPI. TestPyPI does not accept a
version twice either, so this only works for a version that is not there yet.

```bash
pip install -i https://test.pypi.org/simple/ git-changelists
```

Worth doing after a long gap between releases or after changes to the
workflow; optional otherwise.

## 3. Tag

Create an annotated tag matching the new version (no `v` prefix), then push it:

```bash
git tag -a "$V" -m "Release $V"
git push origin "$V"
```

The push starts the release workflow. It checks the version numbers, builds
the source distribution and wheel, and runs `twine check` on them. The upload
then waits for approval (step 4).

A tag is recoverable until the upload is approved. If the workflow fails or
you spot a mistake, reject the deployment (or let the workflow fail), delete
the tag locally (`git tag -d "$V"`) and on the remote
(`git push origin ":refs/tags/$V"`), fix the problem, and re-tag.

## 4. Approve the upload to PyPI

Open the run under **[Actions → Release](https://github.com/BHFock/git-cl/actions/workflows/release.yml)**.
When the build has passed, the run shows **Review deployments**. Select `pypi`
and choose **Approve and deploy**. The upload takes about a minute.

> **Point of no return:** PyPI does not allow a version number to be reused or
> overwritten once uploaded. If a release is wrong after this step, you cannot
> re-push the same number — fix the problem and release the next version
> instead. For this reason, approve only when you are sure the release is
> final.

## 5. Verify the published package installs

This confirms the uploaded package is installable and starts cleanly. After a
short propagation delay, install it into a throwaway Conda environment:

```bash
conda create -n gitcl-test python=3.12 -y
conda activate gitcl-test
pip install --no-cache-dir "git-changelists==$V"
git cl --version          # should print the version you just released
man -w git-cl             # should point into the gitcl-test environment
git help cl               # should show the man page
conda deactivate
conda env remove -n gitcl-test -y
```

The environment is isolated, so this tests a clean install rather than your
existing setup. Make sure you install inside the activated `gitcl-test`
environment, not your `base` environment.

If `man -w git-cl` finds no page although the package installed, a fixed
`MANPATH` in your shell is the likely cause: `man` then no longer looks next
to the directories in `PATH`. Run `MANPATH=:$MANPATH man -w git-cl` to check.

## 6. Create the GitHub release

In the web UI: **[Releases](https://github.com/BHFock/git-cl/releases) → Draft a new release →** choose the existing `X.Y.Z`
tag → **Generate release notes**, then rewrite them before publishing. No
manual file uploads needed: PyPI is the download source for the package, and
the lesson slides are attached automatically (see below).

Structure (see [1.4.0](https://github.com/BHFock/git-cl/releases/tag/1.4.0)):

- One sentence on what the release is about
- `### New: …` or `### Fixed`: what changed for users, not the commit title
- `### ⚠️ Behaviour change`: only if users or scripts must react
- `### Other changes`: docs, CI, small output tweaks
- `### Pull requests`: the generated list, with `#NN` instead of full URLs
- `**Full Changelog**` line as generated

Put `<name>` placeholders in backticks, or GitHub hides them as HTML.

Unlike the PyPI upload, a GitHub release is not final — you can edit or delete
it at any time.

### Lesson slides

Publishing the release starts the [lesson workflow](.github/workflows/lesson.yml).
It builds the slides in `docs/lesson` as a PDF, with tutorial links pointing to
the release tag, and attaches `git-cl-lesson-<version>.pdf` to the release.
After a minute or two, check that the PDF is listed under **Assets**.

If the run failed or the slides need a fix, run it again by hand:
**Actions → Lesson slides → Run workflow** with the tag. A manual run uses the
workflow from `main` and the slides from the tag, and replaces an attached PDF.

## Quick reference

```bash
# 1. Set the version (check the date it prints)
V=X.Y.Z
tools/set-version.sh "$V"
git diff
git commit -am "Set version $V" && git push origin main
# 2. Pre-release
git checkout main && git pull && git status
./tests/run_tests.py
# 3. Tag (starts the release workflow)
git tag -a "$V" -m "Release $V"
git push origin "$V"
# 4. Approve the upload: Actions → Release → Review deployments → pypi
# 5. Verify in a throwaway Conda environment
conda create -n gitcl-test python=3.12 -y
conda activate gitcl-test
pip install --no-cache-dir "git-changelists==$V" && git cl --version && man -w git-cl
conda deactivate
conda env remove -n gitcl-test -y
# 6. Create GitHub release in web UI (choose tag, Generate release notes, publish)
#    Then check that the lesson PDF is attached (Actions → Lesson slides)
```
