"""The commands: queries, the format command, views and exit codes."""

import json
import os
import shutil
import tempfile
import unittest

from helpers import SAMPLES, TESTS, read, run, write

BASIC = os.path.join(SAMPLES, "basic.md")


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="roadmap-test-")
        self.path = os.path.join(self.dir, "ROADMAP.md")
        shutil.copy(BASIC, self.path)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def tool(self, *args):
        return run(["--file", self.path, *args], cwd=self.dir)

    def edit(self, old, new):
        text = read(self.path)
        self.assertEqual(text.count(old), 1, old)
        write(self.path, text.replace(old, new))


class Queries(Temp):
    def test_show_as_json(self):
        code, out, _ = self.tool("show", "R-001", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["id"], "R-001")
        self.assertEqual(data["section"], "2")
        self.assertEqual(data["fields"]["status"], "done")
        self.assertEqual(data["fields"]["surfaces"], ["API", "web"])

    def test_show_prints_the_record_as_written(self):
        code, out, _ = self.tool("show", "R-003")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("### R-003 — Nightly backups\n"))
        self.assertTrue(out.rstrip().endswith("---"))

    def test_show_an_unknown_id(self):
        code, out, err = self.tool("show", "R-998")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("R-998 is not in", err)

    def test_list_filters_and_keeps_file_order(self):
        code, out, _ = self.tool("list", "--type", "item", "--status", "not started", "--json")
        self.assertEqual(code, 0)
        self.assertEqual([r["id"] for r in json.loads(out)], ["R-002"])
        code, out, _ = self.tool("list", "--section", "4")
        self.assertEqual(out.splitlines()[0].split("\t"), ["R-004", "not started", "Capture from the clipboard on a phone, when the phone allows it."])
        self.assertEqual(out.splitlines()[1].split("\t")[:2], ["R-006", "partial"])

    def test_list_by_gate_and_kind(self):
        _, out, _ = self.tool("list", "--gate", "G1")
        self.assertEqual([line.split("\t")[0] for line in out.splitlines()], ["R-001", "R-003"])
        _, out, _ = self.tool("list", "--kind", "ops")
        self.assertEqual([line.split("\t")[0] for line in out.splitlines()], ["R-003"])

    def test_list_where_a_field_has_a_value(self):
        _, out, _ = self.tool("list", "--where", "Kind = feature", "--where", "Status = not started")
        self.assertEqual([line.split("\t")[0] for line in out.splitlines()], ["R-002"])
        _, out, _ = self.tool("list", "--where", "Surfaces = API")
        self.assertEqual([line.split("\t")[0] for line in out.splitlines()], ["R-001", "R-003"])

    def test_list_where_with_a_field_that_the_profile_does_not_have(self):
        code, out, err = self.tool("list", "--where", "Colour = red")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("`Colour` is not a field in the profile", err)
        code, _, err = self.tool("list", "--where", "Colour red")
        self.assertEqual(code, 1)
        self.assertIn("is not `<Field> = <value>`", err)

    def test_list_with_no_result(self):
        code, out, _ = self.tool("list", "--status", "dropped")
        self.assertEqual((code, out), (1, ""))

    def test_next_takes_the_first_item_whose_dependencies_are_done(self):
        code, out, _ = self.tool("next")
        self.assertEqual(code, 0)
        self.assertEqual(out.split("\t")[0], "R-002")

    def test_next_skips_an_item_whose_dependency_is_not_done(self):
        # R-002 is taken by someone else and moves to blocked; R-003 depends on it.
        self.edit("- **Status**: `not started`\n- **Gate**: —", "- **Status**: `blocked`\n- **Gate**: —")
        code, _, err = self.tool("next")
        self.assertEqual(code, 1)
        self.assertIn("no item can be taken now", err)

    def test_next_goes_through_the_sections_in_the_order_of_the_sections_table(self):
        self.edit("- **Status**: `done`\n- **Gate**: G1", "- **Status**: `in progress`\n- **Gate**: G1")
        self.edit("- **Depends on**: R-001\n", "- **Depends on**: —\n")
        _, out, _ = self.tool("next")
        self.assertEqual(out.split("\t")[0], "R-001")
        # Section 3 now comes first in the table, and section 2 first in the file.
        self.edit("| 2 | — | priority |\n| 3 | — | priority |", "| 3 | — | priority |\n| 2 | — | priority |")
        _, out, _ = self.tool("next")
        self.assertEqual(out.split("\t")[0], "R-002")

    def test_next_id_counts_held_ids(self):
        # R-005 is held, R-006 is used, so the next free id is R-007.
        code, out, err = self.tool("next-id")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "R-007")
        self.assertIn("main was not read: the file is not in a git repository", err)

    def test_next_id_for_another_prefix_as_json(self):
        code, out, _ = self.tool("next-id", "D-", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["next"], "D-003")

    def test_next_id_for_an_unknown_prefix(self):
        code, _, err = self.tool("next-id", "Q-")
        self.assertEqual(code, 1)
        self.assertIn("not a prefix", err)

    def test_a_held_id_that_no_record_uses_is_never_returned(self):
        self.edit("| R-005 | an item that a person is still writing |", "| R-007 | an item that a person is still writing |")
        _, out, _ = self.tool("next-id")
        self.assertEqual(out.strip(), "R-008")


class Views(Temp):
    def test_a_stale_view_is_reported_and_rebuilt(self):
        self.edit("- **Status**: `blocked`\n", "- **Status**: `partial`\n")
        code, out, _ = self.tool("check")
        self.assertEqual(code, 1)
        self.assertIn("view next: the view is out of date; run the `fmt` command", out)
        code, out, _ = self.tool("fmt", "--check")
        self.assertEqual(code, 1)
        self.assertIn("view next is out of date", out)
        self.assertEqual(self.tool("fmt")[0], 0)
        self.assertIn("| R-003 | Nightly backups | `ops` | `partial` |", read(self.path))
        self.assertEqual(self.tool("check")[:2], (0, ""))

    def test_formatting_twice_changes_nothing(self):
        self.edit("- **Status**: `blocked`\n", "- **Status**: `partial`\n")
        self.tool("fmt")
        once = read(self.path)
        self.tool("fmt")
        self.assertEqual(read(self.path), once)

    def test_lines_outside_views_stay_byte_for_byte(self):
        before = read(self.path).split("\n")
        # Break two views at once.
        self.edit("- **Status**: `blocked`\n", "- **Status**: `partial`\n")
        self.edit("| G1 | People can sign in safely | `partial` | R-001, R-003 |", "| G1 | old text | `done` | — |")
        edited = read(self.path).split("\n")
        self.tool("fmt")
        after = read(self.path).split("\n")
        self.assertEqual(len(after), len(before))
        inside = False
        for a, b in zip(edited, after):
            if a.startswith("<!-- view:"):
                inside = True
            if not inside:
                self.assertEqual(a, b)
            if a == "<!-- /view -->":
                inside = False

    def test_a_marker_inside_a_record_is_text(self):
        self.edit(
            "- **Detail**: Blocked on a storage budget.\n",
            "- **Detail**: Blocked on a storage budget. The line below looks like a marker.\n  <!-- /view -->\n",
        )
        code, out, _ = self.tool("check")
        self.assertEqual((code, out), (0, ""))
        _, out, _ = self.tool("show", "R-003", "--json")
        self.assertIn("<!-- /view -->", json.loads(out)["fields"]["detail"])
        before = read(self.path)
        self.tool("fmt")
        self.assertEqual(read(self.path), before)

    def test_fmt_refuses_a_file_with_cr_line_ends(self):
        write(self.path, read(self.path).replace("\n", "\r\n"))
        before = read(self.path)
        code, _, err = self.tool("fmt")
        self.assertEqual(code, 1)
        self.assertIn("CR line ends", err)
        self.assertEqual(read(self.path), before)


class Format(Temp):
    def test_an_unnumbered_heading_keeps_the_numbered_subsection(self):
        self.edit("### G1 — People", "### Notes\n\nSome notes about the gates.\n\n### G1 — People")
        self.assertEqual(self.tool("check")[:2], (0, ""))
        _, out, _ = self.tool("show", "G1", "--json")
        data = json.loads(out)
        self.assertEqual((data["section"], data["subsection"]), ("5.1", "Notes"))

    def test_a_section_without_a_number_has_its_heading_text_as_its_id(self):
        self.edit("## 4. Later", "## Later")
        self.edit("| R- | `R-\\d{3}` | later-item | compact | 4 |", "| R- | `R-\\d{3}` | later-item | compact | Later |")
        self.edit("| 4 | `not started` | none |", "| Later | `not started` | none |")
        self.assertEqual(self.tool("check")[:2], (0, ""))
        _, out, _ = self.tool("show", "R-004", "--json")
        self.assertEqual(json.loads(out)["section"], "Later")

    def test_a_comma_in_a_section_without_a_number_breaks_the_sections_column(self):
        # FORMAT.md: give such a section a number.
        self.edit("## 4. Later", "## Later, maybe")
        self.edit("| R- | `R-\\d{3}` | later-item | compact | 4 |", "| R- | `R-\\d{3}` | later-item | compact | Later, maybe |")
        self.edit("| 4 | `not started` | none |", "| Later, maybe | `not started` | none |")
        # The Sections cell names "Later" and "maybe", so the compact records vanish.
        self.assertEqual(self.tool("show", "R-004")[0], 1)

    def test_two_declared_tables_can_share_a_section(self):
        self.edit("| risks | 7 | Risk, Effect |", "| risks | 7 | Risk, Effect |\n| owners | 7 | Risk, Owner |")
        text = read(self.path).rstrip("\n") + "\n\n| Risk | Owner |\n|---|---|\n| The only maintainer is away | The owner |\n"
        write(self.path, text)
        self.assertEqual(self.tool("check")[:2], (0, ""))
        _, out, _ = self.tool("export")
        tables = json.loads(out)["tables"]
        self.assertEqual(tables["risks"][0]["effect"], "Releases stop")
        self.assertEqual(tables["owners"][0]["owner"], "The owner")

    def test_a_prose_field_over_several_lines(self):
        _, out, _ = self.tool("show", "R-001", "--json")
        self.assertEqual(
            json.loads(out)["fields"]["detail"],
            "The first sign-in still asks for an email address, because the account needs a contact. Passkeys sync through the platform.",
        )

    def test_a_heading_inside_a_code_fence_is_not_a_record(self):
        code, _, _ = self.tool("show", "R-999")
        self.assertEqual(code, 1)

    def test_a_compact_record_with_and_without_a_status(self):
        _, out, _ = self.tool("show", "R-006", "--json")
        data = json.loads(out)
        self.assertEqual((data["form"], data["title"], data["fields"]["status"]), ("compact", "Offline capture queue", "partial"))
        self.assertEqual(data["fields"]["note"], "the queue exists, and nothing drains it yet.")
        _, out, _ = self.tool("show", "R-004", "--json")
        self.assertEqual(json.loads(out)["fields"]["status"], "not started")

    def test_a_compact_note_can_start_on_the_next_line(self):
        self.edit("- **R-006** Offline capture queue — `partial`: the queue exists, and nothing drains it\n  yet.",
                  "- **R-006** Offline capture queue — `partial`:\n  the queue exists, and nothing drains it yet.")
        _, out, _ = self.tool("show", "R-006", "--json")
        data = json.loads(out)
        self.assertEqual((data["title"], data["fields"]["status"]), ("Offline capture queue", "partial"))
        self.assertEqual(data["fields"]["note"], "the queue exists, and nothing drains it yet.")

    def test_a_new_value_in_a_vocabulary_needs_no_change_to_the_tool(self):
        self.edit("| `ops` | Keeps the service running. |\n", "| `ops` | Keeps the service running. |\n| `legal` | Needed by law. |\n")
        self.edit("- **Kind**: `ops`", "- **Kind**: `legal`")
        self.tool("fmt")
        self.assertEqual(self.tool("check")[:2], (0, ""))


class LongPrefix(unittest.TestCase):
    """An id whose prefix has more than one part, such as CORE-LEG-05."""

    def tool(self, *args):
        return run(["--file", "long-prefix.md", *args])

    def test_an_id_list_holds_ids_of_a_long_prefix(self):
        self.assertEqual(self.tool("check")[:2], (0, ""))
        _, out, _ = self.tool("show", "CORE-01", "--json")
        self.assertEqual(json.loads(out)["fields"]["depends_on"], ["CORE-LEG-05", "CORE-LEG-07"])

    def test_an_id_list_value_that_does_not_match_the_pattern_is_not_an_id(self):
        import roadmap_assist as ra
        text = read(os.path.join(SAMPLES, "long-prefix.md")).replace("CORE-LEG-05, CORE-LEG-07", "CORE-LEG-5")
        found = ra.check(ra.parse_text(text))
        self.assertEqual([p.message for p in found], ["`CORE-LEG-5` in `Depends on` is not an id"])

    def test_the_next_free_id_of_a_long_prefix(self):
        _, out, _ = self.tool("next-id", "CORE-LEG-")
        self.assertEqual(out.strip(), "CORE-LEG-08")
        _, out, _ = self.tool("next-id", "CORE-")
        self.assertEqual(out.strip(), "CORE-02")


class PipeInACell(unittest.TestCase):
    def test_an_escaped_pipe_in_a_pattern_is_one_cell(self):
        import roadmap_assist as ra
        doc = ra.load(os.path.join(SAMPLES, "pipe-in-pattern.md"))
        self.assertEqual(doc.profile.record_types[0].pattern_text, r"(API|WEB)-\d{2}")
        self.assertEqual(ra.check(doc), [])

    def test_a_pipe_that_is_not_escaped_splits_the_row(self):
        import roadmap_assist as ra
        text = read(os.path.join(SAMPLES, "pipe-in-pattern.md")).replace(r"(API\|WEB)", "(API|WEB)")
        found = ra.check(ra.parse_text(text))
        self.assertIn("form `item` is not `full` or `compact`", [p.message for p in found])


class Links(unittest.TestCase):
    """Three linked samples: platform, core and frontends."""

    def tool(self, name, *args):
        return run(["--file", f"linked-{name}.md", *args])

    def test_a_dependency_in_a_linked_file_needs_the_done_value_of_that_file(self):
        # FE-01 waits for CORE-02, which is not started. FE-02 needs CORE-01 (`done`
        # in core) and PLAT-13 (`shipped`, the done value of platform).
        code, out, _ = self.tool("frontends", "next")
        self.assertEqual((code, out.split("\t")[0]), (0, "FE-02"))
        # CORE-02 waits for PLAT-17, which is `building`.
        code, _, err = self.tool("core", "next")
        self.assertEqual(code, 1)
        self.assertIn("no item can be taken now", err)

    def test_next_id_counts_only_the_prefixes_of_this_file(self):
        _, out, _ = self.tool("frontends", "next-id")
        self.assertEqual(out.strip(), "FE-03")
        code, _, err = self.tool("frontends", "next-id", "CORE-")
        self.assertEqual(code, 1)
        self.assertIn("not a prefix", err)

    def test_the_export_lists_the_links_and_keeps_the_ids_as_written(self):
        _, out, _ = self.tool("frontends", "export")
        data = json.loads(out)
        self.assertEqual(data["profile"]["links"], [
            {"file": "linked-core.md", "prefixes": ["CORE-"]},
            {"file": "linked-platform.md", "prefixes": ["PLAT-"]},
        ])
        fe02 = [r for r in data["records"] if r["id"] == "FE-02"][0]
        self.assertEqual(fe02["fields"]["depends_on"], ["CORE-01", "PLAT-13"])

    def test_a_file_without_a_links_table_has_no_links_key(self):
        _, out, _ = run(["--file", "basic.md", "export"])
        self.assertNotIn("links", json.loads(out)["profile"])

    def test_a_linked_path_is_relative_to_the_roadmap_file(self):
        # Run from another folder: the links still resolve next to the file.
        code, out, _ = run(["--file", os.path.join(SAMPLES, "linked-frontends.md"), "check"], cwd=TESTS)
        self.assertEqual((code, out), (0, ""))

    def test_a_linked_file_that_cannot_be_read(self):
        d = tempfile.mkdtemp(prefix="roadmap-test-")
        try:
            path = os.path.join(d, "frontends.md")
            shutil.copy(os.path.join(SAMPLES, "linked-frontends.md"), path)
            shutil.copy(os.path.join(SAMPLES, "linked-core.md"), os.path.join(d, "linked-core.md"))
            with open(os.path.join(d, "linked-platform.md"), "wb") as fh:
                fh.write(b"\xff\xfe not text")
            code, out, _ = run(["--file", path, "check"], cwd=d)
            self.assertEqual(code, 1)
            self.assertIn("the linked file `linked-platform.md` cannot be read: the file is not UTF-8", out)
            # PLAT-13 cannot be found, so FE-02 is not free; next takes nothing.
            self.assertEqual(run(["--file", path, "next"], cwd=d)[0], 1)
        finally:
            shutil.rmtree(d)


class IdNotes(unittest.TestCase):
    """A dependency field of the type id-notes: `<id>: <text>` entries, separated by `; `."""

    def tool(self, *args):
        return run(["--file", "id-notes.md", *args])

    def test_a_semicolon_inside_a_note_does_not_start_an_entry(self):
        _, out, _ = self.tool("show", "APP-02", "--json")
        self.assertEqual(json.loads(out)["fields"]["depends_on"], [
            {"id": "APP-01", "note": None},
            {"id": "PLAT-13", "note": "SqlAlchemyRepository. Reads only; writes come later"},
            {"id": "PLAT-17", "note": "PortContract"},
        ])

    def test_next_and_filters_use_the_ids(self):
        # APP-02 waits for PLAT-17, which is `building` in the linked file.
        _, out, _ = self.tool("next")
        self.assertEqual(out.split("\t")[0], "APP-03")
        _, out, _ = self.tool("list", "--where", "Depends on = PLAT-17")
        self.assertEqual([line.split("\t")[0] for line in out.splitlines()], ["APP-02"])

    def test_the_view_and_the_check(self):
        self.assertEqual(self.tool("fmt", "--check")[:2], (0, ""))
        self.assertEqual(self.tool("check")[:2], (0, ""))

    def test_an_id_in_a_linked_file_that_is_not_a_record(self):
        import roadmap_assist as ra
        path = os.path.join(SAMPLES, "id-notes.md")
        text = read(path).replace("PLAT-17: PortContract\n\n---", "PLAT-99: PortContract\n\n---")
        messages = [p.message for p in ra.check(ra.parse_text(text, path))]
        self.assertIn("`PLAT-99` in `Depends on` is not a record in the linked file `linked-platform.md`", messages)


class Skill(unittest.TestCase):
    """The agent skill ships in the package, and `roadmap skill --install` writes it."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="roadmap-skill-")
        self.path = os.path.join(self.dir, ".claude", "skills", "roadmap", "SKILL.md")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def tool(self, *args):
        # No roadmap file is in the folder: the command does not need one.
        return run(["skill", *args], cwd=self.dir)

    def test_print_the_skill(self):
        code, out, _ = self.tool()
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("---\nname: roadmap\n"))
        self.assertIn("roadmap skill --install", out)

    def test_install_writes_the_skill_with_a_marker_and_is_then_current(self):
        code, _, err = self.tool("--install")
        self.assertEqual(code, 0)
        self.assertIn("wrote", err)
        text = read(self.path)
        self.assertEqual(text[: len(self.tool()[1])], self.tool()[1])
        self.assertRegex(text, r"<!-- roadmap-assist \S+ sha256:[0-9a-f]{64}; run `roadmap skill --install` to update this file -->\n$")
        code, _, err = self.tool("--install")
        self.assertEqual(code, 0)
        self.assertIn("is current", err)

    def test_an_older_copy_that_no_person_changed_is_updated(self):
        import hashlib
        body = "---\nname: roadmap\n---\n\nAn older text.\n"
        digest = hashlib.sha256(body.encode()).hexdigest()
        os.makedirs(os.path.dirname(self.path))
        write(self.path, f"{body}\n<!-- roadmap-assist 0.0.1 sha256:{digest}; run `roadmap skill --install` to update this file -->\n")
        code, _, err = self.tool("--install")
        self.assertEqual(code, 0)
        self.assertIn("updated", err)
        self.assertNotIn("An older text.", read(self.path))

    def test_a_copy_that_a_person_changed_needs_force(self):
        self.tool("--install")
        write(self.path, read(self.path).replace("# roadmap/1 files", "# Our roadmap rules"))
        code, _, err = self.tool("--install")
        self.assertEqual(code, 1)
        self.assertIn("a person changed the file; run with --force to replace it", err)
        self.assertIn("# Our roadmap rules", read(self.path))
        self.assertEqual(self.tool("--install", "--force")[0], 0)
        self.assertNotIn("# Our roadmap rules", read(self.path))

    def test_install_into_another_folder(self):
        folder = os.path.join(self.dir, "home-skills", "roadmap")
        self.assertEqual(self.tool("--install", "--dir", folder)[0], 0)
        self.assertTrue(os.path.exists(os.path.join(folder, "SKILL.md")))

    def test_a_folder_that_cannot_be_written(self):
        blocker = os.path.join(self.dir, "file")
        write(blocker, "")
        code, _, err = self.tool("--install", "--dir", os.path.join(blocker, "roadmap"))
        self.assertEqual(code, 2)
        self.assertIn("cannot be written", err)


class ExitCodes(Temp):
    def test_zero_when_there_is_no_problem(self):
        self.assertEqual(self.tool("check")[0], 0)

    def test_one_when_there_is_a_problem(self):
        self.edit("- **Kind**: `ops`", "- **Kind**: `opps`")
        code, out, err = self.tool("check")
        self.assertEqual(code, 1)
        self.assertRegex(out, r"ROADMAP\.md:\d+: R-003: `opps` is not a value of the vocabulary `kinds`")
        self.assertIn("problem", err)

    def test_two_when_the_file_cannot_be_read(self):
        code, _, err = run(["--file", os.path.join(self.dir, "missing.md"), "check"], cwd=self.dir)
        self.assertEqual(code, 2)
        self.assertIn("cannot be read", err)

    def test_two_when_the_file_is_not_utf8(self):
        with open(self.path, "wb") as fh:
            fh.write(b"\xff\xfe not text")
        self.assertEqual(self.tool("check")[0], 2)

    def test_two_without_a_command(self):
        self.assertEqual(self.tool()[0], 2)


if __name__ == "__main__":
    unittest.main()
