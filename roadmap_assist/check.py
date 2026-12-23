"""Find every problem in a parsed roadmap."""

import os
import re
from typing import NamedTuple

from .links import link_of, linked
from .text import key
from .values import ids_of
from .values import NAME as _NAME
from .views import stale_views


class Problem(NamedTuple):
    """One problem in a roadmap file. It unpacks as (line, subject, message)."""

    line: int
    subject: str
    message: str


def problems(doc, changes_dir=None):
    """Return a sorted list of Problem, each one (line, subject, message).

    `changes_dir` turns on the check of `change` values.
    """
    out = list(doc.problems)
    prof = doc.profile

    # Ids are unique.
    first = {}
    for r in doc.records:
        if r.id in first:
            out.append((r.line, r.id, f"the id `{r.id}` is used twice (first at line {first[r.id]})"))
        else:
            first[r.id] = r.line

    known = set(first)
    held = {}
    for rid, _, line in prof.held_ids:
        held[rid] = line
        if rid in first:
            out.append((line, rid, f"`{rid}` is in the held-ids table, and a record now uses it; remove the row"))
    known.update(held)

    # Linked files can be read, and have the prefixes that the links table lists.
    own = set(prof.prefixes)
    for lk in linked(doc):
        if lk.error:
            out.append((lk.line, "profile links", f"the linked file `{lk.file}` cannot be read: {lk.error}"))
            continue
        for prefix in lk.prefixes:
            if prefix not in own and prefix not in lk.doc.profile.prefixes:
                out.append((lk.line, "profile links", f"the linked file `{lk.file}` has no prefix `{prefix}`"))

    # Ids in id-list fields name something.
    for r in doc.records:
        if r.form != "full" or r.type is None:
            continue
        for f in r.fields:
            rule = prof.field_rule(r.type, f.name)
            if rule is None:
                continue
            value = r.values.get(key(f.name))
            if rule.type in ("id-list", "id-notes"):
                for rid in ids_of(value):
                    # A value that is not an id has its problem from values.py.
                    if prof.is_id(rid):
                        if rid not in known:
                            out.append((f.line, r.id, f"`{rid}` in `{f.name}` is not a record or a held id"))
                        continue
                    lk = link_of(doc, rid)
                    if lk is not None and lk.doc is not None and lk.record(rid) is None:
                        out.append((f.line, r.id, f"`{rid}` in `{f.name}` is not a record in the linked file `{lk.file}`"))
            if rule.type == "change" and changes_dir and isinstance(value, str) and _NAME.fullmatch(value):
                if not _change_exists(changes_dir, value):
                    out.append((f.line, r.id, f"the change `{value}` is not open or archived in `{changes_dir}`"))

    # Declared tables have their columns.
    found = doc.declared_tables()
    for name, section, columns, line in prof.declared_tables:
        t = found[name]
        if t is None:
            out.append((line, f"table {name}", f"section {section} has no table for `{name}`"))
            continue
        if t.header != columns:
            out.append((t.line, f"table {name}", "the columns are " + ", ".join(t.header) + "; the profile says " + ", ".join(columns)))
        for cells, ln in zip(t.rows, t.row_lines):
            if len(cells) != len(columns):
                out.append((ln, f"table {name}", f"the row has {len(cells)} cells, and the table has {len(columns)} columns"))

    # Views are known and up to date.
    placed = set(v.name for v in doc.views)
    for name, rule in prof.views.items():
        if name not in placed:
            out.append((rule.line, f"view {name}", f"the profile defines the view `{name}`, and the file has no `<!-- view: {name} -->` block"))
    placed = set()
    for v in doc.views:
        if v.broken:
            continue
        if v.name not in prof.views:
            out.append((v.line, f"view {v.name}", f"`{v.name}` is not a view in the profile"))
        elif v.name in placed:
            out.append((v.line, f"view {v.name}", "the view is placed twice"))
        placed.add(v.name)
    for v, _ in stale_views(doc):
        out.append((v.line, f"view {v.name}", "the view is out of date; run the `fmt` command"))

    out.sort(key=lambda p: (p[0], p[1], p[2]))
    return [Problem(*p) for p in out]


def _change_exists(changes_dir, name):
    if os.path.isdir(os.path.join(changes_dir, name)):
        return True
    archive = os.path.join(changes_dir, "archive")
    if os.path.isdir(archive):
        for entry in os.listdir(archive):
            if entry == name or re.fullmatch(r"\d{4}-\d{2}-\d{2}-" + re.escape(name), entry):
                return True
    return False


def format_problem(path, problem):
    line, subject, message = problem
    return f"{path}:{line}: {subject}: {message}"
