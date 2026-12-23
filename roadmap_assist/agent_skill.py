"""The agent skill that ships with the package, and its install into a project.

An installed copy ends with a marker line that holds the package version and the
SHA-256 of the text above it. When the text still has that hash, no person changed
it, and an install can replace it. Otherwise an install replaces it only with force.
"""

import hashlib
import os
import re
from importlib import resources

DEFAULT_DIR = os.path.join(".claude", "skills", "roadmap")
_MARKER = re.compile(r"\n<!-- roadmap-assist (\S+) sha256:([0-9a-f]{64}); run `roadmap skill --install` to update this file -->\n\Z")


def text():
    """Return the text of the skill, as it ships in the package."""
    return resources.files(__package__).joinpath("skill", "SKILL.md").read_text(encoding="utf-8")


def _hash(body):
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def installed_text(version):
    body = text()
    return f"{body}\n<!-- roadmap-assist {version} sha256:{_hash(body)}; run `roadmap skill --install` to update this file -->\n"


def install(folder, version, force=False):
    """Write SKILL.md into the folder. Return one of "written", "updated", "current"
    or "changed". "changed" means that a person edited the file, and that nothing was
    written. Raise OSError when the file cannot be read or written."""
    path = os.path.join(folder, "SKILL.md")
    new = installed_text(version)
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as fh:
            old = fh.read()
        if old == new:
            return "current"
        m = _MARKER.search(old)
        unchanged = m is not None and _hash(old[: m.start()]) == m.group(2)
        if not unchanged and not force:
            return "changed"
        result = "updated"
    else:
        result = "written"
    os.makedirs(folder, exist_ok=True)
    from .views import write_atomic

    write_atomic(path, new)
    return result
