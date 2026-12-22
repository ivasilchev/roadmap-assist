# roadmap

A tool that reads, checks and formats a roadmap file in the roadmap/1 format.
FORMAT.md describes the format. The tool uses only the Python standard library, version
3.10 or later, and imports nothing from the project that uses it.

## Run it

Give the path of the roadmap with `--file`, before the command:

```bash
python3 tools/roadmap/roadmap.py --file docs/ROADMAP.md check
```

In HandyBits, `./dev roadmap` at the repository root runs the tool with the right
paths. So `./dev roadmap check` is the same command as the one above, with
`--changes-dir openspec/changes` added.

## Commands

| Command | What it does |
|---|---|
| `show <id>` | Prints one record as it reads in the file. With `--json`, prints it as JSON. |
| `list` | Prints records, one per line: id, status and title, separated by tabs. |
| `next` | Prints the first item to take. |
| `next-id [prefix]` | Prints the next free id, and names what it counted. |
| `export` | Prints the whole file as JSON, as `roadmap.schema.json` defines. |
| `check` | Prints each problem, with its file and line. |
| `fmt` | Rebuilds the views. With `--check`, writes nothing and names each view that differs. |

`list` takes the filters `--type`, `--section` and `--status`, and `--where` with a
field and a value, for example `--where "Kind = ops"`. You can give `--where` more than
once, and a record must then match each one. For a list field, such as Gate or
Surfaces, the value must be in the list. The field must be a field of the profile;
otherwise `list` names the fields that exist and exits with 1. `--kind` and `--gate` are
short forms of `--where "Kind = ..."` and `--where "Gate = ..."`. `list` also takes
`--json`. `next` takes the first record, in file order, in each section whose order
means priority. It skips a record whose status is done or one of the skip values of the
profile. It also skips a record with a dependency that is not done.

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

These examples run on the HandyBits roadmap.

```bash
./dev roadmap show R-135                      # one record, as written
./dev roadmap show R-135 --json | jq .fields  # its fields as JSON
./dev roadmap list --status "not started"     # id, status and title, tab-separated
./dev roadmap list --type gate --json         # every gate as JSON
./dev roadmap next                            # the first item to take
./dev roadmap next-id                         # the next free R- id, main counted
./dev roadmap next-id RD-                     # the next free decision id
./dev roadmap check                           # every problem, and exit code 1 if any
./dev roadmap fmt                             # rebuild the views after an edit
```

## How to edit a roadmap

1. Edit the records. Do not edit the text between view markers.
2. Run `fmt`. It rewrites only the views.
3. Run `check`, and fix each problem that it prints.
4. For a new record, take the id from `next-id` after a `git fetch`.

## Use it in another project

1. Copy this folder into the other project. It needs no other file.
2. Write a roadmap with a profile. `samples/basic.md` is a short, complete example,
   and FORMAT.md describes each profile table.
3. Run `python3 roadmap.py --file <your file> fmt`, then `check`.
4. Run the check in CI. It exits with 1 when it finds a problem.

To change the rules of your roadmap, change its profile tables. The tool takes every
rule from them.

## Tests

```bash
cd tools/roadmap && python3 -m unittest discover -s tests -t tests
```

The tests use the samples in `samples/`, and they build temporary git repositories to
test how `next-id` reads main. They need git. One test copies the folder into an empty directory and
runs the tests there, to make sure that the folder works on its own.
