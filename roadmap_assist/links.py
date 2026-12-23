"""Read the roadmap files that the profile table `links` names.

A file of the links table is a path relative to the roadmap file. The tool reads each
linked file once, and does not follow the links of a linked file.
"""

import os

from .document import load


class Linked:
    """One row of the links table, with the linked file or the reason it was not read."""

    def __init__(self, file, prefixes, line, doc, error):
        self.file = file
        self.prefixes = prefixes
        self.line = line
        self.doc = doc  # a Document, or None when the file cannot be read
        self.error = error  # why the file cannot be read, or None

    def record(self, rid):
        """Return the record with this id in the linked file, or None."""
        if self.doc is None:
            return None
        r = self.doc.record(rid)
        return r if r is not None and r.type is not None else None

    def done_value(self):
        return self.doc.profile.doc("Done value", "done")


def linked(doc):
    """Return a Linked for each row of the links table, in table order."""
    if doc.linked is None:
        base = os.path.dirname(os.path.abspath(doc.path))
        out = []
        for file, prefixes, line in doc.profile.links or []:
            ldoc, error = None, None
            try:
                ldoc = load(os.path.join(base, file))
            except FileNotFoundError:
                error = "the file does not exist"
            except UnicodeDecodeError:
                error = "the file is not UTF-8"
            except OSError as err:
                error = err.strerror or str(err)
            out.append(Linked(file, prefixes, line, ldoc, error))
        doc.linked = out
    return doc.linked


def link_of(doc, rid):
    """Return the Linked whose prefixes hold the prefix of this id, or None.

    An id with a prefix of the file itself is never linked.
    """
    if doc.profile.is_id(rid):
        return None
    row = doc.profile.link_for(rid)
    if row is None:
        return None
    for lk in linked(doc):
        if lk.line == row[2]:
            return lk
    return None
