"""Small text helpers: Markdown table rows, backticks and key names."""

import re

EMPTY = "—"  # the em dash that marks an empty value

_SEPARATOR_CELL = re.compile(r"^:?-{1,}:?$")
_PIPE = re.compile(r"(?<!\\)\|")


def split_row(line):
    """Return the cells of one Markdown table row, without the outer pipes."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [cell.strip().replace("\\|", "|") for cell in _PIPE.split(s)]


def is_separator(cells):
    return bool(cells) and all(_SEPARATOR_CELL.match(c) for c in cells)


def escape_cell(text):
    return text.replace("|", "\\|")


def unquote(text):
    """Remove one pair of backticks around a whole value."""
    t = text.strip()
    if len(t) >= 2 and t.startswith("`") and t.endswith("`") and t.count("`") == 2:
        return t[1:-1]
    return t


def key(name):
    """Turn a field or column name into an export key: "Done when" -> "done_when"."""
    k = re.sub(r"[^0-9a-z]+", "_", name.lower()).strip("_")
    return k or "_"


def split_list(text):
    """Split a comma-separated value. The empty marker gives an empty list."""
    t = text.strip()
    if t in ("", EMPTY):
        return []
    return [part.strip() for part in t.split(",")]


class Table:
    """A Markdown table: its header, its rows and the line of each row."""

    def __init__(self, line):
        self.line = line
        self.header = []
        self.rows = []
        self.row_lines = []
        self.separator_seen = False

    def add(self, line_no, text):
        cells = split_row(text)
        if not self.header:
            self.header = cells
        elif not self.separator_seen and is_separator(cells):
            self.separator_seen = True
        else:
            self.rows.append(cells)
            self.row_lines.append(line_no)

    def dicts(self):
        out = []
        for cells in self.rows:
            row = {}
            for i, name in enumerate(self.header):
                row[name] = cells[i] if i < len(cells) else ""
            out.append(row)
        return out
