# Example — Roadmap

This sample shows each part of the roadmap/1 format once. The tests read it, and its
expected export is `basic.json`.

## 1. How to use this document

Edit records only. The tables between view markers are rebuilt by the `fmt` command.

A code fence is never read as structure:

```markdown
### R-999 — Not a record, because it is inside a fence
```

<!-- profile: document -->
| Key | Value |
|---|---|
| Format | `roadmap/1` |
| Status field | Status |
| Done value | `done` |
| Skip values | `blocked`, `dropped` |
| Dependency field | Depends on |
<!-- /profile -->

<!-- profile: record-types -->
| Prefix | Pattern | Record | Form | Sections |
|---|---|---|---|---|
| R- | `R-\d{3}` | item | full | 2, 3 |
| R- | `R-\d{3}` | later-item | compact | 4 |
| G | `G\d+` | gate | full | 5.1 |
| D- | `D-\d{3}` | decision | full | 6 |
<!-- /profile -->

<!-- profile: fields -->
| Record | Field | Line | Type | Required | Values |
|---|---|---|---|---|---|
| item | Kind | short | enum | yes | kinds |
| item | Status | short | enum | yes | statuses |
| item | Gate | short | id-list | yes | — |
| item | Surfaces | short | enum-list | yes | surfaces |
| item | Depends on | short | id-list | yes | — |
| item | Change | short | change | no | — |
| item | Suggested change | short | name | no | — |
| item | Outcome | prose | text | yes | — |
| item | Evidence | prose | text | if Status = `done` | — |
| item | Detail | prose | text | no | — |
| later-item | Status | short | enum | no | statuses |
| gate | Status | short | enum | yes | statuses |
| gate | Items | short | id-list | yes | — |
| gate | Evidence | prose | text | yes | — |
| decision | Status | short | enum | yes | decision-statuses |
| decision | Date | short | date | no | — |
| decision | By | short | text | no | — |
<!-- /profile -->

<!-- profile: vocabulary statuses -->
| Status | Meaning |
|---|---|
| `done` | True today. Carries evidence. |
| `partial` | Some of it exists. |
| `in progress` | A change is open for it. |
| `not started` | Nothing exists. |
| `blocked` | Cannot start. |
| `dropped` | Decided against. |
<!-- /profile -->

<!-- profile: vocabulary kinds -->
| Kind | Meaning |
|---|---|
| `feature` | Something a person can do. |
| `ops` | Keeps the service running. |
<!-- /profile -->

<!-- profile: vocabulary surfaces -->
| Surface | Meaning |
|---|---|
| `API` | The server. |
| `web` | The web app. |
<!-- /profile -->

<!-- profile: vocabulary decision-statuses -->
| Status | Meaning |
|---|---|
| `open` | Not decided. |
| `taken` | Decided. |
<!-- /profile -->

<!-- profile: sections -->
| Section | Default status | Order |
|---|---|---|
| 2 | — | priority |
| 3 | — | priority |
| 4 | `not started` | none |
<!-- /profile -->

<!-- profile: views -->
| View | Kind | Records | Section | Columns | Filter |
|---|---|---|---|---|---|
| now | table | item | 2 | Id, Item = Title, Kind, Status | — |
| next | table | item | 3 | Id, Item = Title, Kind, Status | — |
| gates | table | gate | 5.1 | Id, Gate = Title, Status, Items | — |
| decisions-open | table | decision | 6 | Id, Decision = Title | Status = open |
<!-- /profile -->

<!-- profile: declared-tables -->
| Table | Section | Columns |
|---|---|---|
| risks | 7 | Risk, Effect |
<!-- /profile -->

<!-- profile: held-ids -->
| Id | Held for |
|---|---|
| R-005 | an item that a person is still writing |
<!-- /profile -->

## 2. Now

<!-- view: now -->
| Id | Item | Kind | Status |
|---|---|---|---|
| R-001 | Sign in with a passkey | `feature` | `done` |
<!-- /view -->

### R-001 — Sign in with a passkey

- **Kind**: `feature`
- **Status**: `done`
- **Gate**: G1
- **Surfaces**: API, web
- **Depends on**: —
- **Change**: `add-passkeys`
- **Outcome**: A person signs in without a password.
- **Evidence**: Released in `v1.2`.
- **Detail**: The first sign-in still asks for an email address, because the account
  needs a contact. Passkeys sync through the platform.

---

## 3. Next

In order. The first item that is not done and not blocked is the next one to take.

<!-- view: next -->
| Id | Item | Kind | Status |
|---|---|---|---|
| R-002 | Export a library | `feature` | `not started` |
| R-003 | Nightly backups | `ops` | `blocked` |
<!-- /view -->

### R-002 — Export a library

- **Kind**: `feature`
- **Status**: `not started`
- **Gate**: —
- **Surfaces**: web
- **Depends on**: R-001
- **Suggested change**: `add-export`
- **Outcome**: A person downloads everything they saved, as one file.

---

### R-003 — Nightly backups

- **Kind**: `ops`
- **Status**: `blocked`
- **Gate**: G1
- **Surfaces**: API
- **Depends on**: R-002
- **Outcome**: A copy of the database exists for each of the last seven nights.
- **Detail**: Blocked on a storage budget.

---

## 4. Later

Wanted, not ordered. All `not started` unless an item says otherwise.

**Capture** — Phase 2

- **R-004** Capture from the clipboard on a phone, when the phone allows it.
- **R-006** Offline capture queue — `partial`: the queue exists, and nothing drains it
  yet.

## 5. Gates

### 5.1 Beta

<!-- view: gates -->
| Id | Gate | Status | Items |
|---|---|---|---|
| G1 | People can sign in safely | `partial` | R-001, R-003 |
<!-- /view -->

### G1 — People can sign in safely

- **Status**: `partial`
- **Items**: R-001, R-003
- **Evidence**: Passkeys work. Backups do not exist yet.

---

## 6. Decisions

<!-- view: decisions-open -->
| Id | Decision |
|---|---|
| D-002 | Which storage provider holds the backups |
<!-- /view -->

### D-001 — The beta is invitation-only

- **Status**: `taken`
- **Date**: 2026-01-15
- **By**: owner

---

### D-002 — Which storage provider holds the backups

- **Status**: `open`

---

## 7. Risks

| Risk | Effect |
|---|---|
| The only maintainer is away | Releases stop |
