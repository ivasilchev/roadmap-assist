# Example with Spec Kit — Roadmap

This sample shows a roadmap for a project that builds each feature with Spec Kit. The
Spec field names the feature folder in `specs/`, and the statuses follow the steps of
Spec Kit. The tests read it, and its expected export is `spec-kit.json`. The folder
`spec-kit/specs/` holds the feature folders that the Spec values name.

## 1. How to use this document

Edit records only. The tables between view markers are rebuilt by the `fmt` command.
Run the check with `--changes-dir specs`, so that each Spec value must name a feature
folder.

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
| F- | `F-\d{3}` | feature | full | 2, 3 |
| F- | `F-\d{3}` | later-feature | compact | 4 |
<!-- /profile -->

<!-- profile: fields -->
| Record | Field | Line | Type | Required | Values |
|---|---|---|---|---|---|
| feature | Status | short | enum | yes | statuses |
| feature | Depends on | short | id-list | yes | — |
| feature | Spec | short | change | no | — |
| feature | Outcome | prose | text | yes | — |
| feature | Evidence | prose | text | if Status = `done` | — |
| later-feature | Status | short | enum | no | statuses |
<!-- /profile -->

<!-- profile: vocabulary statuses -->
| Status | Meaning |
|---|---|
| `not started` | No spec exists. |
| `specified` | `/speckit-specify` wrote `spec.md`. |
| `planned` | `/speckit-plan` and `/speckit-tasks` wrote `plan.md` and `tasks.md`. |
| `in progress` | `/speckit-implement` is building it. |
| `done` | `/speckit-converge` reported `Converged`. Carries evidence. |
| `blocked` | Cannot start. |
| `dropped` | Decided against. |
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
| now | table | feature | 2 | Id, Feature = Title, Status, Spec | — |
| next | table | feature | 3 | Id, Feature = Title, Status, Spec | — |
<!-- /profile -->

## 2. Now

<!-- view: now -->
| Id | Feature | Status | Spec |
|---|---|---|---|
| F-001 | Sign in with a passkey | `done` | `001-passkey-sign-in` |
| F-002 | Export a library | `in progress` | `002-library-export` |
<!-- /view -->

### F-001 — Sign in with a passkey

- **Status**: `done`
- **Depends on**: —
- **Spec**: `001-passkey-sign-in`
- **Outcome**: A person signs in without a password.
- **Evidence**: `/speckit-converge` reported `Converged`. Released in `v1.2`.

---

### F-002 — Export a library

- **Status**: `in progress`
- **Depends on**: F-001
- **Spec**: `002-library-export`
- **Outcome**: A person downloads everything they saved, as one file.

---

## 3. Next

In order. The first feature that is not done and not blocked is the next one to take.

<!-- view: next -->
| Id | Feature | Status | Spec |
|---|---|---|---|
| F-003 | Share a collection | `not started` | — |
<!-- /view -->

### F-003 — Share a collection

- **Status**: `not started`
- **Depends on**: F-002
- **Outcome**: A person sends a link that shows one collection, read-only.

---

## 4. Later

Wanted, not ordered. All `not started` unless a feature says otherwise.

- **F-004** Import from a browser bookmark file.
- **F-005** Offline reading on a phone.
