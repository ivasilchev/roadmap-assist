"""The folder works on its own: copied into an empty directory, its tests pass."""

import ast
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import TOOL_DIR

GUARD = "ROADMAP_STANDALONE_COPY"


@unittest.skipIf(os.environ.get(GUARD), "this run is the copy itself")
class Standalone(unittest.TestCase):
    def test_a_copy_in_an_empty_folder_passes_its_tests(self):
        root = tempfile.mkdtemp(prefix="roadmap-copy-")
        try:
            copy = os.path.join(root, "roadmap")
            shutil.copytree(TOOL_DIR, copy, ignore=shutil.ignore_patterns("__pycache__"))
            env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
            env[GUARD] = "1"
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "tests"],
                cwd=copy, env=env, capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr[-3000:])
        finally:
            shutil.rmtree(root)

    def test_the_package_imports_only_the_standard_library(self):
        allowed = set(sys.stdlib_module_names)
        for name in sorted(os.listdir(os.path.join(TOOL_DIR, "roadmaplib"))):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(TOOL_DIR, "roadmaplib", name), encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    tops = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    tops = [node.module.split(".")[0]]
                else:
                    continue
                for top in tops:
                    self.assertTrue(top in allowed, f"{name}:{node.lineno} imports {top}")

if __name__ == "__main__":
    unittest.main()
