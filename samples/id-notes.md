# Id notes — Roadmap

This sample has a dependency field of the type `id-notes`. Each entry is an id and the
part of that record that the item uses. It links `linked-platform.md`. The tests read
it, and its expected export is `id-notes.json`.

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| APP- | `APP-\d{2}` | item | full | 2 |
<!-- /profile -->

<!-- profile: fields -->
| Record | Field | Line | Type | Required | Values |
|---|---|---|---|---|---|
| item | Status | short | enum | yes | statuses |
| item | Depends on | prose | id-notes | yes | — |
<!-- /profile -->

<!-- profile: vocabulary statuses -->
| Status | Meaning |
|---|---|
| `done` | True today. |
| `not started` | Nothing exists. |
<!-- /profile -->

<!-- profile: sections -->
| Section | Default status | Order |
|---|---|---|
| 2 | — | priority |
<!-- /profile -->

<!-- profile: views -->
| View | Kind | Records | Section | Columns | Filter |
|---|---|---|---|---|---|
| work | table | item | 2 | Id, Item = Title, Status, Depends on | — |
<!-- /profile -->

<!-- profile: links -->
| File | Prefixes |
|---|---|
| linked-platform.md | PLAT- |
<!-- /profile -->

## 2. Work

<!-- view: work -->
| Id | Item | Status | Depends on |
|---|---|---|---|
| APP-01 | Save a draft | `done` | PLAT-13: SqlAlchemyRepository |
| APP-02 | Plug-in export | `not started` | APP-01; PLAT-13: SqlAlchemyRepository. Reads only; writes come later; PLAT-17: PortContract |
| APP-03 | Undo | `not started` | — |
<!-- /view -->

### APP-01 — Save a draft

- **Status**: `done`
- **Depends on**: PLAT-13: SqlAlchemyRepository

---

### APP-02 — Plug-in export

- **Status**: `not started`
- **Depends on**: APP-01; PLAT-13: SqlAlchemyRepository. Reads only; writes come
  later; PLAT-17: PortContract

---

### APP-03 — Undo

- **Status**: `not started`
- **Depends on**: —

---
