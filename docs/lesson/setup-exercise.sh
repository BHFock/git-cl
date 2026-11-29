#!/usr/bin/env bash
#
# setup-exercise.sh - create the practice repository for the git-cl lesson
#
# Usage:
#   ./setup-exercise.sh [1|2|3] [directory]
#
#   1  Start of exercise 1 (default): three unrelated changes in progress
#   2  Start of exercise 2: the documentation fix is committed, the debug
#      output is discarded, the height check is still uncommitted
#   3  Start of exercise 3: the height check is committed, an experiment
#      and an unrelated plot tweak are in progress
#
#   directory defaults to ./wind-profile and must not exist yet.
#
# The repository contains a tiny Python model (standard library only).
# Its science is deliberately simple: the point of the lesson is git-cl.

set -eu

stage="${1:-1}"
target="${2:-wind-profile}"

case "$stage" in
    1|2|3) ;;
    -h|--help) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown stage '$stage'. Use 1, 2 or 3." >&2; exit 1 ;;
esac

if [ -e "$target" ]; then
    echo "'$target' already exists. Remove it or choose another directory." >&2
    exit 1
fi

command -v git >/dev/null || { echo "git is not installed." >&2; exit 1; }
if ! git cl --version >/dev/null 2>&1; then
    echo "Note: git-cl was not found. Install it before the lesson:" >&2
    echo "      pip install git-changelists" >&2
fi

# --- File contents ----------------------------------------------------------

write_model() {   # $1 = base | height-check | displacement
    if [ "$1" = base ]; then
        check='' ; signature='z, u_star, z0' ; formula='math.log(z / z0)' ; args='p["u_star"], p["z0"]'
    elif [ "$1" = height-check ]; then
        check='    if z <= z0:
        raise ValueError(f"height {z} m must be above z0 = {z0} m")
' ; signature='z, u_star, z0' ; formula='math.log(z / z0)' ; args='p["u_star"], p["z0"]'
    else
        check='    if z <= d + z0:
        raise ValueError(f"height {z} m must be above d + z0 = {d + z0} m")
' ; signature='z, u_star, z0, d=0.0' ; formula='math.log((z - d) / z0)' ; args='p["u_star"], p["z0"], p.get("d", 0.0)'
    fi
    cat > log_wind_profile.py <<EOF
#!/usr/bin/env python3
"""Logarithmic wind profile in a neutral surface layer."""

import math

KAPPA = 0.4  # von Karman constant


def read_params(path="params.txt"):
    """Read 'key = value' lines; heights are a list."""
    params = {}
    with open(path) as f:
        for line in f:
            line = line.split("#")[0].strip()
            if line:
                key, value = (s.strip() for s in line.split("="))
                if key == "heights":
                    params[key] = [float(v) for v in value.split()]
                else:
                    params[key] = float(value)
    return params


def wind_speed($signature):
${check}    return u_star / KAPPA * $formula


def profile(p):
    return [(z, wind_speed(z, $args)) for z in p["heights"]]


def main():
    print("height_m,wind_speed_ms")
    for z, u in profile(read_params()):
        print(f"{z:g},{u:.4f}")


if __name__ == "__main__":
    main()
EOF
}

write_params() {  # $1 = base | displacement
    cat > params.txt <<'EOF'
u_star  = 0.3                 # friction velocity (m/s)
z0      = 0.03                # roughness length (m)
heights = 2 5 10 20 50 100    # heights above ground (m)
EOF
    if [ "$1" = displacement ]; then
        echo 'd       = 0.0                 # displacement height (m)' >> params.txt
    fi
}

write_tests() {   # $1 = base | height-check | displacement
    cat > test_wind_profile.py <<'EOF'
import unittest

from log_wind_profile import wind_speed


class TestWindProfile(unittest.TestCase):

    def test_reference_value(self):
        self.assertAlmostEqual(wind_speed(10, 0.3, 0.03), 4.357, places=3)

    def test_increases_with_height(self):
        self.assertLess(wind_speed(2, 0.3, 0.03), wind_speed(10, 0.3, 0.03))
EOF
    if [ "$1" != base ]; then
        cat >> test_wind_profile.py <<'EOF'

    def test_height_below_z0_rejected(self):
        with self.assertRaises(ValueError):
            wind_speed(0.01, 0.3, 0.03)
EOF
    fi
    if [ "$1" = displacement ]; then
        cat >> test_wind_profile.py <<'EOF'

    def test_displacement_shifts_profile(self):
        self.assertAlmostEqual(wind_speed(12, 0.3, 0.03, d=2.0),
                               wind_speed(10, 0.3, 0.03))
EOF
    fi
    cat >> test_wind_profile.py <<'EOF'


if __name__ == "__main__":
    unittest.main()
EOF
}

write_plot() {    # $1 = base | debug | style
    if [ "$1" = style ]; then title='    print(f"Wind profile (u_star = {p['"'"'u_star'"'"']} m/s, z0 = {p['"'"'z0'"'"']} m)")
' ; else title='' ; fi
    if [ "$1" = debug ]; then debug='    print("DEBUG:", p)
' ; else debug='' ; fi
    cat > plot_profile.py <<EOF
#!/usr/bin/env python3
"""Show the wind profile as a text chart."""

from log_wind_profile import profile, read_params


def main():
    p = read_params()
${debug}${title}    for z, u in reversed(profile(p)):
        print(f"{z:5g} m | {'#' * round(u * 5)} {u:.2f} m/s")


if __name__ == "__main__":
    main()
EOF
}

write_readme() {  # $1 = base | docs-fix
    if [ "$1" = base ]; then unit=cm; else unit=m; fi
    cat > README.md <<EOF
# wind-profile

Practice repository for the git-cl lesson.

Computes the logarithmic wind profile u(z) = (u_star / kappa) ln(z / z0).

## Parameters (params.txt)

- \`u_star\`: friction velocity in m/s
- \`z0\`: roughness length in $unit
- \`heights\`: heights above ground in m

## Usage

    python3 log_wind_profile.py   # print the profile as CSV
    python3 plot_profile.py       # show it as a text chart
    python3 -m unittest           # run the tests
EOF
}

# --- Build the repository ---------------------------------------------------

mkdir -p "$target"
cd "$target"
git init -q
git symbolic-ref HEAD refs/heads/main
git config user.name  "Lesson Participant"
git config user.email "participant@example.org"
printf '__pycache__/\n' > .gitignore

commit() {        # $1 = message, $2 = fixed date for a reproducible history
    git add -A
    GIT_AUTHOR_DATE="$2" GIT_COMMITTER_DATE="$2" git commit -q -m "$1"
}

write_model base; write_params base; write_tests base
commit "Add log wind profile model with tests" "2026-01-12T09:00:00+0100"
write_plot base
commit "Add text chart of the wind profile" "2026-01-12T10:30:00+0100"
write_readme base
commit "Add README" "2026-01-13T14:00:00+0100"

if [ "$stage" -ge 2 ]; then
    write_readme docs-fix
    commit "Fix unit of roughness length in README" "2026-01-14T09:20:00+0100"
fi
if [ "$stage" -ge 3 ]; then
    write_model height-check; write_tests height-check
    commit "Reject heights at or below the roughness length" "2026-01-14T09:45:00+0100"
fi

# Uncommitted work in progress for the chosen exercise
case "$stage" in
    1) write_model height-check; write_tests height-check
       write_readme docs-fix; write_plot debug ;;
    2) write_model height-check; write_tests height-check ;;
    3) write_model displacement; write_tests displacement; write_params displacement
       write_plot style ;;
esac

echo "Created '$target' for exercise $stage. Start with:"
echo "    cd $target && git cl status"
