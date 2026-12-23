# The roadmap/1 format

A roadmap/1 file is a Markdown file that people edit by hand and that tools can read.
It holds records, and each record has an id. Tables in the file, called the profile,
define the record types, the fields and the allowed values. So the same tool reads the
roadmap of any project, and each project writes its own rules into its own file.

This document is for people who edit a roadmap and for people who write a tool that
reads one. The grammar is in `roadmap.ebnf`. The JSON that a reader produces is defined
by `roadmap_assist/roadmap.schema.json`. The folder `samples/` holds example files with the output
that a reader must give for each of them.

## The file

The file uses UTF-8 and LF line ends. The tool reads it one line at a time, and the
start of a line says what the line is. A level-2 heading starts a section, for example
`## 7. Next`. A numbered level-3 heading starts a subsection, for example
`### 4.1 Private beta opens`, and a record in it belongs to section `4.1`. Any other
level-3 heading, for example `### Taken`, names a part of its section and does not
change the section.

The number of a section is its id, for example `7` or `4.1`. A section without a
number, for example `## Later`, has its heading text as its id. The profile names
sections by id, and the Sections column of `record-types` separates ids with commas.
So the profile cannot name a section whose heading text holds a comma, and the tool
reads no compact record in it. Give a number to each section that the profile names.

Lines that are not part of a record, a view, a profile table or a fence are prose. The
tool does not read prose. A `---` line outside a record is prose too, and Markdown
shows it as a horizontal line.

## Records

A full record looks like this:

```markdown
### R-135 — Extension: a quick-save key that Chrome assigns

- **Kind**: `feature`
- **Status**: `in progress`
- **Depends on**: —
- **Outcome**: Quick-save has a working key on every new install and after an
  update.

---
```

These rules apply:

1. The heading is `### `, the id, a space, an em dash (U+2014), a space and the title.
2. A blank line follows the heading.
3. Each field is one line: `- **Name**: value`. The profile gives the order of the
   fields, and a record lists them in that order. A record can leave out a field that
   is not required.
4. A short field stays on one line. A prose field can continue on the lines that
   follow. Each of these continuation lines starts with two spaces. The reader joins
   the lines with single spaces.
5. A blank line and the end line `---` end the record.

The end line needs the blank line before it. Without it, Markdown reads `---` under a
line of text as an underline that makes that text a heading.

An em dash alone, `—`, means "no value". In a list field, it means an empty list.

## Compact records

A section that the profile marks for compact records holds one-line records:

```markdown
**Capture surfaces** — Phase 2

- **R-032** Offline capture queue that drains on reconnect.
- **R-033** Mac menubar app — `partial`: M0 and M1 are written and have never been
  compiled.
```

A compact record is a bullet: `- **<id>** `, then the title. The first line can end
with an em dash and a status in backticks. A note can follow the status after a colon,
on the same line or, when the title is long, on the next lines. Lines that start with
two spaces continue the title, or the note when there is a status.
A compact record without a status gets the default status of its section from the
profile.

A line in bold alone, such as `**Capture surfaces** — Phase 2`, starts a group. Each
compact record below it belongs to that group, until the next group or section.

## The profile

The profile is a set of tables. Each one is between `<!-- profile: <name> -->` and
`<!-- /profile -->`, and holds one Markdown table and nothing else. The first row of a
table is its header. The tool reads the columns by their position, so you can name the
header cells in the words of your project.

A `|` splits a table row into cells, also inside backticks. To put a `|` in a cell,
write `\|`, and the tool reads it as `|`. For example, the pattern `(API|WEB)-\d{2}`
is written `` `(API\|WEB)-\d{2}` `` in the Pattern column. To put `\|` in a cell, such
as a pattern that matches a literal `|`, write `\\|`.

| Profile table | Columns, in order | What it says |
|---|---|---|
| `document` | Key, Value | The format and the keys in the next table. |
| `record-types` | Prefix, Pattern, Record, Form, Sections | Which ids make which record type, in which form and sections. |
| `fields` | Record, Field, Line, Type, Required, Values | The fields of each record type, in order. |
| `vocabulary <name>` | Value, Meaning | The allowed values of one vocabulary. |
| `sections` | Section, Default status, Order | The default status of compact records, and whether order means priority. |
| `views` | View, Kind, Records, Section, Columns, Filter | The views that the `fmt` command builds. |
| `declared-tables` | Table, Section, Columns | Hand-written tables whose columns the check enforces. |
| `held-ids` | Id, Held for | Ids that are taken but that no record uses yet. |
| `links` | File, Prefixes | Other roadmap files whose records an `id-list` field can name. |

The keys of the `document` table:

| Key | Value |
|---|---|
| Format | `roadmap/1`. The tool refuses other versions. |
| Status field | The field that holds the status. The default is Status. |
| Done value | The status that means done. The default is `done`. |
| Skip values | Statuses that `next` does not take, separated by commas. |
| Dependency field | The field that lists dependencies. The default is Depends on. |

In `record-types`, a Prefix is the start of an id, for example `R-`, `B` or
`CORE-LEG-`. A prefix can have more than one part. A Pattern is a regular expression
that the whole id must match. Form is `full` or `compact`.
Sections lists the sections where a record of this type can stand. Two rows can share
a prefix, for example one for full items in sections 6 and 7 and one for compact items
in section 8.

In `sections`, Order is `priority` or `none`. The `next` command goes through the
sections whose Order is `priority` in the order of the rows of this table, not in file
order. In each section, it takes records in file order.

In `fields`, Line is `short` or `prose`. Required is `yes`, `no`, or a condition such
as ``if Status = `done` ``. Values names the vocabulary of an enum field.

In `views`, Kind is `table`. Columns lists the columns, separated by
commas. A column is a field name, `Id` or `Title`. To give a column another header,
write `Header = Source`, for example `Item = Title`. Filter is `—`, or one or more
conditions such as `Status = open`, joined by ` and `.

## Value types

| Type | Written as | Example |
|---|---|---|
| `enum` | One value in backticks | `` `in progress` `` |
| `enum-list` | Values separated by commas | `API, web, infra` |
| `id-list` | Ids separated by commas, or `—` | `R-007, R-080` |
| `id-notes` | Entries separated by `; `, or `—`. An entry is `<id>` or `<id>: <text>` | `PLAT-13: SqlAlchemyRepository; PLAT-17: PortContract` |
| `date` | YYYY-MM-DD | `2026-11-10` |
| `name` | One kebab-case name in backticks | `` `add-export` `` |
| `change` | A `name` that must be an open or archived change | `` `add-dev-roadmap-tool` `` |
| `text` | Any text | `Signing out deletes it.` |

An `id-notes` value names records, as an `id-list` value does, and tells what each
one gives. After `; `, a new entry starts when the text before the first `:`, or the
whole part when it has no `:`, is one word that holds a digit. Otherwise the part
continues the note before it. So a note can hold `; `, as in
`PLAT-13: reads; writes later; PLAT-17: PortContract`. The check validates each id as
in an `id-list` field, linked files included. The `next` command, the `--where` filter
and view filters use the ids. The export gives a list of objects with the keys `id`
and `note`, and `note` is null for an entry without text.

The check makes sure that a `change` value is a change only when the tool gets the
folder of changes with `--changes-dir`. An archived change is a folder in
`<changes-dir>/archive/` whose name is a date and the change name, for example
`2026-10-03-harden-sharing-abuse`.

## Views

A view is a part of the file that the tool writes. It is between
`<!-- view: <name> -->` and `<!-- /view -->`. The `fmt` command rebuilds every view
from the records and the profile, and changes no other line. The check fails when a
view differs from what `fmt` writes. So you edit only records, and then you run `fmt`.

A `table` view lists the records of its types in its section, in file order. No view
gives the next free id. The `next-id` command computes it when you need it.

## Declared tables

A declared table is a table that people write by hand, outside any marker. The profile
names its section and its columns. The check makes sure that the first table in that
section has these columns, and that each row has one cell for each column.

## Linked files

A project can keep more than one roadmap file, for example one for the platform and
one for each product. A record in one file can depend on a record in another file. The
profile table `links` names the other files:

```markdown
<!-- profile: links -->
| File | Prefixes |
|---|---|
| platform/ROADMAP.md | PLAT- |
| core/ROADMAP.md | CORE-, CORE-LEG- |
<!-- /profile -->
```

File is the path of the other roadmap file, relative to the folder of this file.
Prefixes lists the prefixes of the other file that this file can use, separated by
commas. A linked prefix must not be a prefix of this file.

These rules apply:

1. An `id-list` value with a linked prefix is an id. The check makes sure that it is
   a record in the linked file.
2. The check reports a linked file that does not exist or that cannot be read. It
   also reports a prefix of the table that is not a prefix of the linked file.
3. The tool reads each linked file once. It does not read the links of a linked file.
4. The `next` command treats a dependency in a linked file as done only when its
   status in that file is the done value of that file.
5. The `next-id` command counts only the prefixes of this file.
6. The export lists the rows of the table in `profile.links`. A record keeps its ids
   as they are written, without the name of the linked file.

A file without a `links` table behaves as before, and its export has no `links` key.

## Rules that the grammar does not state

1. A level-3 heading is a record only when its first word looks like an id of the
   profile: it starts with a prefix, and digits follow. An optional hyphen can stand
   between the prefix and the digits. Then the whole id must match the pattern of a
   record type with that prefix.
2. A bullet `- **<id>** ` is a compact record only in a section that the profile
   allows for compact records. Elsewhere it is prose.
3. Markers count only at the start of a line, outside records and code fences. A
   marker inside a record is text.
4. Lines in a code fence are never structure.
5. Each id occurs once in the file.
6. A value in an `id-list` field, and the id of each `id-notes` entry, is an id by the
   rule of item 1: it starts with a prefix, digits follow, and the pattern of that
   prefix matches it. Each of these ids is a record in the file or an id in the
   held-ids table. An id with a prefix of the `links` table is a record in the linked
   file instead.

## Grammar rules

`roadmap.ebnf` defines these rules. A test makes sure that each one exists there.

| Grammar rule | Meaning |
|---|---|
| `roadmap` | The whole file. |
| `section` | A level-2 heading. |
| `subsection` | A level-3 heading that is not a record. |
| `record` | A full record. |
| `record-head` | The heading of a full record. |
| `field` | One field line of a record. |
| `continuation` | A line that continues a prose field or a compact record. |
| `end-line` | The `---` line that ends a record. |
| `compact` | A compact record. |
| `compact-status` | The status and note on the first line of a compact record. |
| `group` | A bold line that starts a group of compact records. |
| `profile` | A profile table with its markers. |
| `view` | A view with its markers. |
| `fence` | A code fence. |
| `table-row` | A row of a Markdown table. |
| `prose` | Any other line. |
| `id` | A record id. |
| `prefix` | The start of an id. The `record-types` table lists the prefixes. |

## The next free id

The `next-id` command returns one more than the highest id of the prefix in three
places: the file, the held-ids table, and the file on `origin/main`. On a branch, main
can hold ids that it took after the branch was cut, so the command reads main too. Run
`git fetch` first, so that `origin/main` is current. The command reads no other branch.

Main can still hold an older format. So for main, the tool reads only the lines that
start a record in this format or in the older one: `### <id>`, `| <id> |` and
`- **<id>**`, outside code fences.

Two open branches can take the same id. When the second branch merges main, the check
reports that the id is used twice, and that branch takes a new id.

## The commands

The `roadmap` command takes the file with `--file`. README.md describes every command and its
options. The check prints each problem on one line as `<file>:<line>: <subject>: <message>`.
It exits with 0 when it finds no problem, with 1 when it finds one, and with 2 when it
cannot read the file.

## Reading the file with Bash

The line rules make these questions easy with standard tools. The examples use
`docs/ROADMAP.md`. Change the path for your project.

The status of one record:

```bash
awk '/^### R-135 /{p=1} p && /^- \*\*Status\*\*:/{print; exit}' docs/ROADMAP.md
```

One whole record:

```bash
awk '/^### R-135 /{p=1} p{print} p && /^---$/{exit}' docs/ROADMAP.md
```

The id and title of every full record:

```bash
grep -E '^### [A-Z][A-Z0-9-]*[0-9] — ' docs/ROADMAP.md
```

The rows of every view that show a status, for example all items that are not started:

```bash
grep -E '^\| R-[0-9]{3} \|' docs/ROADMAP.md | grep '`not started`'
```

A prose field can continue over several lines, so `grep` sees only its first line. For
those fields, use the JSON export and `jq`:

```bash
roadmap --file docs/ROADMAP.md export \
  | jq -r '.records[] | select(.fields.status == "not started") | .id'
```

## Reading the file with other languages

A reader in another language is correct when it gives the output in `samples/` for
each sample file. `samples/*.json` is the export of each valid sample.
`samples/errors/*.md` each have one error, and `samples/errors/*.expected` holds the
one line that the check prints for it. The tests of the reference tool run the error
samples with `--changes-dir changes`, from inside `samples/errors/`. The `link-*`
samples link the file `samples/errors/links/platform.md`.

A tool can also use the reference tool and read its JSON. The export follows
`roadmap_assist/roadmap.schema.json`, so TypeScript types can come from that schema.

## Versions

This document describes `roadmap/1`. A change that makes an old file invalid, or that
changes the export of an old file, gets a new version, such as `roadmap/2`.

A new profile table or value type can stay in `roadmap/1` when every old file stays
valid and keeps its export. The `links` table and the `id-notes` type are such changes.
A reader that does not know a table or a type reports it as unknown, so update each
reader before a file uses one.
