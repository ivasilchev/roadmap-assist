"""The profile: the rules that a roadmap file states about itself.

Each profile table sits between `<!-- profile: <name> -->` and `<!-- /profile -->`.
FORMAT.md describes each table and its columns.
"""

import re

from .text import EMPTY, split_list, unquote

FIELD_TYPES = {"enum", "enum-list", "id-list", "id-notes", "date", "name", "change", "text"}
LINE_KINDS = {"short", "prose"}
FORMS = {"full", "compact"}
VIEW_KINDS = {"table"}

KNOWN_TABLES = {
    "document",
    "record-types",
    "fields",
    "vocabulary",
    "sections",
    "views",
    "declared-tables",
    "held-ids",
    "links",
}
REQUIRED_TABLES = ("document", "record-types", "fields")


class ProfileProblem(Exception):
    pass


class RecordType:
    def __init__(self, prefixes, pattern_text, record, form, sections, line):
        self.prefixes = prefixes
        self.pattern_text = pattern_text
        self.pattern = re.compile(pattern_text)
        self.record = record
        self.form = form
        self.sections = sections
        self.line = line

    def matches(self, rid):
        return self.pattern.fullmatch(rid) is not None


class FieldRule:
    def __init__(self, record, name, line_kind, ftype, required, values, line):
        self.record = record
        self.name = name
        self.line_kind = line_kind
        self.type = ftype
        self.required = required  # "yes", "no", or ("if", field, value)
        self.values = values  # vocabulary name or None
        self.line = line


class ViewRule:
    def __init__(self, name, kind, records, section, columns, filters, line):
        self.name = name
        self.kind = kind
        self.records = records
        self.section = section
        self.columns = columns  # list of (header, source)
        self.filters = filters  # list of (field, value)
        self.line = line


class Profile:
    def __init__(self):
        self.document = {}
        self.record_types = []
        self.fields = {}
        self.vocabularies = {}
        self.vocabulary_lines = {}
        self.sections = {}
        self.views = {}
        self.declared_tables = []
        self.held_ids = []
        self.links = None  # list of (file, prefixes, line) when the table exists
        self.problems = []  # list of (line, subject, message)

    # --- queries -------------------------------------------------------------

    @property
    def prefixes(self):
        seen = []
        for rt in self.record_types:
            for p in rt.prefixes:
                if p not in seen:
                    seen.append(p)
        return seen

    def id_like(self, token):
        """Return the prefix when the token looks like an id of this profile."""
        for p in sorted(self.prefixes, key=len, reverse=True):
            if _fits(p, token):
                return p
        return None

    def is_id(self, token):
        """Return True when the token is an id of this profile.

        A record type must have a prefix that the token starts with, followed by
        digits, and its pattern must match the whole token. Record headings and
        `id-list` values use the same rule.
        """
        for rt in self.record_types:
            if rt.matches(token) and any(_fits(p, token) for p in rt.prefixes):
                return True
        return False

    def link_for(self, token):
        """Return the row (file, prefixes, line) of the links table whose prefix the
        token starts with, followed by digits, or None."""
        for row in self.links or []:
            if any(_fits(p, token) for p in row[1]):
                return row
        return None

    def type_for(self, rid, section, form):
        """Return the record type for an id in a section and form, or None."""
        for rt in self.record_types:
            if rt.form == form and rt.matches(rid) and section in rt.sections:
                return rt
        return None

    def patterns_for(self, prefix):
        return [rt.pattern_text for rt in self.record_types if prefix in rt.prefixes]

    def compact_sections(self):
        out = set()
        for rt in self.record_types:
            if rt.form == "compact":
                out.update(rt.sections)
        return out

    def field_rules(self, record):
        return self.fields.get(record, [])

    def field_rule(self, record, name):
        for fr in self.field_rules(record):
            if fr.name == name:
                return fr
        return None

    def vocabulary(self, name):
        return [v for v, _ in self.vocabularies.get(name, [])]

    def default_status(self, section):
        s = self.sections.get(section)
        return s["default_status"] if s else None

    def priority_sections(self):
        return [name for name, s in self.sections.items() if s["order"] == "priority"]

    def doc(self, key_name, default=None):
        return self.document.get(key_name, default)

    # --- export --------------------------------------------------------------

    def to_json(self):
        out = {
            "document": dict(self.document),
            "record_types": [
                {
                    "prefixes": rt.prefixes,
                    "pattern": rt.pattern_text,
                    "record": rt.record,
                    "form": rt.form,
                    "sections": rt.sections,
                }
                for rt in self.record_types
            ],
            "fields": [
                {
                    "record": fr.record,
                    "field": fr.name,
                    "line": fr.line_kind,
                    "type": fr.type,
                    "required": _required_text(fr.required),
                    "values": fr.values,
                }
                for rules in self.fields.values()
                for fr in rules
            ],
            "vocabularies": {
                name: [{"value": v, "meaning": m} for v, m in values]
                for name, values in self.vocabularies.items()
            },
            "sections": [
                {"section": name, "default_status": s["default_status"], "order": s["order"]}
                for name, s in self.sections.items()
            ],
            "views": [
                {
                    "view": v.name,
                    "kind": v.kind,
                    "records": v.records,
                    "section": v.section,
                    "columns": [{"header": h, "source": s} for h, s in v.columns],
                    "filter": [{"field": f, "value": val} for f, val in v.filters],
                }
                for v in self.views.values()
            ],
            "declared_tables": [
                {"table": name, "section": section, "columns": columns}
                for name, section, columns, _ in self.declared_tables
            ],
            "held_ids": [{"id": rid, "held_for": why} for rid, why, _ in self.held_ids],
        }
        # Only a file with a links table has the key, so that the export of a file
        # without one stays as it was.
        if self.links is not None:
            out["links"] = [{"file": f, "prefixes": prefixes} for f, prefixes, _ in self.links]
        return out


def _fits(prefix, token):
    """Return True when the token is the prefix, an optional hyphen and digits."""
    return token.startswith(prefix) and re.fullmatch(r"-?\d+", token[len(prefix):]) is not None


def _required_text(req):
    if isinstance(req, tuple):
        return f"if {req[1]} = {req[2]}"
    return req


def _none(text):
    t = text.strip()
    return None if t in ("", EMPTY) else t


def _cells(table, row, *names):
    out = []
    for i, _ in enumerate(names):
        out.append(row[i] if i < len(row) else "")
    return out


def build(blocks):
    """Build a Profile from the profile blocks found by the parser.

    `blocks` is a list of (name, argument, Table, line).
    """
    p = Profile()
    seen = set()

    def problem(line, subject, message):
        p.problems.append((line, subject, message))

    for name, arg, table, line in blocks:
        if name not in KNOWN_TABLES:
            problem(line, f"profile {name}", f"`{name}` is not a profile table that the format knows")
            continue
        seen.add(name)
        rows = list(zip(table.rows, table.row_lines))
        if name == "document":
            for cells, ln in rows:
                k, v = _cells(table, cells, "Key", "Value")
                p.document[k] = unquote(v)
        elif name == "record-types":
            for cells, ln in rows:
                prefixes, pattern, record, form, sections = _cells(table, cells, *"abcde")
                prefixes = [unquote(x) for x in split_list(prefixes)]
                pattern = unquote(pattern)
                if form not in FORMS:
                    problem(ln, "profile record-types", f"form `{form}` is not `full` or `compact`")
                    continue
                try:
                    p.record_types.append(
                        RecordType(prefixes, pattern, record, form, split_list(sections), ln)
                    )
                except re.error:
                    problem(ln, "profile record-types", f"pattern `{pattern}` is not a valid regular expression")
        elif name == "fields":
            for cells, ln in rows:
                record, fname, line_kind, ftype, required, values = _cells(table, cells, *"abcdef")
                if line_kind not in LINE_KINDS:
                    problem(ln, "profile fields", f"line `{line_kind}` is not `short` or `prose`")
                    continue
                if ftype not in FIELD_TYPES:
                    problem(ln, "profile fields", f"type `{ftype}` is not a known value type")
                    ftype = "text"
                req = _parse_required(required)
                if req is None:
                    problem(ln, "profile fields", f"required `{required}` is not `yes`, `no` or `if <Field> = <value>`")
                    continue
                p.fields.setdefault(record, []).append(
                    FieldRule(record, fname, line_kind, ftype, req, _none(values), ln)
                )
        elif name == "vocabulary":
            if not arg:
                problem(line, "profile vocabulary", "a vocabulary table needs a name: `<!-- profile: vocabulary <name> -->`")
                continue
            p.vocabularies[arg] = [
                (unquote(cells[0]), cells[1] if len(cells) > 1 else "") for cells, _ in rows
            ]
            p.vocabulary_lines[arg] = line
        elif name == "sections":
            for cells, ln in rows:
                section, default, order = _cells(table, cells, *"abc")
                if order.strip() not in ("priority", "none"):
                    problem(ln, "profile sections", f"order `{order.strip()}` is not `priority` or `none`")
                    continue
                p.sections[section] = {
                    "default_status": _none(unquote(default)) if _none(default) else None,
                    "order": order.strip() or "none",
                }
        elif name == "views":
            for cells, ln in rows:
                vname, kind, records, section, columns, filt = _cells(table, cells, *"abcdef")
                if kind not in VIEW_KINDS:
                    problem(ln, f"profile views", f"kind `{kind}` is not `table`")
                    continue
                cols = []
                for part in split_list(columns):
                    if "=" in part:
                        h, s = part.split("=", 1)
                        cols.append((h.strip(), s.strip()))
                    else:
                        cols.append((part, part))
                filters = []
                if _none(filt):
                    for cond in filt.split(" and "):
                        if "=" not in cond:
                            problem(ln, "profile views", f"filter `{cond}` is not `<Field> = <value>`")
                            continue
                        f, v = cond.split("=", 1)
                        filters.append((f.strip(), unquote(v.strip())))
                p.views[vname] = ViewRule(
                    vname, kind, split_list(records), _none(section), cols, filters, ln
                )
        elif name == "declared-tables":
            for cells, ln in rows:
                tname, section, columns = _cells(table, cells, *"abc")
                p.declared_tables.append((tname, section, split_list(columns), ln))
        elif name == "held-ids":
            for cells, ln in rows:
                rid, why = _cells(table, cells, "Id", "Held for")
                p.held_ids.append((rid.strip(), why.strip(), ln))
        elif name == "links":
            p.links = p.links or []
            for cells, ln in rows:
                fname, prefixes = _cells(table, cells, "File", "Prefixes")
                p.links.append((unquote(fname), [unquote(x) for x in split_list(prefixes)], ln))

    own = set(p.prefixes)
    for _, prefixes, ln in p.links or []:
        for prefix in prefixes:
            if prefix in own:
                problem(ln, "profile links", f"`{prefix}` is a prefix of this file; a linked file needs its own prefixes")
    for name in REQUIRED_TABLES:
        if name not in seen:
            problem(1, "profile", f"the profile table `{name}` is missing")
    fmt = p.document.get("Format")
    if "document" in seen and fmt != "roadmap/1":
        problem(1, "profile document", f"Format is `{fmt}`, and this tool reads `roadmap/1`")
    return p


def _parse_required(text):
    t = unquote(text.strip())
    if t in ("yes", "no"):
        return t
    m = re.fullmatch(r"if (.+?) = `?([^`]+)`?", text.strip())
    if m:
        return ("if", m.group(1).strip(), m.group(2).strip())
    return None
