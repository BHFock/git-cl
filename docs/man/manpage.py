"""
Provides the git-cl command-line parser to argparse-manpage.

Used by generate.sh. The parser comes from build_parser() in git-cl, so
the man page always matches 'git cl help' and 'git cl <command> -h'.
The terminal description and the 'About' epilog are dropped here: the
man page has its own DESCRIPTION and footer (see git-cl.include).
"""

import importlib.machinery
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "git-cl"


def parser():
    loader = importlib.machinery.SourceFileLoader("git_cl", str(SCRIPT))
    spec = importlib.util.spec_from_loader("git_cl", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)

    result = module.build_parser()
    result.description = None
    result.epilog = None
    return result
