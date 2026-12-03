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

if ! command -v npx >/dev/null; then
    cat >&2 <<'EOF'
build.sh needs Node.js (it runs Marp via npx), which was not found.
Install it, for example with one of:
    conda install -c conda-forge nodejs     # in a conda environment
    sudo apt install nodejs npm             # Debian, Ubuntu
    brew install node                       # macOS
Marp also needs Chrome, Chromium or Edge to write the PDF.
EOF
    exit 1
fi
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here"

mkdir -p build
tmp=".lesson-$ref.md"            # next to lesson.md, so image paths still work

# Keep the browser's temporary profile inside build/ rather than /tmp:
# browsers installed as snaps (e.g. Firefox on Ubuntu) cannot see /tmp,
# and the conversion then times out.
export TMPDIR="$here/build/tmp"
mkdir -p "$TMPDIR"
trap 'rm -rf "$tmp" "$TMPDIR"' EXIT

sed -e "s#/git-cl/blob/main/#/git-cl/blob/$ref/#g" \
    -e "s#/BHFock/git-cl/main/#/BHFock/git-cl/$ref/#g" \
    -e "s#git-cl · main#git-cl $ref#" \
    lesson.md > "$tmp"

npx --yes @marp-team/marp-cli@4.5.1 "$tmp" \
    --theme-set git-cl-theme.css \
    --allow-local-files \
    --pdf \
    -o "build/git-cl-lesson-$ref.pdf"
