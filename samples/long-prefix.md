# Core engine — Roadmap

This sample has a prefix with more than one part, `CORE-LEG-`, next to a prefix
`CORE-`. An `id-list` field holds ids of both prefixes. The tests read it, and its
expected export is `long-prefix.json`.

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| CORE- | `CORE-\d{2}` | item | full | 2 |
| CORE-LEG- | `CORE-LEG-\d{2}` | legacy | full | 3 |
<!-- /profile -->

<!-- profile: fields -->
| Record | Field | Line | Type | Required | Values |
|---|---|---|---|---|---|
| item | Status | short | enum | yes | statuses |
| item | Depends on | short | id-list | yes | — |
| legacy | Status | short | enum | yes | statuses |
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

<!-- profile: held-ids -->
| Id | Held for |
|---|---|
| CORE-LEG-07 | a legacy part that a person is still writing |
<!-- /profile -->

## 2. Work

### CORE-01 — Replace the legacy scheduler

- **Status**: `not started`
- **Depends on**: CORE-LEG-05, CORE-LEG-07

---

## 3. Legacy parts

### CORE-LEG-05 — The old scheduler

- **Status**: `done`

---
