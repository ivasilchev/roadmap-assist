"""Read the ids in the roadmap on main, so that next-id does not take one that main uses.

Every git call passes its arguments as a list and never runs through a shell. The text
that comes back is data: it is only searched for ids. The tool reads no other branch.
"""

import os
import re
import subprocess
from typing import NamedTuple

from .document import FENCE


class GitError(Exception):
    pass


def _git(args, cwd):
    try:
        proc = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
        )
    except FileNotFoundError as err:
        raise GitError("git is not installed") from err
    return proc.returncode, proc.stdout, proc.stderr


class Repo:
    """The git repository that holds a roadmap file."""

    def __init__(self, path):
        self.folder = os.path.dirname(os.path.abspath(path)) or "."
        code, out, _ = _git(["rev-parse", "--show-toplevel"], self.folder)
        if code != 0:
            raise GitError("the file is not in a git repository")
        self.top = out.strip()
        self.rel = os.path.relpath(os.path.realpath(path), os.path.realpath(self.top))
        self.rel = self.rel.replace(os.sep, "/")

    def has_ref(self, ref):
        code, _, _ = _git(["rev-parse", "--verify", "--quiet", "--end-of-options", ref + "^{commit}"], self.top)
        return code == 0

    def read(self, ref):
        """Return the roadmap text at a ref, or None when the ref has no such file."""
        code, out, _ = _git(["show", "--no-color", "--end-of-options", f"{ref}:{self.rel}"], self.top)
        return out if code == 0 else None


def loose_ids(text, prefixes):
    """Find ids on lines that start a record in this format or in the older one.

    The lines are a heading `### <id>`, a table row `| <id> |` and a bullet
    `- **<id>**`, outside code fences. Main can still hold a file in an older format,
    so this reads only these line starts and nothing else.
    """
    if not prefixes:
        return set()
    alt = "|".join(re.escape(p) for p in sorted(prefixes, key=len, reverse=True))
    pat = re.compile(rf"^(?:### |\| |- \*\*)((?:{alt})-?\d+)(?=[\s*|]|$)")
    found = set()
    in_fence = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            m = pat.match(line)
            if m:
                found.add(m.group(1))
    return found


def main_ids(path, prefixes, main_ref="origin/main"):
    """Return (ids, note). `ids` is None, and `note` says why, when main was not read."""
    try:
        repo = Repo(path)
    except GitError as err:
        return None, f"main was not read: {err}"
    if not repo.has_ref(main_ref):
        return None, f"main was not read: `{main_ref}` was not found; run `git fetch`"
    text = repo.read(main_ref)
    if text is None:
        return None, f"main was not read: `{main_ref}` has no file at `{repo.rel}`"
    return loose_ids(text, prefixes), None


class NextId(NamedTuple):
    """The result of next_id: the id, its prefix, the sources counted, and notes."""

    prefix: str
    next: str
    counted: list
    notes: list


def next_id(doc, prefix=None, main_ref="origin/main"):
    """Return the next free id as a NextId.

    The id is one more than the highest id in the file, in the held-ids table and in
    the file on `main_ref`. `prefix` defaults to the first prefix of the profile.
    Raise ValueError when `prefix` is not a prefix of the profile.
    """
    from .views import file_ids, next_free

    prefixes = doc.profile.prefixes
    prefix = prefix or (prefixes[0] if prefixes else None)
    if prefix not in prefixes:
        raise ValueError(f"`{prefix}` is not a prefix in the profile: " + ", ".join(prefixes))
    ids = file_ids(doc)
    counted = ["this file", "the held-ids table"]
    found, note = main_ids(doc.path, prefixes, main_ref)
    if found is not None:
        ids |= found
        counted.append(main_ref)
    return NextId(prefix, next_free(prefix, ids), counted, [note] if note else [])
