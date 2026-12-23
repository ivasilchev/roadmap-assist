"""The command line: show, list, next, next-id, export, check and fmt."""

import argparse
import json
import os
import sys

from . import FORMAT, __version__
from .check import format_problem, problems
from .document import load
from .export import document_json, next_item, parse_where, record_json, select, status_of
from .mainref import next_id
from . import agent_skill as skill_mod
from .views import formatted_text, write_atomic

OK, PROBLEM, CANNOT = 0, 1, 2

HELP = f"""Read, check and format a roadmap file in the {FORMAT} format.

commands:
  show ID          print one record
  list             print records, filtered by --type, --section, --status and --where
  next             print the first item to take
  next-id [PREFIX] print the next free id: one more than the highest id in this file,
                   on main and in the held-ids table
  export           print the whole file as JSON
  check            report every problem, with its file and line
  fmt              rebuild the views (--check: only report the views that differ)
  skill            print the agent skill (--install: write it to .claude/skills/roadmap)

exit codes: 0 no problem, 1 a problem or no result, 2 the file cannot be read.
The format is described in FORMAT.md, in the roadmap-assist repository.
"""


def _parser():
    p = argparse.ArgumentParser(
        prog="roadmap",
        description=HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--file", default="ROADMAP.md", help="the roadmap file (default: ROADMAP.md)")
    p.add_argument("--changes-dir", help="a folder of change names; turns on the check of `change` values")
    p.add_argument("--main-ref", default="origin/main", help="the ref of main for next-id (default: origin/main)")
    sub = p.add_subparsers(dest="command", metavar="command")

    s = sub.add_parser("show", help="print one record")
    s.add_argument("id")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("list", help="print records")
    for opt in ("type", "section", "status"):
        s.add_argument(f"--{opt}")
    s.add_argument("--where", action="append", default=[], metavar="FIELD=VALUE",
                   help='keep records whose field has the value, for example --where "Kind = ops"; repeat to combine')
    s.add_argument("--kind", help='short for --where "Kind = <value>"')
    s.add_argument("--gate", help='short for --where "Gate = <value>"')
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("next", help="print the first item to take")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("next-id", help="print the next free id")
    s.add_argument("prefix", nargs="?")
    s.add_argument("--json", action="store_true")

    sub.add_parser("export", help="print the whole file as JSON")

    sub.add_parser("check", help="report every problem")

    s = sub.add_parser("fmt", help="rebuild the views")
    s.add_argument("--check", action="store_true", help="report the views that differ, and write nothing")

    s = sub.add_parser("skill", help="print or install the agent skill")
    s.add_argument("--install", action="store_true", help="write SKILL.md into --dir")
    s.add_argument("--dir", default=skill_mod.DEFAULT_DIR,
                   help=f"the folder of the skill (default: {skill_mod.DEFAULT_DIR})")
    s.add_argument("--force", action="store_true", help="with --install, replace a SKILL.md that a person changed")
    return p


def _print_json(data):
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def _row(doc, r):
    return f"{r.id}\t{status_of(doc, r) or ''}\t{r.title}"


def main(argv=None):
    args = _parser().parse_args(argv)
    if not args.command:
        _parser().print_help()
        return CANNOT
    if args.command == "skill":
        return _skill(args)
    try:
        doc = load(args.file)
    except (OSError, UnicodeDecodeError) as err:
        print(f"{args.file}: the file cannot be read: {err}", file=sys.stderr)
        return CANNOT

    cmd = args.command
    if cmd == "show":
        r = doc.record(args.id)
        if r is None:
            print(f"{args.id} is not in {args.file}", file=sys.stderr)
            return PROBLEM
        if args.json:
            _print_json(record_json(r))
        else:
            print("\n".join(doc.lines[r.line - 1: r.end_line]))
        return OK

    if cmd == "list":
        try:
            where = [parse_where(w) for w in args.where]
            if args.kind:
                where.append(("Kind", args.kind))
            if args.gate:
                where.append(("Gate", args.gate))
            found = select(doc, args.type, args.section, args.status, where)
        except ValueError as err:
            print(str(err), file=sys.stderr)
            return PROBLEM
        if args.json:
            _print_json([record_json(r) for r in found])
        else:
            for r in found:
                print(_row(doc, r))
        return OK if found else PROBLEM

    if cmd == "next":
        r = next_item(doc)
        if r is None:
            print("no item can be taken now", file=sys.stderr)
            return PROBLEM
        if args.json:
            _print_json(record_json(r))
        else:
            print(_row(doc, r))
        return OK

    if cmd == "next-id":
        try:
            found = next_id(doc, args.prefix, args.main_ref)
        except ValueError as err:
            print(str(err), file=sys.stderr)
            return PROBLEM
        if args.json:
            _print_json(found._asdict())
        else:
            print(found.next)
            print("counted: " + ", ".join(found.counted), file=sys.stderr)
            for note in found.notes:
                print(f"note: {note}", file=sys.stderr)
        return OK

    if cmd == "export":
        _print_json(document_json(doc))
        return OK

    if cmd == "check":
        found = problems(doc, args.changes_dir)
        for p in found:
            print(format_problem(args.file, p))
        if found:
            print(f"{len(found)} problem{'s' if len(found) != 1 else ''}", file=sys.stderr)
            return PROBLEM
        return OK

    if cmd == "fmt":
        if doc.has_cr:
            print(f"{args.file}: the file has CR line ends; fmt writes nothing until it uses LF", file=sys.stderr)
            return PROBLEM
        text, changed = formatted_text(doc)
        if args.check:
            for name in changed:
                print(f"{args.file}: view {name} is out of date")
            return PROBLEM if changed else OK
        if changed:
            write_atomic(args.file, text)
            for name in changed:
                print(f"rebuilt view {name}", file=sys.stderr)
        return OK
    return CANNOT


def _skill(args):
    """The skill command needs no roadmap file."""
    if not args.install:
        sys.stdout.write(skill_mod.text())
        return OK
    path = os.path.join(args.dir, "SKILL.md")
    try:
        result = skill_mod.install(args.dir, __version__, args.force)
    except (OSError, UnicodeDecodeError) as err:
        print(f"{path}: the file cannot be written: {err}", file=sys.stderr)
        return CANNOT
    if result == "changed":
        print(f"{path}: a person changed the file; run with --force to replace it", file=sys.stderr)
        return PROBLEM
    words = {"written": "wrote", "updated": "updated", "current": "is current:"}
    print(f"{words[result]} {path} (roadmap-assist {__version__})", file=sys.stderr)
    return OK


if __name__ == "__main__":
    sys.exit(main())
