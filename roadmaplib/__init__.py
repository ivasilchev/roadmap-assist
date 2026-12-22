"""Read, check and format roadmap files in the roadmap/1 format.

The format is in FORMAT.md, next to this package. The package uses only the Python
standard library and knows nothing about the project that uses it: every rule comes
from the profile tables inside the roadmap file.
"""

from .document import load, parse_text

FORMAT = "roadmap/1"

__all__ = ["FORMAT", "load", "parse_text"]
