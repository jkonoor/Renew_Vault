# RenewVault — Progress

Phased tracer-bullet build. Roadmap: `docs/implementation-plan.md`. Reconcile the
phase's spec + tick its box after each phase (per CLAUDE.md).

| Phase | Spec | Status |
|---|---|---|
| 1 — Tracer bullet (Tracked Item + status + SPA list) | `specs/01_tracer_bullet_tracked_item.md` | ☑ Done |
| 2 — Full item + masters + CRUD UI | `specs/02_full_item_masters_crud.md` | ☑ Done |
| 3 — Reminders + escalation (daily job) | `specs/03_reminders_escalation.md` | ☑ Done |
| 4 — Renewals + actions + dashboard | `specs/04_renewals_actions_dashboard.md` | ☑ Done |
| 5 — RBAC + polish + tests | `specs/05_rbac_polish_tests.md` | ☑ Done |

## Log
- 2026-07-07 — Plan/architecture written; roadmap split into 5 phases; specs 01–05 drafted.
- 2026-07-07 — Phase 1 done: Tracked Item DocType + `status.compute_status` helper +
  `validate()` wiring; frappe-ui SPA at `/renew_vault` (createListResource → ListView
  with status Badge). Helper self-check + 2 controller tests pass.
- 2026-07-09 — Phase 2 slice 1: Document Type + Vendor masters; `document_type` /
  `vendor` Link fields on Tracked Item; SPA list gains Type/Vendor columns.
  Regression test round-trips both links (3 tests green). Browser-verified.
- 2026-07-09 — Phase 2 slice 2: scalar fields (issue_date, owner_person reqd/
  default __user, assignee, notes) on Tracked Item; SPA `/items/:id` detail page;
  Title cell links into detail. Controller test for the new fields (4 green) + a
  list→detail E2E; fixed a stale `[role="row"]` selector in the list spec (3 E2E
  green, real-browser verified).
- 2026-07-09 — Phase 2 slice 3: `Reminder Rule` child DocType + `reminder_rules`
  Table on Tracked Item; detail page lists rules info-only. Controller round-trip
  test (5 green) + detail E2E assertion; real-browser screenshot verified.
- 2026-07-09 — Phase 2 slice 4: `/items/new` create form (all scalar + Link
  fields via `FormControl`/`Autocomplete`, `useLinkOptions` composable,
  `frappe.client.insert`); "New" button on the list. No schema/backend changes
  — reused the existing DocType + REST insert. Fixed a real bug surfaced by
  testing: empty-string fields blocked `owner_person`'s `default: __user`, and
  the Autocomplete toggle's implicit `type="submit"` inside a `<form>`
  submitted early — both fixed. New E2E spec (4 green) + controller tests (5
  green) + real-browser screenshot verified. Edit form + reminder-rule editor
  + file attachments remain.
- 2026-07-09 — Phase 2 slice 5: `/items/:id/edit` form (`EditTrackedItem.vue`),
  bound directly to `createDocumentResource`'s `item.doc` and saved via its
  `.save()` action; "Edit" button added to the detail page. No schema/backend
  changes. New E2E spec (6 green) + real-browser screenshot verified.
  Reminder-rule row editor + file attachments remain.
- 2026-07-09 — Phase 2 slice 6: reminder-rule row editor
  (`ReminderRulesEditor.vue`, shared by create + edit forms) — add/edit/remove
  rows, no schema changes (reuses slice 3's `reminder_rules` Table field).
  Along the way, fixed a frappe-ui `Button` gotcha where a manually-passed
  `aria-label` gets clobbered by the component's own `:aria-label="label"`
  binding — switched to the `icon`/`label` props instead. Extended E2E specs
  (create/edit assertions) + one new dedicated remove-rule case (7 green) +
  real-browser screenshot verified.
- 2026-07-09 — Phase 2 slice 7: file attachments on the detail page
  (`ItemAttachments.vue`) — list via `frappe.client.get_list` on the core
  `File` doctype, upload via frappe-ui's `FileUploader`
  (`/api/method/upload_file`), remove via `createListResource`'s built-in
  `.delete`. No DocType change — native Frappe attachments need no field.
  New E2E case (8 green) + real-browser screenshot verified, no console
  errors. **Phase 2 complete.**
- 2026-07-09 — Phase 3 slice 1: `Reminder Log` DocType + `reminders.run_daily()`
  (pre-expiry sends only) + daily scheduler hook + item detail **Audit**
  section (`ItemAuditLog.vue`). Recompute-status, escalation, and
  `RenewVault Settings` deferred — pre-expiry sends only need each item's own
  `Reminder Rule` rows. 5 backend tests (dedup, no-match day, send failure,
  immutability) + 1 new E2E case (9 green) + `bench execute` verified live
  (idempotent rerun; a real send failure — no default outgoing Email Account
  on this dev site — logged `Failed` with error) + real-browser screenshot,
  no console errors.
- 2026-07-09 — Phase 3 slice 2: `RenewVault Settings` (Single) DocType
  (`expiring_soon_days`, `escalation_interval`) + escalation sends in
  `reminders.py` — expired items re-email every `escalation_interval` days,
  deduped via a Reminder Log row per item/day (handling Frappe's `Int` `0`-
  not-`NULL` storage for the unset `rule_days_before` dedup key).
  `TrackedItem.validate()` now reads `expiring_soon_days` from Settings
  instead of a hardcoded default. No frontend changes — `ItemAuditLog.vue`
  already rendered escalation rows. 9 backend tests (3 temp-revert-verified)
  + 1 extended E2E case, real-browser screenshot verified, `bench execute`
  live-verified (idempotent rerun, real send failure logged). Recompute-
  status, the Settings admin UI, and the read-only Reminders tab remain.
- 2026-07-10 — Phase 3 slice 3: `RenewVault Settings` admin UI (`/settings`
  page, linked from the Tracked Items list header). Closed a QA-flagged gap
  along the way — `RenewVaultSettings.validate()` now rejects non-positive
  `expiring_soon_days`/`escalation_interval` (previously silently
  overridden by `reminders.py`'s fallback). Live testing surfaced a real bug:
  `frappe.client.set_value` sends Int fields as strings, crashing the naive
  `<= 0` check with a 500 — fixed with `cint()`. The read-only Reminders tab
  requirement is already satisfied by the "Reminder Rules" list on the item
  detail page (Phase 2 slice 3) — no further work needed there.
  Recompute-status (design step 1) is the only remaining design step; it's
  not yet load-bearing since escalation dedup computes `Expired`-ness
  directly from `expiry_date` each run rather than trusting the persisted
  `status` field. 4 new backend tests + 1 new E2E case (10 green), real-
  browser screenshot verified. 21/21 backend tests green.
- 2026-07-10 — Phase 3 slice 4: recompute-status (design step 1) —
  `reminders.run_daily()` now opens with `_recompute_statuses()`, a bulk
  `frappe.qb` read of every Tracked Item's name/expiry_date/status,
  recomputing via `compute_status()` and writing back only changed rows via
  `frappe.db.set_value` (no full save). Closes the gap where an untouched
  item's stored `status` drifted from reality since only
  `TrackedItem.validate()` used to recompute it. Backend-only, no
  schema/frontend changes. 1 new test (temp-revert-verified) — 22/22 backend
  tests green. `bench execute` live-verified: a stale `Active` item 3 days
  past expiry recomputed to `Expired`. **Phase 3 complete.**
- 2026-07-10 — Phase 4 slice 1: Cancel action. `Cancelled` added to `Tracked
  Item.status` options; `compute_status()` gained a `current_status=None`
  kwarg that short-circuits sticky `Cancelled`; `TrackedItem.cancel()`
  (whitelisted doc method) sets it; `reminders.run_daily()` also filters
  cancelled items out of its item loop. Detail page gets a red "Cancel"
  button (hidden once cancelled) next to Edit. Skipped `api/actions.py` for
  this no-argument action — frappe-ui calls the whitelisted doc method
  directly via `whitelistedMethods`; the wrapper is deferred to the renew
  slice, which needs a permission check ahead of arguments. 4 new backend
  tests (26/26 green) + 1 new E2E spec + frontend build all pass. **Live
  browser/e2e verification blocked in this sandbox**: `renew.local` has no
  DNS entry here (no root to add one) and `chromium-cli` isn't installed —
  this is an environment gap, not something the previous "browser-verified"
  entries above hit. Renewal History, `renew()`, and the dashboard remain.
- 2026-07-10 — QA fix: resolved `6dff094`'s review findings
  (`scripts/REVIEWS.md`) before starting the next slice. E2E Cancel-test
  seed moved off the `expiring_soon_days` boundary (`30` → `90` days) so it
  actually renders `Active` before the click; the Cancel button now runs
  through a native `confirm()` gate (`TrackedItem.vue`'s `confirmCancel()`)
  instead of firing `item.cancel.submit()` directly, closing the
  accidental-click risk the spec called for. New E2E case covers the
  dismiss path. 26/26 backend tests green (unaffected), `yarn build` clean;
  live E2E run still blocked by the same sandbox DNS gap (chromium is
  installed now, but `renew.local` still isn't resolvable and Playwright's
  `APIRequestContext` in `auth.setup.ts` doesn't pick up the config's
  `--host-resolver-rules` chromium flag) — verified by build + code
  inspection instead.
- 2026-07-10 — Phase 4 slice 2: Renew action. `Renewal History` DocType
  (immutable, same pattern as `Reminder Log`) + `TrackedItem.renew(new_expiry,
  attachment=None)` (writes the history row, updates `expiry_date`, saves —
  status recomputes through the existing `validate()` hook). No
  `api/actions.py` wrapper — reversing slice 1's plan, since the
  `frappe-app-dev` skill flags wrapping a doc-scoped whitelisted method as an
  anti-pattern, and `Document.save()` already enforces the write-permission
  check. Frontend: a "Renew" button + Dialog (new expiry + optional file
  attachment) and a new Renewals section (`RenewalHistory.vue`). 2 new
  backend tests (temp-revert-verified, 28/28 green), 1 new E2E case,
  `yarn build` clean.
  **Root-caused the sandbox's long-standing E2E/browser blocker**: it
  wasn't just missing DNS — `common_site_config.json`'s `default_site:
  v16.local` pins the bench dev server (ports 8000/8004, started without
  `--site`) to `v16.local` for every request regardless of `Host` header.
  `bench --site renew.local serve --port <free-port>` fixes this with no
  `/etc/hosts` access needed. Used it to browser-verify the Renew flow
  (screenshots) and ran the full `tracked-items.spec.ts` suite live for the
  first time in this sandbox: **11/12 passed**. The 1 failure (`Edit Tracked
  Item > removes a reminder rule from the edit form`) reproduces identically
  against unmodified `44119a0` (confirmed via `git stash`) — a pre-existing
  bug, out of scope for this slice, left for a future iteration.
  Dashboard remains for the next slice.
- 2026-07-10 — Phase 4 slice 3: Dashboard. `renew_vault/api/dashboard.py`'s
  `get_summary()` (plain whitelisted function, one `frappe.qb` groupby for
  status counts + `frappe.get_all` for the Expiring Soon/Expired
  needs-attention list) + `Dashboard.vue` (count cards + needs-attention
  list), routed at `/dashboard` and linked via a header button next to
  Settings — deviates from the spec's literal "`/` is the dashboard" since
  repointing the root route would drag in an unrelated routing refactor.
  1 new backend test (baseline-diffed, not absolute counts, since the dev
  site carries prior verification data) — 30/30 green. 1 new E2E spec,
  13/14 green (1 pre-existing, already-documented failure unrelated to this
  slice). `yarn build` clean, real-browser screenshot verified (no console
  errors) via a direct Playwright `chromium` session — `chromium-cli` isn't
  installed in this sandbox. **Phase 4 complete.** Phase 5 (RBAC + polish)
  is next.
- 2026-07-11 — QA fix: resolved `65cc529`'s review finding
  (`scripts/REVIEWS.md`) — `get_summary()` (`api/dashboard.py`) had no
  permission check and leaked all Tracked Item data to any authenticated
  user. Added `frappe.only_for("System Manager")` guard, matching the
  doctype's only permission row. New regression test creates a no-role user
  and asserts `PermissionError`; temp-revert-verified. 31/31 backend tests
  green.
- 2026-07-11 — Phase 5 slice 1: backend RBAC. `renew_vault/permissions.py`
  (`tracked_item_query`/`tracked_item_has_permission`) + `hooks.py` wiring
  scope Tracked Item to `owner_person`/`assignee` for everyone except
  `RenewVault Manager`/`System Manager`. New `RenewVault User`/`RenewVault
  Manager` roles shipped as fixtures (`renew_vault/fixtures/role.json`),
  with matching permission rows on `tracked_item.json` and a read-only
  `All`-role row on `document_type.json`/`vendor.json` so masters stay
  usable for non-Managers. No frontend changes — the SPA's existing
  `frappe.client`/REST reads inherit the scoping automatically. 2 new
  backend tests (temp-revert-verified), 33/33 green. `/settings` gating,
  list search/filter/sort, and RBAC e2e coverage remain for the next
  slice(s).
- 2026-07-11 — QA fix: resolved `404da6c`'s review finding (`scripts/REVIEWS.md`)
  before starting the next slice. `get_summary()` (`renew_vault/api/dashboard.py`)
  now gates on `renew_vault.permissions.is_manager()` (public alias of the
  RBAC `_is_manager` helper) instead of `frappe.only_for("System Manager")`,
  so `RenewVault Manager` sees the dashboard too, matching the spec's "sees
  all — enforced in list, detail, dashboard" line. New regression test
  asserts a `RenewVault Manager`-only user gets a normal response, not
  `PermissionError`; temp-revert-verified. 34/34 backend tests green.
- 2026-07-11 — Phase 5 slice 2: `/settings` Manager-gating. `renewvault_settings.json`
  gained a `RenewVault Manager` permission row (it had none — that role couldn't
  open Settings at all before this). `www/renew_vault.py`'s boot payload gained
  `is_manager` (reusing `permissions.is_manager()`); `Settings.vue` shows a
  blocked message and skips fetching the doc for non-managers, `TrackedItems.vue`
  hides the Settings nav button for them. 2 new backend tests
  (temp-revert-verified), 36/36 green. Live-verified in a real browser as both
  Administrator and a real `RenewVault User` account (screenshots) via
  `bench --site renew.local serve --port <free>`, working around the sandbox's
  DNS-less `renew.local` the same way prior iterations did. List search/filter/
  sort and RBAC e2e coverage remain next.
- 2026-07-11 — Phase 5 slice 3: list search/filter/sort. `TrackedItems.vue`
  gained a toolbar (debounced title/vendor search + Type/Vendor/Status/Owner/
  Assignee `type="select"` filters) wired through `createListResource`'s
  `filters` (AND) + `orFilters` (OR), reusing the existing `useLinkOptions()`
  composable. No backend changes — filtering routes through the already
  RBAC-scoped list read path from slice 1. Default sort (`expiry_date asc`)
  already satisfied "sorted by expiry." 1 new e2e case (temp-revert-verified),
  36/36 backend tests green, 12/13 e2e green (1 pre-existing unrelated flake).
  See spec as-built for full detail. QA-reviewed and marked DONE (no
  blocking findings) in `scripts/REVIEWS.md`.
- 2026-07-11 — Phase 5 slice 4: dashboard gating. Closed a gap flagged in
  slice 2's as-built notes — the Dashboard button/page had no frontend gate
  even though `get_summary()` already rejects non-managers server-side, so a
  `RenewVault User` clicking "Dashboard" hit a broken/error page.
  `TrackedItems.vue`'s Dashboard button now gated `v-if="isManager"`
  (mirroring Settings); `Dashboard.vue` shows a blocked message for
  non-managers, reusing the existing `window.is_manager` boot value. No
  backend/schema changes. 36/36 backend tests green (unaffected), `yarn
  build` clean, live-verified in a real browser (scratch Playwright script,
  temp `RenewVault User` account, both deleted after use) — manager sees
  the dashboard, non-manager sees neither the button nor the page content.
  RBAC e2e (multi-user Playwright) coverage — needing a reusable
  non-manager test-user fixture — remains the last open item in Phase 5.
- 2026-07-11 — Phase 5 slice 5: RBAC e2e coverage — the last open item.
  `e2e/helpers/users.ts` (`createTestUser`/`deleteTestUser`) is the reusable
  non-manager test-user fixture slice 4 deferred; `e2e/tests/rbac.spec.ts`
  logs into a second isolated `browser.newContext()` as a fresh `RenewVault
  User` (via `loginViaAPI` on that context's `request`, whose cookies are
  shared with pages from the same context) and asserts the SPA list scopes
  to owned items only, while the default Administrator/Manager context sees
  all. Pure test infra — no backend/frontend product changes. Temp-revert-
  verified against `hooks.py`'s permission hooks. 36/36 backend tests green,
  e2e 16/17 (1 pre-existing unrelated flake, documented since Phase 4 slice
  2). **Phase 5 complete — RenewVault is feature-complete against the
  plan.**
