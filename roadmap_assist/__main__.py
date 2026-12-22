"""Run the command line: `python -m roadmap_assist --file ROADMAP.md <command>`."""

import sys

from .cli import main

sys.exit(main())
