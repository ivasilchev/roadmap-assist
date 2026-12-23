# roadmap-assist

A Python package and a command that read, check and format a roadmap file in the
roadmap/1 format. FORMAT.md describes the format. The package uses only the Python
standard library, version 3.10 or later, and imports nothing from the project that
uses it.

## Install it

The package is not on PyPI, and its GitHub repository is private. INSTALL.md tells you
how to give git access on a developer computer, in CI and in a Docker build. With that
access, install it from GitHub, and pin a tag:

```bash
pip install "roadmap-assist @ git+https://github.com/ivasilchev/roadmap-assist@v0.3.0"
```

To add it as a dependency of another project, put the same line in the
`dependencies` list of its `pyproject.toml`:

```toml
dependencies = [
    "roadmap-assist @ git+https://github.com/ivasilchev/roadmap-assist@v0.3.0",
]
```

uv cannot install the package from git. The repository uses SHA-256 object ids, and uv
fetches git dependencies with SHA-1 ids only. With uv, install the wheel that is attached
to each GitHub release, and name it in `[tool.uv.sources]`:

```toml
[tool.uv.sources]
roadmap-assist = { path = "vendor/roadmap_assist-0.3.0-py3-none-any.whl" }
```

INSTALL.md, "Install with uv", gives each step. The install gives the `roadmap`
command and the `roadmap_assist` import package.

## Run it

Give the path of the roadmap with `--file`, before the command:

```bash
roadmap --file docs/ROADMAP.md check
```

`python -m roadmap_assist` is the same as `roadmap`. In a source checkout without an
install, `python3 roadmap.py` runs the same tool.

## Commands

| Command | What it does |
|---|---|
| `show <id>` | Prints one record as it reads in the file. With `--json`, prints it as JSON. |
| `list` | Prints records, one per line: id, status and title, separated by tabs. |
| `next` | Prints the first item to take. |
| `next-id [prefix]` | Prints the next free id, and names what it counted. |
| `export` | Prints the whole file as JSON, as `roadmap_assist/roadmap.schema.json` defines. |
| `check` | Prints each problem, with its file and line. |
| `fmt` | Rebuilds the views. With `--check`, writes nothing and names each view that differs. |
| `skill` | Prints the agent skill. With `--install`, writes it into the project. |

`list` takes the filters `--type`, `--section` and `--status`, and `--where` with a
field and a value, for example `--where "Kind = ops"`. You can give `--where` more than
once, and a record must then match each one. For a list field, such as Gate or
Surfaces, the value must be in the list. For an `id-notes` field, the value must be
one of its ids. The field must be a field of the profile.
If it is not, `list` names the fields that exist and exits with 1. `--kind` and `--gate` are
short forms of `--where "Kind = ..."` and `--where "Gate = ..."`. `list` also takes
`--json`. `next` goes through the sections whose order means priority, in the order of
the rows of the `sections` table, not in file order. In each section, it takes the
first record in file order. It skips a record whose status is done or one of the skip
values of the profile. It also skips a record with a dependency that is not done.

A roadmap can link other roadmap files with the profile table `links`, as FORMAT.md,
"Linked files", describes. Then an `id-list` field can name records in those files.
`check` reads the linked files, and reports a linked file that it cannot read and an id
that is not a record there. `next` treats a dependency in a linked file as done only
when its status there is the done value of that file. `next-id` counts only the
prefixes of the file itself.

`next-id` returns one more than the highest id in the file, in the held-ids table and
in the file on `origin/main`. It reads no other branch. Run `git fetch` first, so that
`origin/main` is current. When git or `origin/main` is not there, it counts the file
and the held-ids table, and says that it did not read main.

These options come before the command:

| Option | Meaning |
|---|---|
| `--file` | The roadmap file. The default is `ROADMAP.md`. |
| `--changes-dir` | A folder of change names. With it, the check makes sure that each `change` value names a folder in it or in its `archive/` folder. |
| `--main-ref` | The ref of main that `next-id` reads. The default is `origin/main`. |

Exit codes: 0 when there is no problem, 1 when there is a problem or no result, and 2
when the file cannot be read.

## Examples

These examples use a file `ROADMAP.md` in the current folder, which is the default of
`--file`.

```bash
roadmap show R-135                      # one record, as written
roadmap show R-135 --json | jq .fields  # its fields as JSON
roadmap list --status "not started"     # id, status and title, tab-separated
roadmap list --type gate --json         # every gate as JSON
roadmap next                            # the first item to take
roadmap next-id                         # the next free R- id, main counted
roadmap next-id RD-                     # the next free decision id
roadmap check                           # every problem, and exit code 1 if any
roadmap fmt                             # rebuild the views after an edit
```

## How to edit a roadmap

1. Edit the records. Do not edit the text between view markers.
2. Run `fmt`. It rewrites only the views.
3. Run `check`, and fix each problem that it prints.
4. For a new record, take the id from `next-id` after a `git fetch`.

## Use it in another project

1. Install the package, as "Install it" tells.
2. Write a roadmap with a profile. `samples/basic.md` is a short, complete example,
   and FORMAT.md describes each profile table.
3. Run `roadmap --file <your file> fmt`, then `roadmap --file <your file> check`.
4. Run the check in CI. When it finds a problem, it exits with 1.

To change the rules of your roadmap, change its profile tables. The tool takes every
rule from them.

## Use it with an AI agent

The package holds a short skill that tells an agent how to read, edit and check a
roadmap with the `roadmap` command. An install cannot write files into your project,
so run this command in the project folder after you install or upgrade the package:

```bash
roadmap skill --install
```

The command writes `.claude/skills/roadmap/SKILL.md`, where Claude Code finds it. Use
`--dir` for another folder, for example `--dir ~/.claude/skills/roadmap` for every
project on your computer. `roadmap skill` without options prints the skill.

The file ends with a line that names the package version and a hash of the text. If a
person changed the text, `--install` does not replace it and exits with 1. Add
`--force` to replace it. Commit the file, so that each developer gets the same skill.

## Use it with Spec Kit

Spec Kit is a toolkit for spec-driven development with an AI agent. It writes a spec, a
plan and a task list for one feature, and the agent builds the feature from them. The
roadmap holds the order and the status of all features. A field of type `change` links
a record to the Spec Kit folder of its feature.

Spec Kit puts each feature in a folder in `specs/`, for example
`specs/002-library-export/`. Give that folder to the check with `--changes-dir`:

```bash
roadmap --file docs/ROADMAP.md --changes-dir specs check
```

The check then makes sure that each `change` value names a folder in `specs/`. A
folder name must use only lowercase letters, digits and hyphens. If a name has other
characters, the check reports it.

`samples/spec-kit.md` is a complete profile for this use. Its Spec field has the
type `change`, and its statuses follow the steps of Spec Kit: `specified`, `planned`,
`in progress` and `done`. Copy it, and change the records.

For each feature, do these steps:

1. Run `roadmap next` to get the next record.
2. Run `/speckit-specify` for that record.
3. Write the name of the new folder in `specs/` into the Spec field. Set the status to
   `specified`.
4. Run the other Spec Kit steps. After each step, set the status that matches it.
5. When `/speckit-converge` reports `Converged`, set the status to `done` and write
   the Evidence field.
6. Run `fmt`, then `check` with `--changes-dir specs`.

Spec Kit keeps finished features in `specs/`. The `archive/` folder rule of the check
does not apply to it, so a finished feature stays valid.

The agent can update the roadmap at each step. For that, write these steps into the
Spec Kit constitution of your project or into the roadmap skill.

## Use it from Python

The names in `roadmap_assist.__all__` are the public API. The other modules are
internal, and they can change in any version.

```python
import roadmap_assist as ra

doc = ra.load("ROADMAP.md")                # or ra.parse_text(text, path)

for p in ra.check(doc, changes_dir=None):  # a list of Problem
    print(ra.format_problem(doc.path, p))  # p.line, p.subject, p.message

data = ra.to_json(doc)                     # the export, as a dict
schema = ra.schema()                       # the JSON Schema of that export
skill = ra.skill()                         # the text of the agent skill

todo = ra.select(doc, status="not started", where=[("Kind", "ops")])
first = ra.next_item(doc)                  # a Record, or None
nid = ra.next_id(doc, "R-")                # nid.next, nid.counted, nid.notes

text, changed = ra.format_text(doc)        # the file with the views rebuilt
if changed:
    ra.write_atomic(doc.path, text)
```

`check` and `next_item` also read the files of the `links` table, and they do not raise
when a linked file cannot be read. `check` reports that file as a problem. `next_item`
treats a dependency in that file as not done.

When `load` cannot read the file, it raises `OSError` or `UnicodeDecodeError`. `select`
raises `UnknownField` for a field that is not in the profile. `next_id` raises
`ValueError` for a prefix that is not in the profile. `ra.__version__` is the version
of the package.

## Tests

Run the tests from the repository root:

```bash
python3 -m unittest discover -s tests -t tests
```

The tests use the samples in `samples/`, and they build temporary git repositories to
test how `next-id` reads main. They need git. If you set `ROADMAP_TEST_INSTALL=1`, one
more test installs the package into a new venv and runs it there. That test downloads
setuptools, so it needs the network. CI runs every test on Python 3.10 to 3.14.

## Release a version

1. Change `__version__` in `roadmap_assist/__init__.py`.
2. Commit the change, and tag it, for example `git tag v0.2.0`.
3. Push the commit and the tag: `git push origin main --tags`.

For each `v*` tag, the workflow `.github/workflows/release.yml` runs the tests, builds
the wheel and attaches it to the GitHub release of the tag. The workflow stops when the
tag and `__version__` differ. To attach a wheel to an older tag, run the workflow by
hand, for example `gh workflow run release.yml -f tag=v0.1.2`.

Other projects then change the tag in their dependency line, or download the new wheel.
