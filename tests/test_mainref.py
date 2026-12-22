"""next-id counts this file, the file on main and the held-ids table, and nothing else.

Each test builds a temporary repository with a bare remote, so that main is a real
`origin/main` ref, as in a clone.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

from helpers import SAMPLES, read, run, write

OLD_FORMAT = """# Old roadmap

| Id | Item | Kind | Status |
|---|---|---|---|
| R-002 | Export a library | `feature` | `not started` |
| R-020 | An item that main in the old format holds | `feature` | `not started` |

### R-020 — An item that main in the old format holds

- **Kind**: `feature` · **Status**: `not started` · **Gate**: —
"""

EVIL = "main;touch${IFS}owned"


@unittest.skipIf(shutil.which("git") is None, "git is not installed")
class Main(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="roadmap-git-")
        home = os.path.join(self.root, "home")
        os.mkdir(home)
        write(os.path.join(home, ".gitconfig"), "[user]\n\tname = Test\n\temail = test@example.com\n")
        self.env = {
            "HOME": home,
            "GIT_CONFIG_GLOBAL": os.path.join(home, ".gitconfig"),
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        self.remote = os.path.join(self.root, "origin.git")
        self.work = os.path.join(self.root, "work")
        self.git("init", "-q", "--bare", "-b", "main", self.remote, cwd=self.root)
        self.git("clone", "-q", self.remote, self.work, cwd=self.root)
        self.git("switch", "-q", "-c", "main")
        self.path = os.path.join(self.work, "ROADMAP.md")
        shutil.copy(os.path.join(SAMPLES, "basic.md"), self.path)
        self.commit("main")
        self.git("push", "-q", "origin", "main")

    def tearDown(self):
        shutil.rmtree(self.root)

    def git(self, *args, cwd=None):
        env = dict(os.environ)
        env.update(self.env)
        subprocess.run(["git", *args], cwd=cwd or self.work, env=env, check=True, capture_output=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def add(self, rid):
        """Add a compact record with this id to the working file."""
        write(self.path, read(self.path).replace(
            "- **R-006** Offline capture queue",
            f"- **{rid}** An added item.\n- **R-006** Offline capture queue",
        ))

    def push(self, branch, rid=None, text=None):
        """Push a branch from main that adds a record or holds `text`."""
        self.git("switch", "-q", "-c", branch, "main")
        if text is not None:
            write(self.path, text)
        if rid:
            self.add(rid)
        self.commit(branch)
        self.git("push", "-q", "origin", branch)
        self.git("switch", "-q", "main")

    def tool(self, *args):
        return run(["--file", self.path, *args], cwd=self.work, env=self.env)

    def test_on_main_the_file_and_main_agree(self):
        code, out, err = self.tool("next-id")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "R-007")
        self.assertIn("counted: this file, the held-ids table, origin/main", err)

    def test_an_id_that_main_took_after_the_branch_was_cut(self):
        self.git("switch", "-q", "-c", "change/mine")
        self.git("switch", "-q", "main")
        self.add("R-012")
        self.commit("main takes R-012")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "change/mine")
        self.git("fetch", "-q", "origin")
        _, out, _ = self.tool("next-id")
        self.assertEqual(out.strip(), "R-013")

    def test_an_id_on_this_branch_only(self):
        self.git("switch", "-q", "-c", "change/mine")
        self.add("R-012")
        _, out, _ = self.tool("next-id")
        self.assertEqual(out.strip(), "R-013")

    def test_an_id_that_only_another_branch_uses_is_not_counted(self):
        self.push("change/other", rid="R-012")
        self.git("switch", "-q", "-c", "change/mine", "main")
        self.git("fetch", "-q", "origin")
        _, out, err = self.tool("next-id", "--json")
        data = json.loads(out)
        self.assertEqual(data["next"], "R-007")
        self.assertNotIn("change/other", out + err)

    def test_main_in_the_old_format(self):
        self.push("old", text=OLD_FORMAT)
        self.git("fetch", "-q", "origin")
        _, out, _ = self.tool("--main-ref", "origin/old", "next-id", "--json")
        data = json.loads(out)
        self.assertEqual(data["next"], "R-021")
        self.assertEqual(data["counted"], ["this file", "the held-ids table", "origin/old"])

    def test_main_is_not_there(self):
        code, out, err = self.tool("--main-ref", "origin/nothing", "next-id")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "R-007")
        self.assertIn("main was not read: `origin/nothing` was not found", err)

    def test_main_has_no_roadmap_file(self):
        self.push("empty", text="")
        self.git("switch", "-q", "empty")
        self.git("rm", "-q", "ROADMAP.md")
        self.commit("no roadmap")
        self.git("push", "-q", "origin", "empty")
        self.git("switch", "-q", "main")
        self.git("fetch", "-q", "origin")
        _, out, err = self.tool("--main-ref", "origin/empty", "next-id")
        self.assertEqual(out.strip(), "R-007")
        self.assertIn("has no file at `ROADMAP.md`", err)

    def test_the_check_reads_no_git(self):
        self.push("change/other", rid="R-012")
        self.git("switch", "-q", "-c", "change/mine", "main")
        self.add("R-012")
        self.git("fetch", "-q", "origin")
        self.tool("fmt")
        code, out, err = self.tool("check")
        self.assertEqual((code, out, err), (0, "", ""))

    def test_a_main_ref_with_shell_characters_runs_nothing(self):
        code, out, err = self.tool("--main-ref", EVIL, "next-id")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "R-007")
        self.assertIn("main was not read", err)
        for folder, _, files in os.walk(self.root):
            self.assertNotIn("owned", files, folder)

    def test_outside_a_git_repository(self):
        plain = os.path.join(self.root, "plain")
        os.mkdir(plain)
        path = os.path.join(plain, "ROADMAP.md")
        shutil.copy(os.path.join(SAMPLES, "basic.md"), path)
        code, out, err = run(["--file", path, "next-id"], cwd=plain, env=self.env)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "R-007")
        self.assertIn("not in a git repository", err)


if __name__ == "__main__":
    unittest.main()
