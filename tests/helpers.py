"""Paths and a runner for the tests. The tests run the tool as a separate process.

The runner uses the package in this checkout, with `python -m roadmap_assist`.
"""

import os
import subprocess
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
TOOL_DIR = os.path.dirname(TESTS)
PACKAGE = os.path.join(TOOL_DIR, "roadmap_assist")
SAMPLES = os.path.join(TOOL_DIR, "samples")
ERRORS = os.path.join(SAMPLES, "errors")

sys.path.insert(0, TOOL_DIR)


def run(args, cwd=None, env=None):
    """Run the tool. Return (exit code, stdout, stderr)."""
    full_env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    full_env["PYTHONPATH"] = TOOL_DIR
    if env:
        full_env.update(env)
    proc = subprocess.run(
        [sys.executable, "-m", "roadmap_assist", *args],
        cwd=cwd or SAMPLES,
        capture_output=True,
        text=True,
        env=full_env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
