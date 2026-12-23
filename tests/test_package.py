"""The package works as a dependency: its API, its imports, the shim and an install."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import PACKAGE, SAMPLES, TOOL_DIR, read

import roadmap_assist

INSTALL_GUARD = "ROADMAP_TEST_INSTALL"


class PublicApi(unittest.TestCase):
    def test_every_public_name_exists(self):
        for name in roadmap_assist.__all__:
            with self.subTest(name=name):
                self.assertTrue(hasattr(roadmap_assist, name))

    def test_export_matches_the_sample_json(self):
        doc = roadmap_assist.load(os.path.join(SAMPLES, "basic.md"))
        expected = json.loads(read(os.path.join(SAMPLES, "basic.json")))
        got = roadmap_assist.to_json(doc)
        got["file"] = expected["file"]
        self.assertEqual(got, expected)

    def test_a_valid_sample_has_no_problem(self):
        doc = roadmap_assist.load(os.path.join(SAMPLES, "basic.md"))
        self.assertEqual(roadmap_assist.check(doc), [])

    def test_a_problem_has_named_parts_and_unpacks(self):
        path = os.path.join(SAMPLES, "errors", "duplicate-id.md")
        found = roadmap_assist.check(roadmap_assist.load(path))
        self.assertTrue(found)
        p = found[0]
        line, subject, message = p
        self.assertEqual((p.line, p.subject, p.message), (line, subject, message))
        self.assertIsInstance(p, roadmap_assist.Problem)

    def test_next_id_rejects_an_unknown_prefix(self):
        doc = roadmap_assist.load(os.path.join(SAMPLES, "basic.md"))
        with self.assertRaises(ValueError):
            roadmap_assist.next_id(doc, "NOPE-")

    def test_the_skill_ships_in_the_package(self):
        text = roadmap_assist.skill()
        self.assertTrue(text.startswith("---\nname: roadmap\n"))
        # The skill describes the features of this version.
        for word in ("id-notes", "links", "next-id", "roadmap skill --install"):
            self.assertIn(word, text)

    def test_the_schema_ships_in_the_package(self):
        schema = roadmap_assist.schema()
        self.assertEqual(schema.get("type"), "object")


class StandardLibraryOnly(unittest.TestCase):
    def test_the_package_imports_only_the_standard_library(self):
        allowed = set(sys.stdlib_module_names)
        for name in sorted(os.listdir(PACKAGE)):
            if not name.endswith(".py"):
                continue
            tree = ast.parse(read(os.path.join(PACKAGE, name)))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    tops = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    tops = [node.module.split(".")[0]]
                else:
                    continue
                for top in tops:
                    self.assertTrue(top in allowed, f"{name}:{node.lineno} imports {top}")


class InstallDocs(unittest.TestCase):
    """README.md and INSTALL.md give install commands that work."""

    def docs(self):
        return {name: read(os.path.join(TOOL_DIR, name)) for name in ("README.md", "INSTALL.md")}

    def test_no_doc_tells_uv_to_install_from_git(self):
        # uv cannot fetch a SHA-256 repository. A uv git command may only appear in
        # backticks inside a sentence that explains that it fails, never in a code block.
        for name, text in self.docs().items():
            for block in re.findall(r"```[a-z]*\n(.*?)```", text, re.S):
                self.assertNotRegex(block, r"uv add git\+", name)
                self.assertNotRegex(block, r"(?m)^roadmap-assist = \{ git", name)

    def test_the_uv_source_is_the_wheel_of_this_version(self):
        wheel = f"roadmap_assist-{roadmap_assist.__version__}-py3-none-any.whl"
        for name, text in self.docs().items():
            with self.subTest(doc=name):
                self.assertIn(f'roadmap-assist = {{ path = "vendor/{wheel}" }}', text)
                for found in re.findall(r"roadmap_assist-[0-9.]+-py3-none-any\.whl", text):
                    self.assertEqual(found, wheel)

    def test_the_example_tags_are_this_version(self):
        tag = f"v{roadmap_assist.__version__}"
        for name, text in self.docs().items():
            for found in re.findall(r"roadmap-assist@(v[0-9.]+[0-9])", text):
                self.assertEqual(found, tag, name)

    def test_a_workflow_attaches_the_wheel_to_each_version_tag(self):
        text = read(os.path.join(TOOL_DIR, ".github", "workflows", "release.yml"))
        self.assertRegex(text, r'tags: \["v\*"\]')
        self.assertIn("pip wheel --no-deps -w dist .", text)
        self.assertIn("gh release upload", text)


class SourceShim(unittest.TestCase):
    def test_roadmap_py_runs_in_isolated_mode(self):
        proc = subprocess.run(
            [sys.executable, "-I", os.path.join(TOOL_DIR, "roadmap.py"), "--file", "basic.md", "check"],
            cwd=SAMPLES, capture_output=True, text=True,
        )
        self.assertEqual((proc.returncode, proc.stdout), (0, ""), proc.stderr)


@unittest.skipUnless(os.environ.get(INSTALL_GUARD), f"set {INSTALL_GUARD}=1 to build and install the package")
class Install(unittest.TestCase):
    """Install the checkout in a new venv, then run the command and the import there.

    pip downloads setuptools to build the package, so this test needs the network.
    """

    def test_an_installed_package_runs(self):
        root = tempfile.mkdtemp(prefix="roadmap-install-")
        try:
            venv = os.path.join(root, "venv")
            subprocess.run([sys.executable, "-m", "venv", venv], check=True)
            bindir = os.path.join(venv, "Scripts" if os.name == "nt" else "bin")
            python = os.path.join(bindir, "python")
            env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
            proc = subprocess.run(
                [python, "-m", "pip", "install", "--quiet", TOOL_DIR],
                env=env, capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr[-3000:])

            work = os.path.join(root, "work")
            shutil.copytree(SAMPLES, work)
            proc = subprocess.run(
                [os.path.join(bindir, "roadmap"), "--file", "basic.md", "check"],
                cwd=work, env=env, capture_output=True, text=True,
            )
            self.assertEqual((proc.returncode, proc.stdout), (0, ""), proc.stderr)

            proc = subprocess.run(
                [os.path.join(bindir, "roadmap"), "skill", "--install"],
                cwd=work, env=env, capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(os.path.exists(os.path.join(work, ".claude", "skills", "roadmap", "SKILL.md")))

            code = "import roadmap_assist as r; print(r.schema()['type'], r.__version__)"
            proc = subprocess.run([python, "-c", code], cwd=work, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.split()[0], "object")
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
