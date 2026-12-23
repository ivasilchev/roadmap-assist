"""Parse a roadmap/1 file into sections, records, views and tables.

The parser reads the file twice. The first pass finds the profile tables, because the
profile says which headings are records. The second pass reads everything else.
"""

import re

from . import profile as profile_mod
from .text import Table

H2 = re.compile(r"^## (?:(\d+)\. )?(.+)$")
H3 = re.compile(r"^### (.+)$")
RECORD_HEAD = re.compile(r"^### (\S+) — (.+)$")
NUMBERED_SUB = re.compile(r"^(\d+(?:\.\d+)+) (.+)$")
FIELD = re.compile(r"^- \*\*([^*]+)\*\*:(?: (.*))?$")
COMPACT = re.compile(r"^- \*\*(\S+)\*\* (.+)$")
COMPACT_STATUS = re.compile(r"^(.+?) — `([^`]+)`(?::(?: (.*))?)?$")
GROUP = re.compile(r"^\*\*([^*]+)\*\*(?: — (.+))?$")
VIEW_OPEN = re.compile(r"^<!-- view: ([A-Za-z0-9-]+) -->$")
VIEW_CLOSE = "<!-- /view -->"
PROFILE_OPEN = re.compile(r"^<!-- profile: ([A-Za-z0-9-]+)(?: ([A-Za-z0-9-]+))? -->$")
PROFILE_CLOSE = "<!-- /profile -->"
FENCE = re.compile(r"^(```|~~~)")
END = "---"


class Field:
    def __init__(self, name, first, line):
        self.name = name
        self.parts = [first]
        self.line = line
        self.continued = False

    @property
    def raw(self):
        return " ".join(p for p in self.parts if p != "")


class Record:
    def __init__(self, rid, title, form, line, section, subsection, group, position):
        self.id = rid
        self.title = title
        self.form = form
        self.line = line
        self.end_line = line
        self.section = section
        self.subsection = subsection
        self.group = group
        self.position = position
        self.type = None
        self.fields = []
        self.values = {}
        # compact records only
        self.title_parts = [title]
        self.status = None
        self.status_explicit = False
        self.note_parts = []

    def field(self, name):
        for f in self.fields:
            if f.name == name:
                return f
        return None


class View:
    def __init__(self, name, line, section):
        self.name = name
        self.line = line
        self.close_line = None
        self.content = []
        self.section = section
        self.broken = False


class Document:
    def __init__(self, path, lines, final_newline):
        self.path = path
        self.lines = lines
        self.final_newline = final_newline
        self.profile = None
        self.records = []
        self.views = []
        self.tables = []  # (section, Table) for tables outside markers
        self.sections = []  # (id, title, line)
        self.problems = []  # (line, subject, message)
        self.has_cr = False
        self.linked = None  # filled by links.linked() on first use

    def problem(self, line, subject, message):
        self.problems.append((line, subject, message))

    def record(self, rid):
        for r in self.records:
            if r.id == rid:
                return r
        return None

    def ids(self):
        return [r.id for r in self.records]

    def declared_tables(self):
        """Return {name: Table or None} for the declared tables of the profile.

        The n-th declared table of a section is the n-th table in that section, so two
        declared tables can share a section.
        """
        out = {}
        used = {}
        for name, section, _, _ in self.profile.declared_tables:
            n = used.get(section, 0)
            used[section] = n + 1
            tables = [t for sec, t in self.tables if sec == section]
            out[name] = tables[n] if n < len(tables) else None
        return out


def load(path):
    with open(path, "rb") as fh:
        data = fh.read()
    text = data.decode("utf-8")
    return parse_text(text, path)


def parse_text(text, path="ROADMAP.md"):
    has_cr = "\r" in text
    if has_cr:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
    final_newline = text.endswith("\n")
    body = text[:-1] if final_newline else text
    lines = body.split("\n")
    doc = Document(path, lines, final_newline)
    doc.has_cr = has_cr
    if has_cr:
        doc.problem(1, "file", "the file must use LF line ends, and it has CR characters")
    doc.profile = profile_mod.build(_profile_blocks(lines, doc))
    doc.problems.extend(doc.profile.problems)
    _parse(doc)
    from .values import resolve

    resolve(doc)
    return doc


def _profile_blocks(lines, doc):
    blocks = []
    in_fence = False
    current = None
    for i, line in enumerate(lines, 1):
        if current is None and FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if current is not None:
            if line == PROFILE_CLOSE:
                blocks.append(current)
                current = None
                continue
            if line.startswith("#") or PROFILE_OPEN.match(line):
                # A heading or a new block ends a block that was never closed.
                doc.problem(current[3], f"profile {current[0]}", "the profile block has no `<!-- /profile -->` line")
                blocks.append(current)
                current = None
            elif line.startswith("|"):
                current[2].add(i, line)
                continue
            else:
                if line.strip() and not current[4]:
                    doc.problem(i, f"profile {current[0]}", "a profile block holds one table and nothing else")
                    current[4].append(i)
                continue
        m = PROFILE_OPEN.match(line)
        if m:
            current = (m.group(1), m.group(2), Table(i + 1), i, [])
    if current is not None:
        doc.problem(current[3], f"profile {current[0]}", "the profile block has no `<!-- /profile -->` line")
        blocks.append(current)
    return [b[:4] for b in blocks]


def _parse(doc):
    prof = doc.profile
    compact_sections = prof.compact_sections()
    h2 = None
    section = None
    subsection = None
    group = None
    in_fence = False
    fence_line = 0
    record = None
    phase = None
    compact = None
    view = None
    in_profile = False
    table = None
    positions = {}

    def next_position(sec):
        positions[sec] = positions.get(sec, 0) + 1
        return positions[sec]

    def close_table():
        nonlocal table
        if table is not None:
            doc.tables.append((section, table))
            table = None

    def close_record(line_no, ended):
        nonlocal record, phase
        if not ended:
            doc.problem(record.line, record.id, "the record has no end line `---`")
        record.end_line = line_no
        doc.records.append(record)
        record = None
        phase = None

    i = 0
    n = len(doc.lines)
    while i < n:
        line = doc.lines[i]
        ln = i + 1

        # --- inside a full record -------------------------------------------
        if record is not None:
            if phase == "head":
                phase = "fields"
                if line == "":
                    i += 1
                    continue
                doc.problem(ln, record.id, "the heading needs a blank line after it")
            if line == END:
                if phase != "blank":
                    doc.problem(ln, record.id, "the end line `---` needs a blank line before it")
                close_record(ln, True)
                i += 1
                continue
            if line == "":
                phase = "blank"
                i += 1
                continue
            m = FIELD.match(line)
            if m:
                if phase == "blank":
                    doc.problem(ln, record.id, "a record has no blank line between its fields")
                    phase = "fields"
                record.fields.append(Field(m.group(1), m.group(2) or "", ln))
                i += 1
                continue
            if line.startswith("  ") and line.strip() and record.fields and phase == "fields":
                f = record.fields[-1]
                f.parts.append(line.strip())
                f.continued = True
                i += 1
                continue
            if line.startswith("#") or VIEW_OPEN.match(line) or PROFILE_OPEN.match(line):
                close_record(ln - 1, False)
                continue  # read this line again, outside the record
            if phase == "blank":
                close_record(ln - 1, False)
                continue
            doc.problem(ln, record.id, "this line is not a field, a continuation line or the end line")
            i += 1
            continue

        # --- inside a compact record -----------------------------------------
        if compact is not None:
            if line.startswith("  ") and line.strip():
                if compact.status_explicit:
                    compact.note_parts.append(line.strip())
                else:
                    compact.title_parts.append(line.strip())
                compact.end_line = ln
                i += 1
                continue
            doc.records.append(compact)
            compact = None

        # --- inside a fence ---------------------------------------------------
        if in_fence:
            if FENCE.match(line):
                in_fence = False
            i += 1
            continue

        # --- inside a profile block (already read in the first pass) ----------
        if in_profile:
            if line == PROFILE_CLOSE:
                in_profile = False
                i += 1
                continue
            if not (line.startswith("#") or PROFILE_OPEN.match(line)):
                i += 1
                continue
            in_profile = False  # never closed: the first pass reported it

        # --- inside a view ---------------------------------------------------
        if view is not None:
            if line == VIEW_CLOSE:
                view.close_line = ln
                doc.views.append(view)
                view = None
            elif VIEW_OPEN.match(line):
                doc.problem(ln, f"view {view.name}", "a view starts inside another view")
                view.broken = True
                view.content.append(line)
            else:
                view.content.append(line)
            i += 1
            continue

        # --- outside everything -----------------------------------------------
        if not line.startswith("|"):
            close_table()

        if FENCE.match(line):
            in_fence = True
            fence_line = ln
        elif VIEW_OPEN.match(line):
            view = View(VIEW_OPEN.match(line).group(1), ln, section)
        elif line == VIEW_CLOSE:
            doc.problem(ln, "view", "`<!-- /view -->` closes no view")
        elif PROFILE_OPEN.match(line):
            in_profile = True
        elif line == PROFILE_CLOSE:
            doc.problem(ln, "profile", "`<!-- /profile -->` closes no profile block")
        elif line.startswith("## "):
            m = H2.match(line)
            if m is None or not m.group(2).strip():
                doc.problem(ln, "heading", "the heading has no text")
            else:
                h2 = m.group(1) or m.group(2)
                section = h2
                subsection = None
                group = None
                doc.sections.append((h2, m.group(2), ln))
        elif line.startswith("### "):
            m = RECORD_HEAD.match(line)
            prefix = prof.id_like(m.group(1)) if m else None
            first = line[4:].split(" ", 1)[0]
            if m and prefix is not None:
                rid = m.group(1)
                record = Record(rid, m.group(2), "full", ln, section, subsection, None, next_position(section))
                phase = "head"
            elif prof.id_like(first) is not None:
                # An id with a hyphen, an en dash or no dash before the title: still a
                # record, so that it does not vanish, but the heading is wrong.
                title = line[4 + len(first):].strip().lstrip("-\u2013\u2014:").strip()
                doc.problem(ln, first, "a record heading needs ` \u2014 ` (an em dash with spaces) between the id and the title")
                record = Record(first, title, "full", ln, section, subsection, None, next_position(section))
                phase = "head"
            elif not line[4:].strip():
                doc.problem(ln, "heading", "the heading has no text")
            else:
                title = H3.match(line).group(1)
                sub = NUMBERED_SUB.match(title)
                if sub:
                    section = sub.group(1)
                    subsection = None
                    doc.sections.append((section, sub.group(2), ln))
                else:
                    # FORMAT.md: an unnumbered heading names a part of its section and
                    # does not change the section, also inside a numbered subsection.
                    subsection = title
                group = None
        elif section in compact_sections and COMPACT.match(line):
            m = COMPACT.match(line)
            rid = m.group(1)
            if prof.id_like(rid) is not None:
                compact = Record(rid, "", "compact", ln, section, subsection, group, next_position(section))
                rest = m.group(2)
                sm = COMPACT_STATUS.match(rest)
                if sm:
                    compact.title_parts = [sm.group(1)]
                    compact.status = sm.group(2)
                    compact.status_explicit = True
                    if sm.group(3):
                        compact.note_parts.append(sm.group(3))
                else:
                    compact.title_parts = [rest]
        elif section in compact_sections and GROUP.match(line):
            group = GROUP.match(line).group(1)
        elif line.startswith("|"):
            if table is None:
                table = Table(ln)
            table.add(ln, line)
        i += 1

    if record is not None:
        close_record(n, False)
    if compact is not None:
        doc.records.append(compact)
    close_table()
    if view is not None:
        doc.problem(view.line, f"view {view.name}", "the view has no `<!-- /view -->` line")
        view.broken = True
        doc.views.append(view)
    if in_fence:
        doc.problem(fence_line, "fence", "the code fence is not closed")
    for r in doc.records:
        if r.form == "compact":
            r.title = " ".join(r.title_parts)
