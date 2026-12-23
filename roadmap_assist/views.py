"""Build views from records, and rewrite the views of a file."""

import os
import re
import tempfile

from .text import EMPTY, escape_cell, key
from .values import plain


def id_number(prefix, rid):
    rest = rid[len(prefix):]
    m = re.fullmatch(r"-?(\d+)", rest)
    return (int(m.group(1)), len(m.group(1))) if m else None


def next_free(prefix, ids):
    """Return the next free id for a prefix, given an iterable of ids."""
    best, width = 0, 0
    for rid in ids:
        if rid.startswith(prefix):
            num = id_number(prefix, rid)
            if num:
                best = max(best, num[0])
                width = max(width, num[1])
    return f"{prefix}{str(best + 1).zfill(width or 3)}"


def file_ids(doc):
    ids = set(doc.ids())
    ids.update(rid for rid, _, _ in doc.profile.held_ids)
    return ids


def _cell(doc, record, source):
    if source == "Id":
        return record.id
    if source == "Title":
        return record.title
    value = record.values.get(key(source))
    rule = doc.profile.field_rule(record.type, source)
    if value is None or value == []:
        return EMPTY
    if rule and rule.type == "id-notes":
        return "; ".join(f"{v['id']}: {v['note']}" if v["note"] else v["id"] for v in value)
    if isinstance(value, list):
        return ", ".join(value)
    if rule and rule.type == "enum" or (rule is None and source == "Status"):
        return f"`{value}`"
    if rule and rule.type in ("name", "change"):
        return f"`{value}`"
    return str(value)


def _selected(doc, rule):
    out = []
    for r in doc.records:
        if r.type not in rule.records:
            continue
        if rule.section and r.section != rule.section:
            continue
        ok = True
        for fname, want in rule.filters:
            got = r.values.get(key(fname))
            if isinstance(got, list):
                ok = want in plain(got)
            else:
                ok = got == want
            if not ok:
                break
        if ok:
            out.append(r)
    return out


def render(doc, rule):
    """Return the lines of a view, without its markers."""
    header = [h for h, _ in rule.columns]
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join("---" for _ in header) + "|",
    ]
    for r in _selected(doc, rule):
        cells = [escape_cell(_cell(doc, r, src)) for _, src in rule.columns]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def stale_views(doc):
    """Return (view, expected lines) for each view that differs from its records."""
    out = []
    for v in doc.views:
        rule = doc.profile.views.get(v.name)
        if rule is None or v.broken:
            continue
        expected = render(doc, rule)
        if v.content != expected:
            out.append((v, expected))
    return out


def formatted_text(doc):
    """Return the whole file with every view rebuilt, and the names of changed views."""
    lines = list(doc.lines)
    changed = []
    # Replace from the bottom, so that earlier line numbers stay right.
    for v in sorted(doc.views, key=lambda x: x.line, reverse=True):
        rule = doc.profile.views.get(v.name)
        if rule is None or v.close_line is None or v.broken:
            continue
        expected = render(doc, rule)
        if v.content != expected:
            changed.append(v.name)
            lines[v.line: v.close_line - 1] = expected
    text = "\n".join(lines) + ("\n" if doc.final_newline else "")
    return text, list(reversed(changed))


def write_atomic(path, text):
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".roadmap-", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        mode = os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
