#!/usr/bin/env python3
"""Entry point: `python3 roadmap.py --file ROADMAP.md <command>`.

The script puts its own folder first on the module path, so it also runs with
`python3 -I`, which ignores the environment and the current folder.
"""

import os
import sys

if sys.version_info < (3, 10):
    sys.exit("roadmap: this tool needs Python 3.10 or later")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from roadmaplib.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
