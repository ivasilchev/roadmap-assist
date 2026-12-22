# Error samples — base

Each sample in this folder is this file with one change. The file
`<name>.expected` holds the one problem that the check reports.

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| R- | `R-\d{3}` | item | full | 2 |
| R- | `R-\d{3}` | later-item | compact | 3 |
<!-- /profile -->

<!-- profile: fields -->
| Record | Field | Line | Type | Required | Values |
|---|---|---|---|---|---|
| item | Kind | short | enum | yes | kinds |
| item | Status | short | enum | yes | statuses |
| item | Surfaces | short | enum-list | no | surfaces |
| item | Depends on | short | id-list | yes | — |
| item | Date | short | date | no | — |
| item | Change | short | change | no | — |
| item | Outcome | prose | text | yes | — |
| item | Evidence | prose | text | if Status = `done` | — |
| later-item | Status | short | enum | no | statuses |
<!-- /profile -->

<!-- profile: vocabulary statuses -->
| Status | Meaning |
|---|---|
| `done` | True today. |
| `in progress` | A change is open. |
| `not started` | Nothing exists. |
<!-- /profile -->

<!-- profile: vocabulary kinds -->
| Kind | Meaning |
|---|---|
| `feature` | Something a person can do. |
<!-- /profile -->

<!-- profile: vocabulary surfaces -->
| Surface | Meaning |
|---|---|
| `API` | The server. |
| `web` | The web app. |
<!-- /profile -->

<!-- profile: sections -->
| Section | Default status | Order |
|---|---|---|
| 2 | — | priority |
| 3 | `not started` | none |
<!-- /profile -->

<!-- profile: views -->
| View | Kind | Records | Section | Columns | Filter |
|---|---|---|---|---|---|
| now | table | item | 2 | Id, Item = Title, Status | — |
<!-- /profile -->

<!-- profile: declared-tables -->
| Table | Section | Columns |
|---|---|---|
| risks | 4 | Risk, Effect |
<!-- /profile -->

<!-- profile: held-ids -->
| Id | Held for |
|---|---|
| R-009 | an item that is not written yet |
<!-- /profile -->

## 2. Now

<!-- view: now -->
| Id | Item | Status |
|---|---|---|
| R-001 | Sign in with a passkey | `done` |
| R-002 | Export a library | `in progress` |
| R-001 | Sign in again | `in progress` |
<!-- /view -->

### R-001 — Sign in with a passkey

- **Kind**: `feature`
- **Status**: `done`
- **Surfaces**: API, web
- **Depends on**: —
- **Change**: `add-passkeys`
- **Outcome**: A person signs in without a password.
- **Evidence**: Released in `v1.2`.

---

### R-002 — Export a library

- **Kind**: `feature`
- **Status**: `in progress`
- **Depends on**: R-001
- **Date**: 2026-01-15
- **Change**: `add-export`
- **Outcome**: A person downloads everything they saved, as one
  file.

---

### R-001 — Sign in again

- **Kind**: `feature`
- **Status**: `in progress`
- **Depends on**: —
- **Outcome**: A second record with the same id.

---

## 3. Later

- **R-005** Capture from a phone.

## 4. Risks

| Risk | Effect |
|---|---|
| The only maintainer is away | Releases stop |
