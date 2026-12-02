# Bash completion for git-cl (https://github.com/BHFock/git-cl)
#
# Completes the commands of 'git cl', their options, changelist names and
# branch names. File arguments fall back to ordinary file name completion.
# Needs Git's own bash completion, which most systems load already.
#
# Installation with the bash-completion package (loaded on first use):
#
#   mkdir -p ~/.local/share/bash-completion/completions
#   cp git-cl.bash ~/.local/share/bash-completion/completions/git-cl
#
# Without it (for example Git Bash on Windows), add to ~/.bashrc, after the
# line that loads Git's completion:
#
#   source /path/to/git-cl.bash

# Print the names of active ("cl.json") or stashed ("cl-stashes.json")
# changelists, one per line. Prints nothing if the file is missing or damaged.
__git_cl_names ()
{
	local git_dir
	git_dir=$(git rev-parse --git-dir 2>/dev/null) || return
	[ -s "$git_dir/$1" ] || return
	python3 -c '
import json, sys
try:
    with open(sys.argv[1], encoding="utf-8") as handle:
        data = json.load(handle)
    print("\n".join(name for name in data if isinstance(name, str)))
except (OSError, ValueError, TypeError):
    pass
' "$git_dir/$1" 2>/dev/null
}

# cur, prev, words and cword are set by Git's completion
# shellcheck disable=SC2154
_git_cl ()
{
	local commands="add remove move delete status diff stage unstage commit
		checkout stash unstash branch prune help"

	# Find the subcommand and count the arguments after it
	local i word subcommand="" nargs=0 seen_cl=""
	for ((i = 1; i < cword; i++)); do
		word="${words[i]}"
		if [ -z "$seen_cl" ]; then
			[ "$word" = "cl" ] && seen_cl=y
		elif [ -z "$subcommand" ]; then
			case "$word" in -*) ;; *) subcommand="$word" ;; esac
		else
			case "$word" in
			-m|--message|-F|--file|--from) ((i++)) ;;
			-*) ;;
			*) ((nargs++)) ;;
			esac
		fi
	done

	if [ -z "$subcommand" ]; then
		__gitcomp "$commands"
		return
	fi

	# Values of options that take one
	case "$prev" in
	-m|--message) return ;;
	-F|--file|--path) return ;;  # file name completion
	--from) __gitcomp_nl "$(__git_heads)"; return ;;
	esac
	case "$cur" in
	--from=*) __gitcomp_nl "$(__git_heads)" "" "${cur#--from=}"; return ;;
	esac

	local options="" names=""
	case "$subcommand" in
	add|a)
		[ $nargs -eq 0 ] && names=active ;;
	remove|r|rm)
		;;
	move|mv)
		[ $nargs -le 1 ] && names=active ;;
	delete|del)
		options="--all"; names=active ;;
	status|s|st)
		options="--path --include-no-cl --no-untracked --no-color"; names=active ;;
	diff)
		options="--staged --both"; names=active ;;
	stage|unstage)
		options="--delete"; names=active ;;
	commit|ci)
		options="--message= --file= --keep"; names=active ;;
	checkout|co)
		options="--delete --force"; names=active ;;
	stash|sh)
		options="--all"; names=active ;;
	unstash|us)
		options="--all --force"; names=stashed ;;
	branch|br)
		options="--from="
		[ $nargs -eq 0 ] && names=active ;;
	prune)
		options="--dry-run --quiet --exit-code" ;;
	*)
		return ;;
	esac

	case "$cur" in
	-*)
		__gitcomp "$options"
		return ;;
	esac

	case "$names" in
	active) __gitcomp_nl "$(__git_cl_names cl.json)" ;;
	stashed) __gitcomp_nl "$(__git_cl_names cl-stashes.json)" ;;
	esac
}
