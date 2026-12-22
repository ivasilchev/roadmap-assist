"""A small JSON Schema validator for the keywords that roadmap.schema.json uses.

The tests use it so that they need only the Python standard library. It supports
type, enum, pattern, properties, required, additionalProperties and items. Other
keywords are listed in SUPPORTED so that a test can make sure that the schema uses
nothing else.
"""

import re

SUPPORTED = {
    "$schema", "$id", "title", "description",
    "type", "enum", "pattern", "properties", "required", "additionalProperties", "items",
}

_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "null": type(None),
}


def keywords(schema, found=None):
    """Return every keyword that a schema uses, at any depth."""
    found = set() if found is None else found
    if isinstance(schema, dict):
        for k, v in schema.items():
            found.add(k)
            if k == "properties":
                for sub in v.values():
                    keywords(sub, found)
            elif k in ("additionalProperties", "items") and isinstance(v, dict):
                keywords(v, found)
    return found


def _is(value, name):
    if name == "integer" and isinstance(value, bool):
        return False
    return isinstance(value, _TYPES[name])


def validate(value, schema, path="$"):
    """Return a list of error strings. An empty list means that the value is valid."""
    errors = []
    t = schema.get("type")
    if t is not None:
        names = t if isinstance(t, list) else [t]
        if not any(_is(value, n) for n in names):
            return [f"{path}: expected {t}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if "pattern" in schema and isinstance(value, str) and not re.search(schema["pattern"], value):
        errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for k in schema.get("required", []):
            if k not in value:
                errors.append(f"{path}: missing {k}")
        extra = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                errors.extend(validate(v, props[k], f"{path}.{k}"))
            elif extra is False:
                errors.append(f"{path}: unexpected {k}")
            elif isinstance(extra, dict):
                errors.extend(validate(v, extra, f"{path}.{k}"))
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        for i, v in enumerate(value):
            errors.extend(validate(v, schema["items"], f"{path}[{i}]"))
    return errors
