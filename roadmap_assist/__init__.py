"""Read, check and format roadmap files in the roadmap/1 format.

The format is in FORMAT.md, in the roadmap-assist repository. The package uses only
the Python standard library and knows nothing about the project that uses it: every
rule comes from the profile tables inside the roadmap file.

The names in __all__ are the public API. The other modules are internal.
"""

import json
from importlib import resources

__version__ = "0.2.1"
FORMAT = "roadmap/1"

from .check import Problem, format_problem  # noqa: E402
from .check import problems as check  # noqa: E402
from .document import Document, Field, Record, load, parse_text  # noqa: E402
from .export import UnknownField, next_item, select, status_of  # noqa: E402
from .export import document_json as to_json  # noqa: E402
from .export import record_json  # noqa: E402
from .mainref import NextId, next_id  # noqa: E402
from .views import formatted_text as format_text  # noqa: E402
from .views import write_atomic  # noqa: E402


def skill():
    """Return the text of the agent skill that ships with the package."""
    from .agent_skill import text

    return text()


def schema():
    """Return the JSON Schema of the export (to_json) as a dict."""
    text = resources.files(__name__).joinpath("roadmap.schema.json").read_text(encoding="utf-8")
    return json.loads(text)


__all__ = [
    "FORMAT",
    "Document",
    "Field",
    "NextId",
    "Problem",
    "Record",
    "UnknownField",
    "__version__",
    "check",
    "format_problem",
    "format_text",
    "load",
    "next_id",
    "next_item",
    "parse_text",
    "record_json",
    "schema",
    "select",
    "skill",
    "status_of",
    "to_json",
    "write_atomic",
]
