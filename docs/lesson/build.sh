#!/usr/bin/env bash
#
# build.sh - build the lesson slides as a PDF
#
# Usage:
#   ./build.sh [ref]
#
#   ref  Git tag the slides refer to, e.g. 1.8.0 (default: main).
#        Links to the tutorial and the practice script are rewritten
#        from main to this ref, so a released PDF matches its version.
#
# Requires Node.js (for npx) and Chrome or Chromium.
# Output: build/git-cl-lesson-<ref>.pdf

set -eu

ref="${1:-main}"
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here"

mkdir -p build
tmp=".lesson-$ref.md"            # next to lesson.md, so image paths still work
trap 'rm -f "$tmp"' EXIT

sed -e "s#/git-cl/blob/main/#/git-cl/blob/$ref/#g" \
    -e "s#/BHFock/git-cl/main/#/BHFock/git-cl/$ref/#g" \
    -e "s#git-cl · main#git-cl $ref#" \
    lesson.md > "$tmp"

npx --yes @marp-team/marp-cli@4 "$tmp" \
    --theme-set git-cl-theme.css \
    --allow-local-files \
    --pdf \
    -o "build/git-cl-lesson-$ref.pdf"
