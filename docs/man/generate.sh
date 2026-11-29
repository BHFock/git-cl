#!/usr/bin/env bash
#
# generate.sh - generate the git-cl man page from its command-line parser
#
# Usage:
#   docs/man/generate.sh [output]
#
#   output defaults to docs/man/git-cl.1. Run this after changing help
#   texts, options or commands, and commit the result; the test suite
#   checks that git-cl.1 is up to date.
#
# Requires argparse-manpage (pip install argparse-manpage), or pipx, which
# runs it without installing.

set -eu

here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
output="${1:-$here/git-cl.1}"

# Pinned, so that every run formats the page in the same way.
spec="argparse-manpage==4.8"
if command -v pipx >/dev/null; then
    generator=(pipx run --quiet --spec "$spec" argparse-manpage)
elif command -v argparse-manpage >/dev/null; then
    generator=(argparse-manpage)
else
    echo "generate.sh needs argparse-manpage. Install it with:" >&2
    echo "    pip install '$spec'" >&2
    exit 1
fi

version="$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$root/git-cl")"

# Date the page by the last change to git-cl, so that repeated runs give
# the same result.
if [ -z "${SOURCE_DATE_EPOCH:-}" ]; then
    SOURCE_DATE_EPOCH="$(git -C "$root" log -1 --format=%ct -- git-cl 2>/dev/null || true)"
    export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(date +%s)}"
fi

# Let man wrap the text to the reader's terminal: argparse would otherwise
# break usage lines at 80 columns, and man would break them again. Fixing
# the width also keeps the output independent of the current terminal.
export COLUMNS=10000

# argparse-manpage names subcommands after the program file (git-cl add);
# users type them as 'git cl add'. Like Git's own man pages, the page is
# left-aligned and not hyphenated, which reads better in narrow terminals.
"${generator[@]}" \
    --pyfile "$here/manpage.py" --function parser \
    --project-name git-cl --version "$version" \
    --description "manage named changelists in Git" \
    --url "https://github.com/BHFock/git-cl" \
    --manual-title "Git Manual" \
    --include "$here/git-cl.include" |
    sed -e 's/\\fBgit\\-cl\\fR \\fI/\\fBgit cl\\fR \\fI/' \
        -e "s/'git\\\\-cl /'git cl /" \
        -e '/^\.TH /a .nh\n.ad l\n.ds AD l' > "$output"
