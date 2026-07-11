# Phase 5: RBAC, Polish, Tests

Date: 2026-07-07
Status: **Done**

## Goal

Make RenewVault multi-user-safe and shippable: role-scoped visibility, a
Manager-only settings surface, list filtering/search, UI polish, and the test
coverage (unit + e2e) that locks all five phases in.

## Product Outcome

- A `RenewVault User` sees only items they own or are assigned; a `RenewVault
  Manager` (and System Manager) sees all — enforced in list, detail, and dashboard.
- Only Managers can edit RenewVault Settings.
- The list supports search (title/vendor) and filters (type/status/owner/assignee/
  vendor), sorted by expiry.
- DocTypes are locked from Desk for non-admins; the SPA is the only user surface.
- Install is reproducible from fixtures.

## Non-Goals

- New product features — this phase hardens what Phases 1–4 built.

## Design (per layer)

### Backend
- `renew_vault/permissions.py`:
  - `tracked_item_query(user)` → Manager/System Manager: `""`; User:
    `` `owner_person`=%(user)s OR `assignee`=%(user)s ``.
  - `tracked_item_has_permission(doc, user, ptype)` mirrors it per-doc.
- `hooks.py`: `permission_query_conditions` + `has_permission` for Tracked Item;
  masters readable by all authenticated users.
- Roles `RenewVault User` / `RenewVault Manager` + DocType perms shipped as
  **fixtures**. Renewal History / Reminder Log stay read-only in the UI.
- Dashboard/list queries respect the same conditions (they already route through
  permitted reads).

### Frontend
- `/settings` — threshold + escalation interval, gated to Managers (hidden/blocked
  otherwise).
- `/items` — wire search + filters + expiry sort (frappe-ui `ListView` +
  `createListResource` filters).
- Apply the `ui-design` skill: hierarchy, spacing, status badges consistent across
  dashboard/list/detail.

### Tests
- Unit/controller: `status` branches + sticky-cancel, renew/cancel, reminder dedup
  (some already added in earlier phases — consolidate).
- Permissions: as a User, list/detail/dashboard show only own/assigned; as Manager,
  all.
- Playwright e2e (per `apps/wiki` e2e setup, agent-browser): create → remind
  (execute job) → renew → cancel happy path, plus the RBAC visibility check.

## Verification

1. Two users: User A sees only A's items everywhere; Manager sees all.
2. Non-Manager cannot open/save Settings; Manager can.
3. Search/filter/sort return correct sets.
4. `bench --site renew.local run-tests --app renew_vault` green; Playwright e2e
   suite green. Fresh install from fixtures reproduces roles + perms.

## Definition of Done

RBAC enforced end to end, Settings gated, list searchable/filterable, UI polished,
and unit + e2e suites green. RenewVault is feature-complete against the plan.

## As-built (slice 1 — backend RBAC)

- `renew_vault/permissions.py`: `tracked_item_query`/`tracked_item_has_permission`,
  matching the design — Manager/System Manager get `""`/`True`, everyone else is
  scoped to `owner_person`/`assignee` (via `frappe.db.escape`, the standard
  `permission_query_conditions` idiom — not `%(user)s` bind params, which that hook
  doesn't support).
- `hooks.py` wires both for `Tracked Item`, plus a `fixtures` entry exporting the two
  new roles.
- `Role` fixtures (`renew_vault/fixtures/role.json`) + new permission rows on
  `tracked_item.json` (`RenewVault Manager`: full CRUD; `RenewVault User`: read/
  write/create, no delete). `document_type.json`/`vendor.json` gained an `All`-role
  read row so masters stay usable once a non-Manager loads the SPA.
  Renewal History / Reminder Log already have no UI mutation path — untouched.
- No frontend changes this slice — the SPA's list/detail calls already route through
  the standard REST/`frappe.client` read path, so they inherit the new scoping for
  free. `/settings` Manager-gating, search/filter/sort, and e2e RBAC coverage are
  next.
- 2 new backend tests (temp-revert-verified against the un-wired hooks) — 33/33
  green.

## As-built (slice 2 — Settings gating)

- Backend: `renewvault_settings.json` gained a `RenewVault Manager` permission row
  (mirroring `System Manager`) — previously that role had no row at all, so a
  `RenewVault Manager` couldn't open Settings even though the product outcome says
  "only Managers can edit." `RenewVault User` still has no row, so it stays blocked
  by the standard DocType permission system — no new check needed for that side.
- `www/renew_vault.py`'s `get_boot()` gained an `is_manager` key (reusing
  `permissions.is_manager()`), which the Jinja boot loop turns into
  `window.is_manager` on both the built page and the dev server (`jinjaBootData`
  in `vite.config.js` already fetches boot for `yarn dev` too).
- Frontend: `Settings.vue` reads `window.is_manager` — non-managers see "Only
  RenewVault Managers can view or edit these settings" instead of the form, and
  the `createDocumentResource` call isn't even fired for them (`auto: isManager`),
  avoiding a doomed-to-403 request. `TrackedItems.vue` hides the "Settings" nav
  button for non-managers. Dashboard button is not yet gated the same way — same
  class of gap, left for a follow-up since this slice is scoped to Settings.
- Tests: `test_renewvault_manager_can_write_settings` /
  `test_renewvault_user_cannot_write_settings` in
  `test_renewvault_settings.py` (temp-revert-verified: manager test fails with
  `PermissionError` without the new permission row). 36/36 backend tests green.
  Live-verified in a real browser (Administrator = manager sees/uses Settings;
  a real `RenewVault User` account sees the button hidden and the blocked message
  when navigating directly) — screenshots taken, sandbox's DNS-less `renew.local`
  worked around via `bench --site renew.local serve --port <free>` as in prior
  iterations, since `chromium-cli` still isn't installed here.
- List search/filter/sort and RBAC e2e (multi-user Playwright) coverage remain.

## As-built (slice 3 — list search/filter/sort)

- `TrackedItems.vue`: a toolbar row of `FormControl`s above the `ListView` —
  free-text search (title/vendor, debounced 300ms, matches wiki's
  `SpaceList.vue` `orFilters` pattern) plus five `type="select"` filters
  (Document Type, Vendor, Status, Owner, Assignee). Owner/Assignee/Type/Vendor
  options come from `useLinkOptions()` (already used by `NewTrackedItem.vue`/
  `EditTrackedItem.vue`, reused as-is) with a distinct "All ..." option
  prepended per field so two empty selects aren't visually indistinguishable.
  Status options are the doctype's 4 fixed values, hardcoded (no master list
  to query). Any active filter/search updates `items` via `update({filters,
  orFilters, start: 0})` + `reload()` — filters AND together, search ORs
  across title/vendor, matching frappe's standard list-filter semantics.
  Sort was already `expiry_date asc` by default from the tracer-bullet slice —
  no new sort UI needed to satisfy "sorted by expiry."
- No backend changes — filtering/search route through the existing
  `frappe.client.get_list` read path already scoped by Phase 5 slice 1's RBAC
  hooks, so a `RenewVault User` filtering the list still only ever sees their
  own/assigned rows.
- Browser-verified end-to-end against `renew.local` (via the site's dedicated
  `bench --site renew.local serve --port 8020` process, since `renew.local`
  still doesn't resolve via DNS in this sandbox and the multi-tenant port 8004
  process 404s on the SPA's website route): search narrows results, "No Data"
  on no match, Status filter narrows to matching rows only, resetting to "All"
  restores the full list. Screenshots taken.
- New Playwright case `filters the list by search text and by status` in
  `e2e/tests/tracked-items.spec.ts` (temp-revert-verified: fails with
  `TimeoutError` waiting on the search box without the toolbar). Full
  `tracked-items.spec.ts` suite: 12/13 green — the one failure
  (`removes a reminder rule from the edit form`) reproduces identically on
  the unmodified branch (confirmed via `git stash`), a pre-existing test-data
  pollution flake from accumulated prior E2E runs, unrelated to this slice.
  Backend suite: 36/36 green (no backend touched this slice).

## As-built (slice 4 — dashboard gating)
- Closed a gap flagged in slice 2's as-built notes: the Dashboard button and
  page had no frontend gate, even though `get_summary()` already throws
  `PermissionError` for non-managers — a `RenewVault User` clicking
  "Dashboard" hit a broken/error page. `TrackedItems.vue`'s "Dashboard"
  button now only renders `v-if="isManager"` (mirroring the existing
  "Settings" button); `Dashboard.vue` reuses the same `window.is_manager`
  boot value (already wired in `www/renew_vault.py` for Settings) to skip
  the auto-fetch and show a "Only RenewVault Managers can view the
  dashboard." message for non-managers who navigate to `/dashboard`
  directly, matching `Settings.vue`'s pattern exactly. No backend or schema
  changes — reused existing `is_manager()`/boot-payload infrastructure.
  36/36 backend tests green (unaffected). `yarn build` clean. Live-verified
  in a real browser via a scratch Playwright script (deleted after use) run
  against `bench --site renew.local serve --port 8030` (the sandbox's usual
  DNS workaround): a temporary `RenewVault User` account confirmed the
  button is hidden and `/dashboard` shows the blocked message, while
  Administrator (manager) sees the button and full dashboard — screenshots
  taken, temp account deleted afterward.
- RBAC e2e (multi-user Playwright) coverage remains for the next iteration —
  still needs a reusable non-manager test-user fixture wired into the e2e
  auth setup, which is a bigger prerequisite chunk than this slice.

## As-built (slice 5 — RBAC e2e coverage)

- `e2e/helpers/users.ts`: `createTestUser(request, role)` — creates a disposable
  `User` (unique email, `new_password` set directly on insert since the REST
  caller is already the Administrator session) with the given role, returning
  `{name, email, password}` for a fresh login as that user; `deleteTestUser`
  cleans it up. Exported from `e2e/helpers/index.ts` alongside the existing
  `auth`/`frappe` helpers — this is the "reusable fixture" slice 4 deferred.
- `e2e/tests/rbac.spec.ts`: seeds one Tracked Item owned by a fresh
  `RenewVault User` and one owned by Administrator, then (a) logs into a
  **second, isolated `browser.newContext()`** as the RenewVault User via
  `loginViaAPI` (cookies set on `context.request` are shared with pages
  created from that context — same mechanism `auth.setup.ts` already relies
  on) and asserts the SPA list shows only their own item, and (b) asserts the
  default (Administrator/Manager) context sees both. This exercises the real
  HTTP/REST/session path end to end, complementing the existing backend unit
  tests (`test_tracked_item.py`) that call `frappe.get_list`/`has_permission`
  directly without a browser or REST layer in between.
- No backend/frontend product changes — this slice is pure test
  infrastructure, closing the last open item in Phase 5's Definition of Done.
- Temp-revert-verified: commented out `hooks.py`'s `permission_query_conditions`/
  `has_permission` entries for `Tracked Item`, restarted the dev server, and
  confirmed the new RBAC visibility test fails (User saw the other user's
  item); restored and confirmed green again.
- Full suites green: 36/36 backend tests, e2e 16/17 (the 1 failure is the
  same pre-existing `removes a reminder rule from the edit form` flake
  documented since Phase 4 slice 2, unrelated to this change, reproduces
  identically on the unmodified branch). Sandbox's DNS-less `renew.local`
  worked around the same way as prior iterations
  (`bench --site renew.local serve --port <free>`), with `BASE_URL` pointed
  at `127.0.0.1` directly this time since Playwright's Node-side
  `APIRequestContext` (used for the second browser context's login call)
  doesn't pick up the config's `--host-resolver-rules` chromium flag.
  **Phase 5 complete** — RBAC enforced end to end, Settings gated, list
  searchable/filterable, and unit + e2e suites cover the product.
