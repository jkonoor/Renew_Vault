# Phase 2: Full Tracked Item, Masters, CRUD UI

Date: 2026-07-07
Status: **Draft**

## Goal

Grow the Phase 1 tracer bullet into a usable register: the full Tracked Item
schema, its Link masters (Document Type, Vendor), the Reminder Rule child table,
and a create/edit/detail flow in the SPA — all over DocType REST. Still no
reminders, renewals, or RBAC.

## Product Outcome

- A user can create/edit a Tracked Item from the SPA with all its fields,
  including a `document_type`, a `vendor`, an owner, an assignee, and any number
  of reminder-rule rows.
- The list shows title / type / vendor / expiry / status and links to a detail
  page showing the full record (info only for now).
- Document Type and Vendor can be picked (and created inline via Link).

## Non-Goals

- Reminders / escalation / the daily job / Reminder Log (Phase 3).
- Renewal History, renew/cancel, `Cancelled` status (Phase 4).
- RBAC, permission query conditions, dashboard aggregates (Phase 4/5).

## Design (per layer)

### DocTypes
- **Tracked Item** — add the remaining fields from the data model: `document_type`
  (Link → Document Type), `vendor` (Link → Vendor), `owner_person` (Link → User,
  reqd), `assignee` (Link → User), `issue_date` (Date), `notes` (Text), native
  file attachments, and `reminder_rules` (Table → Reminder Rule). Use tab/column
  breaks for a friendly form (per CLAUDE.md). Do **not** add a reserved `owner`
  field.
- **Reminder Rule** (`istable`) — `days_before` (Int, reqd), `label` (Data, optional).
- **Document Type** (master) — `title` (Data).
- **Vendor** (master) — `title` (Data), optional `contact_email` (Data).

Reminder rules are captured now (they're part of the item form) but nothing acts
on them until Phase 3.

### Backend
- Logic stays on the `Tracked Item` controller; `compute_status` already lives in
  `renew_vault/status.py`. No new whitelisted endpoints — REST covers CRUD.

### Frontend
- `/items/new` and `/items/:id/edit` — form via frappe-ui `FormControl` +
  `createDocumentResource`; child-table editor for reminder rules.
- `/items/:id` — detail (info only; Renewals/Reminders/Audit tabs are stubbed,
  filled in later phases).
- `/items` — extend the Phase 1 list with type/vendor columns.

## Verification

1. `bench --site renew.local migrate`; create a Tracked Item with a document type,
   vendor, owner, assignee, and two reminder rules → saves; status still computed.
2. SPA: create → edit → the record round-trips (child rows persist). Detail page
   renders every field.
3. `bench --site renew.local run-tests --app renew_vault` — controller test for
   the expanded schema + status still green.

## Definition of Done

A user can fully CRUD a Tracked Item (with masters + reminder rules) from the SPA,
and it lists/detail-renders correctly. Next: the reminder engine acts on the rules.

## As-built (in progress)

- **Slice 1 — masters + link fields (2026-07-09):** Added `Document Type` and
  `Vendor` master DocTypes (title, `Vendor.contact_email`; both `autoname:
  field:title`). Added `document_type` + `vendor` Link fields to Tracked Item
  (column break for a friendlier form). Extended the SPA list with Type/Vendor
  columns. Regression test `test_item_links_document_type_and_vendor` round-trips
  both links. Browser-verified the list against `renew.local`.
  - _Dev-serve note:_ `serve_default_site: true` (default `v16.local`) means
    `bench serve` won't route by host — use `bench --site renew.local serve
    --port <p>` to browser-check this app.
- **Slice 2 — scalar fields + detail page (2026-07-09):** Added `issue_date`
  (Date), `owner_person` (Link User, reqd, `default: __user` so REST seeds fill
  the session user), `assignee` (Link User) and `notes` (Text) to Tracked Item,
  laid out with People/Notes section breaks. New SPA route `/items/:id`
  (`TrackedItem.vue`, `createDocumentResource`) renders every field info-only;
  the list's Title cell is now a `RouterLink` into detail. Controller test
  `test_item_people_and_notes_round_trip` covers the new fields; Playwright gains
  a list→detail navigation spec. Also fixed the pre-existing list spec: frappe-ui
  `ListView` renders rows as `<button>`, so `[role="row"]` matched nothing —
  switched to `locator('button', {hasText})`.
  - _Detail tabs:_ Renewals/Reminders/Audit tabs still deferred to Phases 3–4.
- **Slice 3 — reminder-rule child table (2026-07-09):** Added child DocType
  `Reminder Rule` (`istable`; `days_before` Int reqd, `label` Data) and the
  `reminder_rules` Table field on Tracked Item under a Reminder Rules section.
  Detail page (`TrackedItem.vue`) lists each rule info-only (`N days before —
  label`, empty-state fallback). Controller test
  `test_item_reminder_rules_round_trip` and an assertion in the detail E2E spec
  cover it. Real-browser verified against a dedicated `bench --site renew.local
  serve` (the shared :8000 server serves the default site).
- **Slice 4 — create form (2026-07-09):** New `/items/new` route
  (`NewTrackedItem.vue`) with `FormControl` for every scalar field and
  `Autocomplete` for the four Link fields (`document_type`, `vendor`,
  `owner_person`, `assignee`), backed by a small `useLinkOptions(doctype)`
  composable (`frappe.client.get_list`, client-side filtered — Autocomplete
  filters locally, no per-keystroke fetch needed). Submits via
  `frappe.client.insert`; the "New" button on the list routes here. No DocType
  or backend changes — the schema and REST insert already existed. Empty
  fields are dropped from the payload before insert so `owner_person`'s
  `default: __user` still backfills server-side (`Document._set_defaults()`
  only fills genuinely-absent fields, not empty strings — sending `""`
  explicitly blocked the default and surfaced a real mandatory-field bug,
  caught by the new E2E spec leaving Owner blank).
  - _Deviation:_ the Autocomplete toggle button defaults to
    `type="submit"` inside a `<form>` (frappe-ui doesn't set `type="button"`),
    so opening any dropdown silently submitted the form. Fixed by dropping the
    `<form>` wrapper in favor of a plain `<div>` with the Create button's own
    `@click` handler.
  - Reminder-rule row editing and `/items/:id/edit` (updating an existing
    item) are still deferred — this slice only covers create.
- **Slice 5 — edit form (2026-07-09):** New `/items/:id/edit` route
  (`EditTrackedItem.vue`), reusing the create form's field layout but bound
  directly to `createDocumentResource`'s reactive `item.doc` (no separate
  `form` object) and saved via its built-in `.save()` action
  (`frappe.client.set_value`). An "Edit" button on the detail page
  (`TrackedItem.vue`) routes here via frappe-ui `Button`'s `:route` prop —
  matches the existing "New" button pattern and avoids nesting an anchor
  inside a button (a pattern flagged in an earlier review). New E2E spec
  ("edits an item from its detail page and persists the change") + real-browser
  screenshots verified. Reminder-rule row editing and file attachments remain
  deferred.
  - _Verified live:_ editing a handful of legacy Phase-1 seed rows on
    `renew.local` that predate the `owner_person` field fails with a clean
    `MandatoryError` banner (not a crash) — a known, already-documented gap
    (see the `f66949a` review's "Notes" section) affecting only that stale
    dev-site data, not items created via the New form or REST (which always
    get `owner_person` defaulted at insert). No fix needed for this slice.
- **Slice 6 — reminder-rule row editor (2026-07-09):** New shared
  `ReminderRulesEditor.vue` component (days-before/label row pair + remove
  button + "Add Reminder Rule"), wired into both `NewTrackedItem.vue`
  (`form.reminder_rules`) and `EditTrackedItem.vue` (`item.doc.reminder_rules`).
  Emits a replacement array on every change rather than mutating props in
  place. No DocType/backend changes — the `reminder_rules` Table field and
  round-trip already existed from slice 3. New E2E coverage: create-with-rule
  assertion, edit-and-rename-rule assertion, and a dedicated remove-rule case.
  Real-browser screenshot verified (add/remove both rows).
  - _Bug fixed along the way:_ frappe-ui's `Button` always sets
    `:aria-label="label"` on its native `<button>` *after* `v-bind="$attrs"`,
    so a manually-passed `aria-label` attr gets silently wiped when `label`
    is unset — the icon-only remove button had no accessible name and
    Playwright's `getByRole('button', { name: ... })` timed out. Fixed by
    using Button's own `icon`/`label` props (`icon="x" label="Remove
    reminder rule"`) instead of nesting a manual `FeatherIcon` + `aria-label`.
- **Slice 7 — file attachments (2026-07-09):** New `ItemAttachments.vue`
  component on the detail page, listing files via `frappe.client.get_list`
  on the core `File` doctype (filtered by `attached_to_doctype`/
  `attached_to_name`) and uploading via frappe-ui's `FileUploader`
  (`/api/method/upload_file`, standard REST). Remove uses
  `createListResource`'s built-in `.delete` action
  (`frappe.client.delete`), which also drives the list refresh on
  success. No DocType change — Frappe's native file-attachment relation
  needs no field on Tracked Item, per spec. New E2E case (upload → shows
  filename → remove → empty state), real-browser screenshot verified,
  console error-free.
  - Phase 2 is now feature-complete per this spec.
