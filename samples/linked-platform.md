# Platform — Roadmap

This sample is one of three linked files: `linked-platform.md`, `linked-core.md` and
`linked-frontends.md`. It links no other file. Its expected export is
`linked-platform.json`.

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
| Done value | `shipped` |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| PLAT- | `PLAT-\d{2}` | item | full | 2 |
<!-- /profile -->

<!-- profile: fields -->
| Record | Field | Line | Type | Required | Values |
|---|---|---|---|---|---|
| item | Status | short | enum | yes | statuses |
<!-- /profile -->

<!-- profile: vocabulary statuses -->
| Status | Meaning |
|---|---|
| `shipped` | In production. |
| `building` | Work is open. |
<!-- /profile -->

<!-- profile: sections -->
| Section | Default status | Order |
|---|---|---|
| 2 | — | priority |
<!-- /profile -->

## 2. Work

### PLAT-13 — SqlAlchemy repository

- **Status**: `shipped`

---

### PLAT-17 — Port contract

- **Status**: `building`

---
