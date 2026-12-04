# git-cl lesson

Slides and practice material for a 30-minute hands-on lesson on git-cl. The lesson complements the [tutorial](../tutorial.md) and does not replace it.

The slides are attached as a PDF to each release from 1.8.0 onwards: see the [latest release](https://github.com/BHFock/git-cl/releases/latest). They also work for self-study: run the exercises in your own terminal as you go through the slides.

| File | Purpose |
|------|---------|
| [lesson.md](lesson.md) | Slides in [Marp](https://marp.app/) Markdown |
| `git-cl-theme.css` | Slide theme, using the colours of the diagrams in `docs/` |
| [setup-exercise.sh](setup-exercise.sh) | Builds the practice repository for each exercise (`1`, `2` or `3`) |
| `build.sh` | Builds the slides as a PDF |

## Building the slides

Requires Node.js (for example `conda install -c conda-forge nodejs`) and Chrome, Chromium or Edge. Marp itself is fetched by `npx` on the first run. On Linux, Chromium (`sudo apt install chromium`) is the most reliable browser; Marp uses Firefox only as a fallback. If the browser is not found, point to it with `CHROME_PATH`.

```
./build.sh                                    # links point to main
./build.sh "$(git describe --tags --abbrev=0)"   # links point to the latest tag
```

The PDF is written to `build/`, which is not tracked. For each published release, the [lesson workflow](../../.github/workflows/lesson.yml) builds the PDF and attaches it to the release.

## Running the lesson

Participants need basic Git, Python 3 and git-cl installed. Each exercise starts from a fresh practice repository, so anyone who falls behind can rejoin at the next one:

```
./setup-exercise.sh 2 ex2 && cd ex2
```
