"""Give each record its type, and read each field value by the type of its field."""

import re

from .text import EMPTY, key, split_list, unquote

_ENUM = re.compile(r"`([^`]+)`")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
ID = re.compile(r"[A-Z][A-Z0-9]*-?\d+")
NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
_NAME = re.compile(rf"`({NAME.pattern})`")


def resolve(doc):
    prof = doc.profile
    for r in doc.records:
        rt = prof.type_for(r.id, r.section, r.form)
        if rt is None:
            if prof.id_like(r.id) and not any(t.matches(r.id) for t in prof.record_types):
                pats = ", ".join(f"`{p}`" for p in dict.fromkeys(prof.patterns_for(prof.id_like(r.id))))
                doc.problem(r.line, r.id, f"`{r.id}` does not match the pattern {pats}")
            else:
                doc.problem(
                    r.line, r.id,
                    f"no record type allows a {r.form} record with this id in section {r.section}",
                )
            continue
        r.type = rt.record
        if r.form == "compact":
            _resolve_compact(doc, r)
        else:
            _resolve_full(doc, r)


def _resolve_compact(doc, r):
    prof = doc.profile
    rule = prof.field_rule(r.type, "Status")
    if r.status_explicit:
        if rule and rule.values and r.status not in prof.vocabulary(rule.values):
            doc.problem(r.line, r.id, f"`{r.status}` is not a value of the vocabulary `{rule.values}`")
    else:
        r.status = prof.default_status(r.section)
    r.values = {"status": r.status}
    if r.note_parts:
        r.values["note"] = " ".join(r.note_parts)


def _resolve_full(doc, r):
    prof = doc.profile
    rules = prof.field_rules(r.type)
    order = {fr.name: i for i, fr in enumerate(rules)}
    seen = {}
    last = -1
    for f in r.fields:
        rule = prof.field_rule(r.type, f.name)
        if rule is None:
            doc.problem(f.line, r.id, f"`{f.name}` is not a field of the record type `{r.type}`")
            continue
        if f.name in seen:
            doc.problem(f.line, r.id, f"the field `{f.name}` occurs twice (first at line {seen[f.name]})")
            continue
        seen[f.name] = f.line
        if order[f.name] < last:
            doc.problem(f.line, r.id, f"the field `{f.name}` is out of order; the profile lists it earlier")
        last = max(last, order[f.name])
        if f.continued and rule.line_kind == "short":
            doc.problem(f.line, r.id, f"`{f.name}` is a short field and must be on one line")
        value, err = parse_value(prof, rule, f.raw)
        if err:
            doc.problem(f.line, r.id, err)
        r.values[key(f.name)] = value

    for rule in rules:
        if rule.name in seen:
            continue
        req = rule.required
        needed = req == "yes"
        if isinstance(req, tuple):
            cond_rule = prof.field_rule(r.type, req[1])
            actual = r.values.get(key(req[1])) if cond_rule else None
            needed = actual == req[2] or (isinstance(actual, list) and req[2] in actual)
        if needed:
            why = "" if req == "yes" else f" when {req[1]} is `{req[2]}`"
            doc.problem(r.line, r.id, f"the required field `{rule.name}` is missing{why}")


def parse_value(prof, rule, raw):
    """Return (value, problem message or None)."""
    t = raw.strip()
    ft = rule.type
    if ft in ("text",):
        return (None if t in ("", EMPTY) else t), None
    if ft == "enum":
        if t in ("", EMPTY):
            return None, None
        m = _ENUM.fullmatch(t)
        if not m:
            return t, f"`{rule.name}` must be one value in backticks, for example `{_example(prof, rule)}`"
        v = m.group(1)
        if rule.values and v not in prof.vocabulary(rule.values):
            return v, f"`{v}` is not a value of the vocabulary `{rule.values}`"
        return v, None
    if ft == "enum-list":
        items = [unquote(x) for x in split_list(t)]
        if rule.values:
            allowed = prof.vocabulary(rule.values)
            for v in items:
                if v not in allowed:
                    return items, f"`{v}` is not a value of the vocabulary `{rule.values}`"
        return items, None
    if ft == "id-list":
        items = split_list(t)
        for v in items:
            if not ID.fullmatch(v):
                return items, f"`{v}` in `{rule.name}` is not an id"
        return items, None
    if ft == "date":
        if t in ("", EMPTY):
            return None, None
        if not _DATE.fullmatch(t):
            return t, f"`{rule.name}` must be a date in the form YYYY-MM-DD"
        return t, None
    if ft in ("name", "change"):
        if t in ("", EMPTY):
            return None, None
        m = _NAME.fullmatch(t)
        if not m:
            return t, f"`{rule.name}` must be one kebab-case name in backticks"
        return m.group(1), None
    return t, None


def _example(prof, rule):
    values = prof.vocabulary(rule.values) if rule.values else []
    return values[0] if values else "value"
