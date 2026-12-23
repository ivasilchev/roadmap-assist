"""The samples are the definition that a parser in any language can test against."""

import ast
import glob
import json
import os
import re
import unittest

from helpers import ERRORS, PACKAGE, SAMPLES, read, run
from schema_subset import SUPPORTED, keywords, validate


def _schema():
    with open(os.path.join(PACKAGE, "roadmap.schema.json"), encoding="utf-8") as fh:
        return json.load(fh)


class ValidSamples(unittest.TestCase):
    def test_each_sample_exports_its_expected_json(self):
        samples = sorted(glob.glob(os.path.join(SAMPLES, "*.md")))
        self.assertTrue(samples)
        for md in samples:
            name = os.path.basename(md)
            with self.subTest(sample=name):
                code, out, err = run(["--file", name, "export"])
                self.assertEqual(code, 0, err)
                expected = json.loads(read(md[:-3] + ".json"))
                self.assertEqual(json.loads(out), expected)

    def test_each_valid_sample_passes_the_check(self):
        for md in sorted(glob.glob(os.path.join(SAMPLES, "*.md"))):
            with self.subTest(sample=os.path.basename(md)):
                code, out, _ = run(["--file", os.path.basename(md), "check"])
                self.assertEqual((code, out), (0, ""))

    def test_the_spec_kit_sample_names_its_feature_folders(self):
        code, out, _ = run(["--file", "spec-kit.md", "--changes-dir", "spec-kit/specs", "check"])
        self.assertEqual((code, out), (0, ""))

    def test_expected_json_is_valid_against_the_schema(self):
        schema = _schema()
        for js in sorted(glob.glob(os.path.join(SAMPLES, "*.json"))):
            with self.subTest(sample=os.path.basename(js)):
                self.assertEqual(validate(json.loads(read(js)), schema), [])

    def test_the_schema_uses_only_supported_keywords(self):
        used = keywords(_schema())
        self.assertLessEqual(used, SUPPORTED, used - SUPPORTED)


class ErrorSamples(unittest.TestCase):
    def test_the_base_of_the_error_samples_is_valid(self):
        code, out, _ = run(["--file", "valid.md", "--changes-dir", "changes", "check"], cwd=ERRORS)
        self.assertEqual((code, out), (0, ""))

    def test_each_error_sample_reports_its_one_problem(self):
        expected_files = sorted(glob.glob(os.path.join(ERRORS, "*.expected")))
        self.assertGreaterEqual(len(expected_files), 30)
        for exp in expected_files:
            name = os.path.basename(exp)[: -len(".expected")] + ".md"
            with self.subTest(sample=name):
                code, out, _ = run(["--file", name, "--changes-dir", "changes", "check"], cwd=ERRORS)
                self.assertEqual(code, 1)
                self.assertEqual(out, read(exp))
                self.assertEqual(len(out.splitlines()), 1, "a sample has exactly one problem")

    def test_every_error_sample_has_an_expected_file(self):
        for md in glob.glob(os.path.join(ERRORS, "*.md")):
            if os.path.basename(md) == "valid.md":
                continue
            self.assertTrue(os.path.exists(md[:-3] + ".expected"), md)

    def test_each_message_of_the_tool_has_an_error_sample(self):
        # Every problem message in the source must match a line in some .expected
        # file, so that a parser in another language can be tested against all of
        # them.
        expected = "".join(read(p) for p in glob.glob(os.path.join(ERRORS, "*.expected")))
        missing = []
        for pattern, where in message_patterns():
            if not re.search(pattern, expected):
                missing.append(where)
        self.assertEqual(missing, [])


def message_patterns():
    """Yield (regex, place) for the message of each problem in the source.

    A problem is a call `problem(line, subject, message)` or a tuple
    `(line, subject, message)` added to a list. Formatted parts become `.*`.
    """
    for path in sorted(glob.glob(os.path.join(PACKAGE, "*.py"))):
        tree = ast.parse(read(path))
        for node in ast.walk(tree):
            msg = None
            if isinstance(node, ast.Call):
                name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
                if name == "problem" and len(node.args) == 3:
                    msg = node.args[2]
                elif name == "append" and node.args and isinstance(node.args[0], ast.Tuple) and len(node.args[0].elts) == 3:
                    msg = node.args[0].elts[2]
            if msg is None:
                continue
            yield _regex(msg), f"{os.path.basename(path)}:{node.lineno}"


def _regex(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return re.escape(node.value)
    if isinstance(node, ast.JoinedStr):
        parts = []
        for v in node.values:
            parts.append(re.escape(v.value) if isinstance(v, ast.Constant) else ".*")
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _regex(node.left) + _regex(node.right)
    return ".*"

if __name__ == "__main__":
    unittest.main()
