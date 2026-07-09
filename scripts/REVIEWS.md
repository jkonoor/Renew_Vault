# QA Reviews — RenewVault

QA agent prepends the newest review here. The implementer reads this file first
each iteration and fixes any open (⚠️ CHANGES REQUESTED) findings before new work.

---

## 2026-07-09 — `594e541` feat(items): add Tracked Item create form (Phase 2 slice 4)

**Status: ✅ RESOLVED** — the blocking finding below was fixed in a follow-up
iteration (frontend `isValid` guard + backend `frappe.throw` hardening);
everything else in this slice checked out live.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` → **5 passed**, unaffected
  (no backend change).
- `yarn build` (frontend) → clean; `NewTrackedItem` chunk emitted.
- Ran the actual E2E spec against a live `bench --site renew.local serve --port 8005`
  (`BASE_URL=http://localhost:8005 npx playwright test e2e/tests/tracked-items.spec.ts`)
  → **4 passed**, including the new "creates an item from the SPA and lands on its
  detail page" case. This also re-verifies both bugs the commit claims to have
  fixed: the create flow succeeds with `Owner` left blank (defaults to session user
  server-side) and the Document Type / Vendor Autocomplete dropdowns open without
  submitting the form early.
- Router order confirmed safe: `/items/new` is registered before `/items/:id`, so it
  doesn't get swallowed as an `:id` param.
- `useLinkOptions`/`FormControl` wiring matches every scalar + Link field on
  `Tracked Item` except `status` (read-only, correctly excluded) and
  `reminder_rules` (Table field, explicitly deferred per the spec's own As-built
  note) — frontend/backend sync convention satisfied for this slice's scope.

### Spec fit
Matches `specs/02_full_item_masters_crud.md` slice 4 as documented: `/items/new`
form for all scalars + the four Link fields, `useLinkOptions` composable, "New"
button on the list, no DocType/backend change. `PROGRESS.md` and the spec's
As-built section are reconciled correctly, including the two real bugs and the
`<form>` → `<div>` deviation.

### Findings

1. **Blank required fields crash with a raw 500 instead of a clean validation
   message** — `frontend/src/pages/NewTrackedItem.vue:82-88`. Fixing bug #2 (the
   Autocomplete-submits-early issue) dropped the `<form>` wrapper in favor of a
   plain `<div>`, but nothing replaced the validation that a `<form>` submit would
   have given the `required` attributes on `Title`/`Expiry Date` — those attributes
   are now purely cosmetic (`FormLabel` just renders the `*`; there's no submit
   event left to enforce them). `createItem.submit()` fires unconditionally on
   click.
   Reproduced live: clicking "New" → "Create" with `Title`/`Expiry Date` left blank
   sends the insert straight to the backend, which crashes in
   `TrackedItem.validate()` (`renew_vault/renew_vault/doctype/tracked_item/tracked_item.py:8`
   calling `compute_status(self.expiry_date, ...)` unconditionally) →
   `renew_vault/status.py:9` `_as_date(None)` → `date.fromisoformat(str(None))` →
   `ValueError: Invalid isoformat string: 'None'`. This is an unhandled exception
   (confirmed via `bench --site renew.local console`), not Frappe's normal
   "Expiry Date is mandatory" message — it fires before Frappe's own mandatory-field
   check gets a chance to run, and the SPA just renders it as "Internal Server
   Error" in `ErrorMessage` with a full Python traceback in the response body,
   which is also a minor error-detail leak.
   Failure scenario: any user clicks "New" then "Create" without filling in Expiry
   Date (a plausible slip — nothing on the page stops them) → ugly, unbranded 500.
   No regression test currently covers this path (the E2E spec always fills
   `expiry_date`).
   Suggested fix: guard in the click handler (don't call `createItem.submit()`
   unless `form.title` and `form.expiry_date` are non-empty; frappe-ui's
   `FormControl`/`ErrorMessage` pattern elsewhere in this repo doesn't do client
   validation either, so a small `computed` "isValid" + `:disabled` on the Create
   button is the simplest fix) **and**, since `status.py`/`tracked_item.py` will
   happily be called with a `None` expiry date from any future entry point (import,
   API script, etc.), harden `compute_status`/`_as_date` to raise a friendly
   `frappe.throw` instead of leaking a raw `ValueError` for a `None` input.

   **Fix applied:** `NewTrackedItem.vue` now has a `computed isValid` (title +
   expiry_date non-empty) bound to `:disabled` on the Create button.
   `renew_vault/status.py:compute_status` now raises `frappe.throw("Expiry
   Date is required to compute status")` for a falsy `expiry_date` instead of
   letting `_as_date` raise a raw `ValueError`. Regression coverage: backend
   `test_insert_without_expiry_date_raises_friendly_error` (verified failing
   pre-fix, passing post-fix) and E2E `disables Create until title and expiry
   date are filled`. Advisory below left open — not blocking.

### Advisories (non-blocking)
1. **Unbounded Link-option queries** — `frontend/src/composables/useLinkOptions.js:6-12`.
   `limit_page_length: 0` with no `filters` fetches the entire `User` table (all
   enabled *and* disabled accounts, including `Administrator`/`Guest`/service users)
   into the Owner/Assignee Autocomplete on every visit to `/items/new`. Harmless at
   today's scale, but worth an `enabled: 1` filter on `User` now, and a page-length
   cap once master lists grow past a few hundred rows — matches the "unbounded
   queries" concern this review is meant to catch.

---

## 2026-07-09 — `3bf8efc` feat(items): add Reminder Rule child table (Phase 2 slice 3)

**Status: ✅ DONE** — no blocking issues. Two low-severity advisories below.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` (tracked_item module) →
  **5 passed**, incl. new `test_item_reminder_rules_round_trip` (child rows persist,
  `days_before`/`label` round-trip, optional `label` omitted on row 2).
- DB migrated on `renew.local`: `Reminder Rule` DocType exists, `tabReminder Rule`
  has `days_before` column, and `Tracked Item.reminder_rules` is a `Table` →
  `Reminder Rule` field.
- `yarn build` (frontend) → clean, `TrackedItem` chunk re-emitted (1.88 kB).

### Spec fit
Matches `specs/02_full_item_masters_crud.md` slice 3 exactly: `Reminder Rule`
(`istable`; `days_before` Int reqd, `label` Data optional), `reminder_rules` Table
field under a "Reminder Rules" section break, `TrackedItem.vue` lists each rule
info-only with empty-state fallback. Spec As-built + `PROGRESS.md` reconciled.
Create/edit child-table editor is correctly deferred (info-only detail per spec).
No new endpoints (REST only), no guest surface, no PII in payload.

### Frontend/backend sync
Satisfied. `reminder_rules` is guarded with `?.length` (no crash when absent) and
rendered as `N days before — label`. The E2E assertion (`tracked-items.spec.ts:83`)
seeds a rule via REST and asserts the rendered `30 days before — First notice`
string — fails without the Vue change (regression coverage present). The controller
test fails without the DocType field (unknown field → empty child list → length
assertion fails). Verified both directions hold.

### Advisories (non-blocking)
1. **No lower-bound validation on `days_before`** —
   `renew_vault/doctype/reminder_rule/reminder_rule.py:1`. `reqd` on an Int treats
   `0` as satisfied, and negatives are accepted. A rule of `0`/`-5` days is
   semantically meaningless and will bite the Phase 3 reminder engine (fires today
   / never). Suggest a `validate()` on `ReminderRule` (or on the parent) rejecting
   `days_before <= 0` when the engine lands. Fine to defer, but note it now.
2. **Duplicate rules not prevented** — two rows with the same `days_before` would
   produce duplicate reminders once the engine exists. Not in this slice's scope;
   flag for the reminder-engine spec.

---

## 2026-07-09 — `f66949a` feat(items): Tracked Item detail page + scalar fields (Phase 2 slice 2)

**Status: ✅ DONE** — no blocking issues. Two low-severity advisories below.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` → **4 passed** (incl. new
  `test_item_people_and_notes_round_trip`, which confirms `owner_person` defaults to
  the session user and `assignee`/`notes` round-trip).
- DB migration applied: `issue_date`, `owner_person`, `assignee`, `notes` columns
  exist on `tabTracked Item`.
- `yarn build` (frontend) → clean, `TrackedItem` chunk emitted.
- Confirmed frappe-ui `ListRow` renders each row as `<button>` (no `getRowRoute`),
  so the previous `[role="row"]` selector genuinely matched nothing — the switch to
  `locator('button', {hasText})` is correct. Detail nav uses `getByRole('link')`,
  which resolves the title `RouterLink` (an `<a>`). Selectors are sound.
- E2E not re-run live (no dev server up this session), but build + ListRow structure
  confirm the specs target real elements.

### Spec fit
Matches `specs/02_full_item_masters_crud.md` slice 2 exactly: scalar fields
(`issue_date`, `owner_person` reqd/`default:__user`, `assignee`, `notes`) with
People/Notes section breaks, `/items/:id` info-only detail, title→detail link.
`PROGRESS.md` and the spec As-built are reconciled. No new endpoints (REST only),
RBAC/reminders correctly still deferred. No `owner` reserved field used. Good.

### Findings (non-blocking)

1. **[Low] Invalid HTML nesting: `<a>` inside `<button>`** —
   `frontend/src/pages/TrackedItems.vue:40-45`. The title cell renders a
   `RouterLink` (`<a>`) inside the ListRow `<button>` (frappe-ui renders rows as
   buttons unless `getRowRoute` is set — `node_modules/frappe-ui/.../ListRow.vue:25`).
   Interactive-in-interactive is invalid HTML; it works today only because no
   `onRowClick` is wired, so the row button is inert. *Scenario:* if a future slice
   adds row selection/click, the nested anchor click will bubble and both handlers
   fire. *Fix (frappe-ui idiom):* pass `getRowRoute: (row) => \`/items/\${row.name}\``
   to the list options and drop the nested `RouterLink`, making the whole row the
   link. If only the title should be clickable, keep the anchor but add `@click.stop`.

2. **[Low] Detail page has no error/empty state** —
   `frontend/src/pages/TrackedItem.vue:30`. `v-if="item.doc"` renders a blank page if
   the doc fails to load (bad `:id`, deleted record, or — once RBAC lands —
   permission denied). *Scenario:* user hits `/items/bad-id` → white screen, no
   feedback. *Fix:* add a `v-else` "not found / no access" message (can defer to the
   create/edit slice, but worth a one-liner now).

### Notes
- `owner_person reqd:1` is not enforced on pre-existing Phase-1 rows (reqd only
  fires on save), so reading legacy items is fine; they'll require an owner on next
  edit. No action needed.
- `owner_person`/`assignee` surface User IDs (emails) on the detail page, but the
  doctype is System-Manager-only and RBAC is an explicit Non-Goal — not a leak in
  current scope. Re-check when portal/RBAC lands.

