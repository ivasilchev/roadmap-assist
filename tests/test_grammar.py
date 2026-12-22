"""FORMAT.md and roadmap.ebnf name the same grammar rules."""

import os
import re
import unittest

from helpers import TOOL_DIR, read


def _grammar_rules():
    text = re.sub(r"/\*.*?\*/", "", read(os.path.join(TOOL_DIR, "roadmap.ebnf")), flags=re.S)
    return set(re.findall(r"^([A-Za-z][A-Za-z0-9-]*)\s+::=", text, re.M))


def _format_rules():
    text = read(os.path.join(TOOL_DIR, "FORMAT.md"))
    part = text.split("## Grammar rules", 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"^\| `([a-z-]+)` \|", part, re.M))


class Grammar(unittest.TestCase):
    def test_each_rule_that_format_md_names_is_in_the_grammar(self):
        named = _format_rules()
        self.assertGreaterEqual(len(named), 10)
        self.assertLessEqual(named, _grammar_rules(), named - _grammar_rules())

    def test_each_rule_that_the_grammar_uses_is_defined(self):
        text = re.sub(r"/\*.*?\*/", "", read(os.path.join(TOOL_DIR, "roadmap.ebnf")), flags=re.S)
        text = re.sub(r"'[^']*'|\[[^\]]*\]|#x[0-9A-Fa-f]+", " ", text)
        used = set(re.findall(r"[A-Za-z][A-Za-z0-9-]*", text))
        self.assertLessEqual(used, _grammar_rules(), used - _grammar_rules())


if __name__ == "__main__":
    unittest.main()
