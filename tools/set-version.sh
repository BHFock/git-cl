#!/usr/bin/env bash
#
# set-version.sh - set the version in every file that records it
#
# Usage:
#   tools/set-version.sh X.Y.Z [YYYY-MM-DD]
#
#   Sets the version in setup.cfg, git-cl and CITATION.cff, sets
#   date-released in CITATION.cff, and regenerates the man page, whose
#   header shows the version. Review the result with 'git diff', then
#   commit it.
#
#   The release date is taken from the system clock unless it is given.
#   A date from the clock is refused if it is earlier than the last commit
#   or lies in the year after next or later, which points to a wrong
#   clock. Smaller errors are not caught, so check the date it prints. A
#   date given on the command line is not checked against the last commit,
#   so it also works after a long pause without commits.

set -eu

new="${1:-}"
date="${2:-}"

if ! [[ $new =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Usage: $0 X.Y.Z [YYYY-MM-DD]" >&2
    exit 1
fi

cd "$(dirname "$0")/.."

if [ -z "$date" ]; then
    date="$(date +%F)"
    # ISO dates compare correctly as strings.
    last="$(git log -1 --format=%cs)"
    if [[ $date < $last ]] || (( 10#${date:0:4} > 10#${last:0:4} + 1 )); then
        echo "Error: today's date $date from the system clock does not fit" >&2
        echo "the last commit ($last). Check the clock, or give the date:" >&2
        echo "    $0 $new YYYY-MM-DD" >&2
        exit 1
    fi
elif ! [[ $date =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    echo "Error: release date '$date' is not in the form YYYY-MM-DD." >&2
    exit 1
fi

# -i.bak works with both GNU and BSD (macOS) sed.
sed -i.bak "s/^version = .*/version = $new/" setup.cfg
sed -i.bak "s/^__version__ = \".*\"/__version__ = \"$new\"/" git-cl
sed -i.bak -e "s/^version: \".*\"/version: \"$new\"/" \
           -e "s/^date-released: \".*\"/date-released: \"$date\"/" \
           CITATION.cff
rm -f setup.cfg.bak git-cl.bak CITATION.cff.bak

docs/man/generate.sh

echo "Set version $new, released $date. Check the date, then review:"
git --no-pager diff --stat
