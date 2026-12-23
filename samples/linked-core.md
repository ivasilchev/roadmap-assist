# Core engine — Roadmap

This sample is one of three linked files. It links `linked-platform.md`, so a record
here can depend on a `PLAT-` record there. Its expected export is `linked-core.json`.

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| CORE- | `CORE-\d{2}` | item | full | 2 |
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

<!-- profile: sections -->
| Section | Default status | Order |
|---|---|---|
| 2 | — | priority |
<!-- /profile -->

<!-- profile: links -->
| File | Prefixes |
|---|---|
| linked-platform.md | PLAT- |
<!-- /profile -->

## 2. Work

### CORE-01 — Store sessions

- **Status**: `done`
- **Depends on**: PLAT-13

---

### CORE-02 — Plug-in ports

- **Status**: `not started`
- **Depends on**: PLAT-17

---
