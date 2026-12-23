---
name: roadmap
description: Read, edit and check a roadmap file in the roadmap/1 format with the `roadmap` command. If a task reads or changes ROADMAP.md or another roadmap/1 file, use it. Also use it to pick the next item, add a record, or get a new id.
---

# roadmap/1 files

The file is Markdown. Its profile tables (`<!-- profile: ... -->`) set every rule: record types, fields, allowed values, sections. Read the profile of the file, not your memory, for those rules. FORMAT.md in the roadmap-assist repository describes the format in full.

Give `--file <path>` before the command. The default is `ROADMAP.md`.

This skill ships with the `roadmap-assist` package, and `roadmap --version` names the version of the package. After an upgrade, run `roadmap skill --install` to update this file.

## Read

Use the command, not a read of the whole file:

- `roadmap show <id>` prints one record. Add `--json` for its fields.
- `roadmap list [--status S] [--type T] [--section N] [--where "Field = value"]... [--json]` prints id, status and title, tab-separated.
- `roadmap next` prints the first item to take.
- `roadmap export` prints the whole file as JSON.

## Edit

1. Edit only records. Never edit the text between `<!-- view: ... -->` and `<!-- /view -->`.
2. For a new record, run `git fetch`, then `roadmap next-id [prefix]`. Never guess an id.
3. Run `roadmap fmt`. It rebuilds the views.
4. Run `roadmap check`. Fix each problem it prints as `file:line: subject: message`, and run it again until it exits with 0.

## Record syntax

A full record:

```markdown
### R-002 — Title

- **Status**: `not started`
- **Depends on**: R-001
- **Outcome**: One sentence.

---
```

Put a blank line before `---`. A value of `—` means no value or an empty list. Use the field names, order and values of the `fields` and `vocabulary` tables. Enum values go in backticks.

An `id-list` field holds ids separated by commas: `R-001, R-003`. An `id-notes` field holds entries separated by `; `, each an id with an optional note: `PLAT-13: SqlAlchemyRepository; PLAT-17: PortContract`.

## Linked files

A `links` profile table names other roadmap files and their prefixes. An id with one of those prefixes names a record in that file. To read or change that record, run the command with `--file` set to the linked file. `roadmap next` counts a linked dependency as done only when its status in the linked file is the done value of that file. `roadmap next-id` gives ids only for the prefixes of the file itself.

A compact record, only in a section that the profile marks compact:

```markdown
- **R-004** Title — `partial`: an optional note.
```

Exit codes: 0 no problem, 1 a problem or no result, 2 the file cannot be read.
