"""Paths and a runner for the tests. The tests run the tool as a separate process."""

import os
import subprocess
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
TOOL_DIR = os.path.dirname(TESTS)
TOOL = os.path.join(TOOL_DIR, "roadmap.py")
SAMPLES = os.path.join(TOOL_DIR, "samples")
ERRORS = os.path.join(SAMPLES, "errors")

sys.path.insert(0, TOOL_DIR)


def run(args, cwd=None, env=None):
    """Run the tool. Return (exit code, stdout, stderr)."""
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    proc = subprocess.run(
        [sys.executable, "-I", TOOL, *args],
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
