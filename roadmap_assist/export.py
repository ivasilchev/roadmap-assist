"""Turn a parsed roadmap into plain data for JSON, and answer the queries."""

from .links import link_of
from .text import key
from .values import ids_of, plain


def record_json(r):
    out = {
        "type": r.type,
        "form": r.form,
        "id": r.id,
        "title": r.title,
        "section": r.section,
        "subsection": r.subsection,
        "group": r.group,
        "position": r.position,
        "line": r.line,
        "fields": dict(r.values),
    }
    return out


def document_json(doc):
    tables = {}
    for name, table in doc.declared_tables().items():
        rows = []
        if table is not None:
            for row in table.dicts():
                rows.append({key(k): v for k, v in row.items()})
        tables[name] = rows
    return {
        "format": doc.profile.doc("Format"),
        "file": doc.path,
        "document": {key(k): v for k, v in doc.profile.document.items()},
        "profile": doc.profile.to_json(),
        "records": [record_json(r) for r in doc.records if r.type is not None],
        "tables": tables,
    }


def _status_field(doc):
    return key(doc.profile.doc("Status field", "Status"))


def status_of(doc, r):
    return r.values.get(_status_field(doc))


class UnknownField(ValueError):
    pass


def parse_where(text):
    """Turn "Field = value" into (field, value)."""
    if "=" not in text:
        raise ValueError(f"`{text}` is not `<Field> = <value>`")
    field, value = text.split("=", 1)
    return field.strip(), value.strip().strip("`")


def _matches(value, want):
    if isinstance(value, list):
        return want in plain(value)
    return value == want


def select(doc, rtype=None, section=None, status=None, where=()):
    """Return the records that pass every filter, in file order.

    `where` is a list of (field, value). Each field must be a field of some record
    type in the profile; otherwise this raises UnknownField, so that a wrong name
    gives a message, not an empty list.
    """
    known = {fr.name for rules in doc.profile.fields.values() for fr in rules}
    for field, _ in where:
        if field not in known:
            raise UnknownField(f"`{field}` is not a field in the profile; the fields are " + ", ".join(sorted(known)))
    out = []
    for r in doc.records:
        if r.type is None:
            continue
        if rtype and r.type != rtype:
            continue
        if section and r.section != section:
            continue
        if status and status_of(doc, r) != status:
            continue
        if not all(_matches(r.values.get(key(f)), v) for f, v in where):
            continue
        out.append(r)
    return out


def next_item(doc):
    """Return the first record to take, or None.

    The profile names the sections in which order means priority, the status field,
    the value that means done, the values to skip, and the dependency field. A
    dependency in a linked file is done when its status there is the done value of
    that file.
    """
    prof = doc.profile
    done = prof.doc("Done value", "done")
    skip = {v.strip().strip("`") for v in prof.doc("Skip values", "").split(",") if v.strip()}
    skip.add(done)
    dep_key = key(prof.doc("Dependency field", "Depends on"))
    by_id = {r.id: r for r in doc.records}
    for section in prof.priority_sections():
        for r in doc.records:
            if r.section != section or r.type is None:
                continue
            if status_of(doc, r) in skip:
                continue
            deps = ids_of(r.values.get(dep_key))
            if all(_dep_done(doc, by_id, done, d) for d in deps):
                return r
    return None


def _dep_done(doc, by_id, done, rid):
    if rid in by_id:
        return status_of(doc, by_id[rid]) == done
    lk = link_of(doc, rid)
    other = lk.record(rid) if lk is not None else None
    return other is not None and status_of(lk.doc, other) == lk.done_value()
