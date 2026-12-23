# Pipe in a pattern — Roadmap

This sample has a pattern with a `|` in the `record-types` table. A `|` inside a table
cell is written `\|`, and the reader reads it as `|`. The tests read it, and its
expected export is `pipe-in-pattern.json`.

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| API-, WEB- | `(API\|WEB)-\d{2}` | item | full | 2 |
<!-- /profile -->

<!-- profile: fields -->
| Record | Field | Line | Type | Required | Values |
|---|---|---|---|---|---|
| item | Status | short | enum | yes | statuses |
| item | Depends on | short | id-list | yes | — |
<!-- /profile -->

<!-- profile: vocabulary statuses -->
| Status | Meaning |
|---|---|
| `done` | True today. |
| `not started` | Nothing exists. |
<!-- /profile -->

## 2. Work

### API-01 — An endpoint for exports

- **Status**: `done`
- **Depends on**: —

---

### WEB-01 — An export button

- **Status**: `not started`
- **Depends on**: API-01

---
