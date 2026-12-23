# Frontends — Roadmap

This sample is one of three linked files. It links two files: `linked-core.md` and
`linked-platform.md`. Its expected export is `linked-frontends.json`.

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| FE- | `FE-\d{2}` | item | full | 2 |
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
| linked-core.md | CORE- |
| linked-platform.md | PLAT- |
<!-- /profile -->

## 2. Work

### FE-01 — A plug-in settings page

- **Status**: `not started`
- **Depends on**: CORE-02

---

### FE-02 — A session list

- **Status**: `not started`
- **Depends on**: CORE-01, PLAT-13

---
