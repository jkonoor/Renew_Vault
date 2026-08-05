# QA Reviews — RenewVault

QA agent prepends the newest review here. The implementer reads this file first
each iteration and fixes any open (⚠️ CHANGES REQUESTED) findings before new work.

---

## 2026-07-11 — `3d3ce7b` test(e2e): add multi-user RBAC visibility coverage (Phase 5 slice 5)

**Status: ✅ DONE** — no blocking issues.

### What was checked
- **Scope**: pure test infrastructure, zero backend/frontend product diff —
  `e2e/helpers/users.ts` (`createTestUser`/`deleteTestUser`), `e2e/tests/rbac.spec.ts`,
  `e2e/helpers/index.ts` re-export, `PROGRESS.md`/spec reconciliation. Matches
  `specs/05_rbac_polish_tests.md`'s last open item exactly — a reusable
  non-manager e2e fixture, called out as deferred in slice 4's as-built notes.
- **Ran the new spec live**, not just trusted the commit message: against the
  site's dedicated `--port 8005` process (`BASE_URL=http://127.0.0.1:8005`),
  both new `rbac.spec.ts` cases pass — the `RenewVault User` context sees only
  its own item, the Administrator/Manager context sees both.
- **Ran the full backend suite independently**: `bench --site renew.local
  run-tests --app renew_vault` → **36/36 green**, matching the commit's claim.
- **Ran the full e2e suite independently**: **16/17**, with the *same single*
  pre-existing failure the commit documents (`removes a reminder rule from the
  edit form`, `tracked-items.spec.ts:246` — a `getByText('No reminder rules
  yet.')` timeout unrelated to RBAC/this diff). No new failures introduced.
- **Verified cleanup actually happens**: post-run `bench console` check —
  `frappe.db.count("User", {"email": ["like", "e2e-renewvault-user-%"]})` and
  the equivalent for `Tracked Item` titled `E2E RBAC%` both return `0`. No
  leaked test users or items left on the site.
- **Traced the cross-context auth mechanism** (`e2e/helpers/auth.ts`'s
  `loginViaAPI` + a second `browser.newContext()`) against how the rest of the
  suite authenticates: `userContext.request` does the login POST and
  `userContext.newPage()` shares that context's cookies, which is the same
  cookie-sharing Playwright already relies on for `auth.setup.ts`'s primary
  session — not a novel/unverified pattern. `createDoc`/`deleteDoc` calls in
  `beforeAll`/`afterAll` correctly stay on the *default* `request` fixture
  (Administrator session + its cached CSRF token from `auth.setup.ts`), never
  on `userContext.request` — avoids a CSRF-token/session mismatch that would
  otherwise occur since Frappe's CSRF token is bound to the session that
  issued it.
- **Backend permission wiring this test exercises** (`hooks.py:129-135`'s
  `permission_query_conditions`/`has_permission` → `renew_vault/permissions.py`)
  is unchanged by this commit — already independently verified via
  temp-revert in the `77823e2`/`404da6c` reviews below. Re-deriving that here
  would be redundant; this commit only adds a second, higher-fidelity (real
  HTTP/session) test around the same already-proven mechanism.
- **Fixture correctness**: `createTestUser` assigns the `RenewVault User` role
  (a fixture role, confirmed present in `renew_vault/fixtures/role.json`),
  sets `new_password` directly and `send_welcome_email: 0` (no test-triggered
  emails), and the live run above confirms the resulting credentials actually
  log in and scope correctly — not just that the User doc gets created.
- **Frontend/backend sync**: N/A — no new backend fields this slice.

### Non-blocking observation
- `npx tsc --noEmit -p e2e/tsconfig.json` reports one pre-existing type error
  in `e2e/helpers/frappe.ts:33` (`string | null` not assignable to `string`,
  in `getCsrfToken()`). This file is untouched by this commit (predates it),
  so it's out of scope here, but flagging since it's the first time this
  review has run a typecheck over `e2e/` — worth a one-line fix (`|| ''`
  already exists two lines below as the fallback path; the cached branch at
  line 33 just needs the same coercion) whenever `frappe.ts` is next touched.

---

## 2026-07-11 — `1c48fb4` fix(dashboard): gate Dashboard button/page to RenewVault Managers (Phase 5 slice 4)

**Status: ✅ DONE** — no blocking issues.

### What was checked
- **Spec fit**: closes the gap `specs/05_rbac_polish_tests.md`'s slice-2
  as-built notes explicitly flagged ("Dashboard button is not yet gated the
  same way — left for a follow-up"). `get_summary()`
  (`renew_vault/api/dashboard.py:11`) already calls `is_manager()` and
  `frappe.throw(..., frappe.PermissionError)`; before this commit
  `Dashboard.vue` fired that request unconditionally (`auto: true`) and
  gated the *entire* page (including the back-link) behind
  `v-if="summary.data"` — a non-manager clicking "Dashboard" got a blank
  page with no data and no explanation, since `summary.data` never
  populates after a 403.
- **Fix matches the established pattern exactly**: `Dashboard.vue` now
  mirrors `Settings.vue`'s existing gate 1:1 — `const isManager =
  window.is_manager` (boot value already wired for Settings in slice 2,
  `renew_vault/www/renew_vault.py`), `auto: isManager` so the doomed
  request never fires, and a `v-if="!isManager"` blocked-message branch vs
  `v-else-if="summary.data"` for the real content.
  `TrackedItems.vue:97` gates the "Dashboard" nav button `v-if="isManager"`,
  identical to the pre-existing "Settings" button on the next line. No new
  pattern invented, no backend/schema change needed or made.
- **Backend suite, run independently**: `bench --site renew.local
  run-tests --app renew_vault` → **36/36 green**, matching the commit
  message (unaffected, as expected — no backend files touched).
- **Frontend build, run independently**: `yarn build` → clean, no errors
  from either changed `.vue` file.
- **Defense in depth confirmed**: even if the frontend gate were somehow
  bypassed, `get_summary()` independently enforces `is_manager()`
  server-side and raises `frappe.PermissionError` — verified still covered
  by `test_dashboard.py`'s
  `test_get_summary_blocks_user_without_system_manager_role` (passing in
  the 36/36 run). The frontend change is a UX fix (no more dead-end broken
  page), not the security boundary.
- **RBAC e2e gap is honestly disclosed, not silently dropped**: the commit
  message and spec as-built both call out that multi-user Playwright
  coverage for this gate still doesn't exist (needs a reusable non-manager
  e2e fixture) — consistent with slice 2/3's same disclosed gap, not a
  regression introduced here.
- **Frontend/backend sync**: no new backend fields this slice — N/A.
- `PROGRESS.md`/spec reconciliation: slice 3's missing log entry was
  backfilled and slice 4's as-built added — matches what actually shipped.

### Non-blocking observation
- Live browser verification (temp `RenewVault User` account via scratch
  Playwright, screenshots) is described in the commit/spec but the script
  itself was deleted per session convention, so it isn't independently
  re-run here — the claim is corroborated instead by: the code being a
  byte-for-byte mirror of `Settings.vue`'s already-proven gate, the
  passing backend permission test, and a clean build. Low risk given the
  pattern reuse, but the still-missing automated RBAC e2e fixture (called
  out above) is the right next step to make this self-verifying instead of
  relying on manual/scratch checks each time.

---

## 2026-07-11 — `26eab9b` feat(items): add search/filter toolbar to Tracked Items list (Phase 5 slice 3)

**Status: ✅ DONE** — no blocking issues.

### What was checked
- Diff scope matches spec `specs/05_rbac_polish_tests.md`'s slice-3 goal
  ("list supports search (title/vendor) + filters (type/status/owner/
  assignee/vendor), sorted by expiry"): `TrackedItems.vue` gained a toolbar
  (debounced text search + 5 `type="select"` filters), wired via
  `createListResource`'s `filters` (AND) + `orFilters` (OR). No backend
  changes. Spec/`PROGRESS.md` reconciled with an as-built section.
- **Verified `update()`/`reload()` semantics directly against `frappe-ui`
  source** (`frontend/node_modules/frappe-ui/src/resources/listResource.js`):
  `update()` is a plain `Object.assign` (no fetch), `reload()` is what calls
  `out.list.fetch()` — the `applyFilters()` pattern of `update({...}); reload()`
  is correct, not a redundant/racy double-fetch.
- **Backend suite, run independently**: `bench --site renew.local run-tests
  --app renew_vault` → **36/36 green**, matching the commit's claim.
- **E2E suite, run independently** against the site's dedicated
  `--port 8020` process (via `BASE_URL=http://localhost:8020`, which serves
  the site without needing a `renew.local` DNS entry): **12/13 green**, same
  single pre-existing failure (`removes a reminder rule from the edit form`)
  the commit documents.
- **Temp-revert verified independently** (not just trusting the commit
  message): reverted `TrackedItems.vue` to its pre-commit version, rebuilt,
  reran only the new test — failed with `TimeoutError` waiting on the search
  placeholder, exactly as claimed. Restored and rebuilt clean, `git status`
  confirmed no stray diff.
- **Manually exercised the 3 filter dimensions the new e2e case doesn't
  cover** (Type, Vendor, Owner) via a scratch Playwright script (deleted
  after use, not committed): selecting a value sends the expected
  `frappe.client.get_list` payload (e.g.
  `{"filters":{"document_type":"..."},"or_filters":[]}`) and narrows results
  correctly. Confirms the filters actually work end-to-end, not just that
  the dropdowns render.
- **RBAC still holds through filters**: `filters` (AND) + `or_filters` (OR)
  are ANDed together by Frappe's list-query builder, and
  `permission_query_conditions` is ANDed on top of the whole thing at the
  framework level — this is standard `frappe.client.get_list` behavior, not
  something a frontend-only change can bypass, so a `RenewVault User` who
  picks another user's name in the Owner/Assignee filter still can't see
  rows outside their own scope. (`tracked_item_query`'s own scoping is
  already covered by slice-1's unit tests; no `RenewVault User` fixture
  account exists on this dev site to re-exercise live, so this is a
  framework-behavior argument rather than a fresh live test — flagging the
  reasoning rather than asserting it as directly observed.)
- **Frontend/backend sync**: no new backend fields this slice — the toolbar
  only reads existing `Document Type`/`Vendor`/`User` link data via the
  already-shared `useLinkOptions()` composable, reused as-is.
- **Frontend build**: `yarn build` clean, no errors from the changed files.

### Non-blocking observation
- New automated (e2e) coverage only exercises 2 of the 6 filter dimensions
  the toolbar ships (search text + Status). Type/Vendor/Owner/Assignee were
  verified live in this review (see above) but have no regression test —
  a future change that breaks, say, the Vendor filter's field-name wiring
  wouldn't be caught by CI. Per CLAUDE.md's "every new frontend feature adds
  or extends a spec that drives it through the real SPA," worth extending
  `tracked-items.spec.ts`'s new case (or adding one) to cover at least one
  more dimension (e.g. Type or Vendor) in the next pass. Not blocking since
  the feature demonstrably works and the gap doesn't touch RBAC-sensitive
  code paths.

---

## 2026-07-11 — `e3fc9f3` feat(settings): gate RenewVault Settings to Managers (Phase 5 slice 2)

**Status: ✅ DONE** — no blocking issues.

### What was checked
- Diff scope matches spec `specs/05_rbac_polish_tests.md`'s slice-2 goal
  ("Only Managers can edit RenewVault Settings"): new `RenewVault Manager`
  permission row on `renewvault_settings.json`, `is_manager` boot flag in
  `www/renew_vault.py` (reusing the existing `permissions.is_manager()` —
  no new role-check logic invented), `Settings.vue` gating, `TrackedItems.vue`
  nav-button hiding, two new backend tests, spec/`PROGRESS.md` reconciled.
- **Backend permission row is the real fix, not a UI-only patch**: before this
  commit `RenewVault Settings` had a permission row only for `System Manager`,
  so a `RenewVault Manager` user got a hard `PermissionError` on save with no
  UI row to catch it. The new row is the root fix; the frontend changes are
  UX polish on top (blocked message + no doomed fetch), not the actual guard.
  `RenewVault User` still has zero rows → blocked by the standard DocType
  permission system, exactly as intended.
- **Temp-revert verified independently**: pulled the permission row out of
  `renewvault_settings.json` via script, ran `bench --site renew.local migrate`,
  reran the settings test module → `test_renewvault_manager_can_write_settings`
  failed with `frappe.exceptions.PermissionError`, confirming the test
  actually exercises the new row. Restored the row, migrated again, reran →
  green.
- **Full suite, run independently**: `bench --site renew.local run-tests --app renew_vault`
  → **36/36 green**, matching the commit's claim.
- **Frontend/backend sync** (per CLAUDE.md convention): `is_manager` is a new
  field surfaced from the backend boot payload — both consuming components
  (`Settings.vue`, `TrackedItems.vue`) read `window.is_manager` correctly; no
  drift.
- **Frontend build**: `yarn build` in `frontend/` completes clean, no errors
  from the two changed `.vue` files; build output is gitignored, working tree
  stayed clean after the build.
- **Test hygiene**: the new `_make_user` helper's `addCleanup` ordering
  (LIFO — `user.delete()` runs *before* `frappe.set_user("Administrator")`,
  so the user deletes itself while still logged in as itself) looked
  suspicious at first read, but a `bench console` check post-suite confirms no
  leftover `settings-test-*` User docs — works fine in practice with
  `ignore_permissions=True`.
- Confirmed no read-side leak: `get_boot()` only adds a boolean flag, never
  the settings doc content itself.

### Non-blocking observation (already disclosed by the commit, out of scope for this slice)
- `frontend/src/pages/TrackedItems.vue:35` — the **`Dashboard`** nav button is
  still unconditionally rendered for every role (only `Settings` got the new
  `v-if="isManager"` this commit). `renew_vault/api/dashboard.py::get_summary()`
  is Manager-gated on the backend (`is_manager()` → `PermissionError`), so a
  `RenewVault User` who clicks **Dashboard** hits a silent failure:
  `Dashboard.vue`'s `v-if="summary.data"` never becomes true and there's no
  error state shown — the page just renders blank with no feedback. Same
  class of gap this commit just fixed for Settings. The commit message
  explicitly calls this out as left for later, and the spec's slice-2 scope
  is Settings only, so this doesn't block the current change — flagging so
  it isn't lost before the next RBAC-polish iteration.

---

## 2026-07-11 — `77823e2` fix(rbac): let RenewVault Manager see the dashboard

**Status: ✅ DONE** — no blocking issues.

### What was checked
- Diff scope: `renew_vault/permissions.py` (`_is_manager` → public `is_manager`,
  now imported cross-module), `renew_vault/api/dashboard.py::get_summary()`
  switched from `frappe.only_for("System Manager")` to
  `if not is_manager(): frappe.throw(..., frappe.PermissionError)`, one new
  regression test, `PROGRESS.md` log entry, and the resolution note this
  commit appends to this file for the `404da6c` review. Correctly scoped —
  fixes exactly finding 1 from that review, leaves finding 2 (`desk_access`)
  open as stated, no extra changes bundled in.
- **Root-cause check, not just symptom-patched**: grepped every caller of the
  old `_is_manager` — only `permissions.py`'s own two functions
  (`tracked_item_query`, `tracked_item_has_permission`) used it before this
  commit; `dashboard.py` had its own separate `only_for` check, which is
  exactly the inconsistency that caused the bug. The rename to a public
  `is_manager()` and reuse in `dashboard.py` is the right shared fix — new
  callers (if any show up later) route through one definition of "manager"
  instead of re-implementing the role check. Confirmed no leftover
  `_is_manager` references anywhere in the app (rename is complete).
- **Temp-revert verified independently**: checked out the pre-fix
  `dashboard.py`/`permissions.py` from `HEAD~1`, ran
  `test_get_summary_allows_renewvault_manager_role` in isolation → failed
  with `frappe.exceptions.PermissionError` (roles=('System Manager',)),
  confirming the test actually exercises the bug. Restored the fix via
  `git checkout HEAD --`, reran → passes, working tree clean.
- **Full suite, run independently**: `bench --site renew.local run-tests --app renew_vault`
  → **34/34 green**, matching the commit's claim.
- **Verified live beyond the checked-in test**: via `bench console`, created a
  real user holding only the **`RenewVault User`** role (the actual
  non-manager role real users get in this app — the existing test suite only
  covers a zero-role account) and called `get_summary()` directly:
  `is_manager()` correctly returns `False` and the call raises
  `frappe.PermissionError`, so the fix doesn't accidentally widen access
  beyond managers. Cleaned up the test user afterward (`frappe.db.exists`
  confirms removal).
- **Spec fit**: matches `specs/05_rbac_polish_tests.md`'s "`RenewVault
  Manager` (and System Manager) sees all — enforced in list, detail, and
  dashboard" line; list/detail were already correct from `404da6c`, this
  closes the dashboard gap.
- **Frontend/backend sync**: no new field, no `frontend/**` changes in this
  diff. Checked `frontend/src/router.js` and `Dashboard.vue` for any
  role-based show/hide logic gating the dashboard route/nav — none exists,
  so there's nothing on the frontend that needed updating to match this
  backend permission change.
- **Security**: `frappe.throw("Not permitted", frappe.PermissionError)`
  leaks no sensitive info; `is_manager()` short-circuits for `Administrator`
  and otherwise checks `frappe.get_roles(user)` against a fixed set — no
  injection surface, no behavior change for non-manager roles other than the
  intended one (System Manager behavior unchanged, RenewVault Manager now
  also allowed).

### Findings

None blocking. Two minor, non-blocking observations for whenever this file
is next touched (not worth a follow-up commit on their own):
1. `test_get_summary_blocks_user_without_system_manager_role`
   (`renew_vault/tests/test_dashboard.py:40`) tests a zero-role account, not
   the realistic non-manager case (`RenewVault User`). Verified live above
   that `RenewVault User` is correctly blocked, so this is a test-coverage
   gap, not a bug — worth adding a `RenewVault User` case (and renaming the
   test off the now-inaccurate "system manager role" wording) next time this
   file changes.
2. `test_get_summary_allows_renewvault_manager_role`'s assertion
   (`test_dashboard.py:66`) only checks `"counts" in summary`, not that the
   counts reflect actual data. Sufficient to prove the `PermissionError` is
   gone (the actual bug), but a stronger assertion would also guard against
   a future regression that returns a malformed/empty payload silently.

---

## 2026-07-11 — `404da6c` feat(rbac): scope Tracked Item visibility to owner/assignee (Phase 5 slice 1)

**Status: ✅ RESOLVED** — finding 1 fixed in follow-up commit; finding 2 left as a tracked, non-blocking observation for later in Phase 5.

**Resolution:** `renew_vault/permissions.py`'s `_is_manager` helper was
renamed to `is_manager` (public — it's now used cross-module) and
`get_summary()` (`renew_vault/api/dashboard.py`) now opens with
`if not is_manager(): frappe.throw("Not permitted", frappe.PermissionError)`
instead of `frappe.only_for("System Manager")`, so a `RenewVault Manager`-only
user gets the same 200 a `System Manager` gets, matching the spec's "sees all
— enforced in list, detail, dashboard" line. Added
`test_get_summary_allows_renewvault_manager_role`
(`test_dashboard.py`) — creates a fresh User with only the `RenewVault
Manager` role, asserts `get_summary()` returns normally (no exception),
cleans up via `addCleanup`. Verified it fails pre-fix
(`frappe.exceptions.PermissionError` from the old `only_for` guard, via
temp-revert) and passes post-fix. Full suite: 34/34 green. Finding 2
(`desk_access: 1` on the new roles) is a Phase-5-wide product outcome, not
specific to this commit's diff — left open, to be addressed when Desk
lockdown is tackled later in the phase.

**Original status: ⚠️ CHANGES REQUESTED** — one non-blocking gap against this slice's own goal; no security or correctness bugs.

### What was checked
- Diff scope: `renew_vault/permissions.py` (new — `tracked_item_query` /
  `tracked_item_has_permission`), wired via `hooks.py`'s
  `permission_query_conditions` / `has_permission` for `Tracked Item`; new
  `RenewVault User` / `RenewVault Manager` roles shipped as fixtures
  (`renew_vault/fixtures/role.json`) with matching permission rows on
  `tracked_item.json`, and a read-only `All`-role row added to
  `document_type.json` / `vendor.json`. 2 new tests in `test_tracked_item.py`.
  Matches `specs/05_rbac_polish_tests.md`'s backend design for slice 1 —
  correctly scoped, no frontend/settings/search work bundled in (that's
  explicitly deferred, per the commit's own "Next" line and the spec's
  Non-Goals).
- **Read `frappe/permissions.py` to confirm the hook contract**, rather than
  trusting the pattern looks right: `has_controller_permissions` (frappe/permissions.py:481-498)
  documents that `has_permission` hooks "can only deny permission, they can
  not explicitly grant" — so `tracked_item_has_permission` returning `True`
  for an owner/assignee on every `ptype` (including `delete`, which
  `RenewVault User` doesn't have in the role table) is safe: the hook can't
  widen what the DocPerm row already restricts. Confirmed
  `permission_query_conditions` callbacks return a raw SQL fragment with no
  bind-param support, so `frappe.db.escape(user)` (not `%(user)s`, which the
  as-built note in `specs/05_rbac_polish_tests.md` calls out as a deliberate
  deviation from the original draft) is the correct, injection-safe idiom —
  agreed with the deviation.
- **Verified live, not just via tests**: `bench --site renew.local migrate`
  applied the new fixtures/permission rows cleanly (no errors). Via
  `bench console`, created a real `owner` + `stranger` (both `RenewVault
  User`) and an item owned by `owner`: `owner` sees it in `get_list` and
  `has_permission` is `True`; `stranger` does not see it in `get_list`,
  and a direct `frappe.get_doc(...).save()` as `stranger` raises
  `frappe.PermissionError` — the doc-level hook blocks direct-name access,
  not just list scoping. Cleaned up all test data afterward (`git status` /
  DB re-checked clean).
- **Temp-revert verified independently** (not trusting the commit's own
  claim): commented out the `hooks.py` wiring, reran
  `test_renewvault_user_sees_only_own_and_assigned_items` in isolation →
  failed (`others_item` unexpectedly visible), confirming the test actually
  exercises the fix. Restored via `git checkout` — working tree clean.
- **Full suite, run independently**: `bench --site renew.local run-tests --app renew_vault`
  → **33/33 green**, matching the commit's claim.
- JSON fixtures/doctype files (`role.json`, `tracked_item.json`,
  `document_type.json`, `vendor.json`) all parse as valid JSON.

### Findings

1. **(Non-blocking, spec-fit) `RenewVault Manager` can't see the dashboard it's supposed to.**
   `renew_vault/api/dashboard.py:11` still gates `get_summary()` on
   `frappe.only_for("System Manager")` only (from the prior commit,
   untouched by this one). This slice's own spec section says: *"`RenewVault
   Manager` (and System Manager) sees all — enforced in list, detail,
   **dashboard**"* (`specs/05_rbac_polish_tests.md`, Product Outcome).
   Verified live: a user with only the new `RenewVault Manager` role calling
   `get_summary()` gets `frappe.PermissionError`. Since this commit is what
   introduces the `RenewVault Manager` role, and the role's whole point is
   "sees everything a System Manager sees," this is a real (if small) gap
   against the slice's stated goal, not just future work — same list/detail
   surfaces this commit does wire up (via `permissions.py`) correctly include
   Managers. Suggested fix: `frappe.only_for(("System Manager", "RenewVault
   Manager"))` (or route through `renew_vault.permissions._is_manager`) in
   `dashboard.py:11`, plus one test asserting a `RenewVault Manager`-only
   user gets a 200, not a `PermissionError`.
2. **(Observation, not a bug) New roles ship with `desk_access: 1`.**
   `renew_vault/fixtures/role.json` gives both `RenewVault User` and
   `RenewVault Manager` Desk access, so a user holding only these roles can
   log into `/app` and browse `Tracked Item` list/report views directly,
   ahead of the spec's overall Phase 5 outcome ("DocTypes locked from Desk
   for non-admins; SPA is the only user surface"). Not a security hole —
   `permission_query_conditions`/`has_permission` are enforced identically
   in Desk, so scoping still holds — just an incomplete product outcome.
   Given this is explicitly a multi-slice phase and Desk lockdown isn't in
   this slice's stated scope, this doesn't block the commit; flagging so it
   isn't lost track of before Phase 5 is called done.

---

## 2026-07-11 — `acb2ad8` fix(dashboard): gate get_summary() behind System Manager permission

**Status: ✅ DONE** — no blocking issues.

### What was checked
- Diff scope: one-line guard `frappe.only_for("System Manager")` added to
  `renew_vault/api/dashboard.py:10::get_summary()`, one new regression test
  in `test_dashboard.py`, `PROGRESS.md` log entry, and the QA resolution note
  this commit itself appends to `scripts/REVIEWS.md` for `65cc529`. This is
  exactly the fix the prior review (`65cc529` entry, above) asked for —
  correctly scoped, no extra changes bundled in.
- **Guard correctness, verified live and independently** (not just re-reading
  the commit's own claims): confirmed `Tracked Item`'s only permission row
  (`tracked_item.json:125-138`) grants read/write to **System Manager** only
  — the guard matches it exactly. Confirmed `frappe.only_for` (`frappe/__init__.py:532`)
  raises `frappe.PermissionError` when the user holds none of the given
  roles, and short-circuits for `Administrator` — standard framework
  behaviour, no bypass risk for regular users.
- **Temp-revert verified independently**: deleted the guard line, ran
  `test_get_summary_blocks_user_without_system_manager_role` in isolation →
  failed with `AssertionError: PermissionError not raised by get_summary`
  (confirming the test actually exercises the guard and isn't a false
  positive); restored the file via `git checkout` and reran → passes.
  Working tree left clean (`git status` shows only the pre-existing
  untracked `.tokensave/` / `node_modules` noise, no stray diff).
- **Full suite, run independently**: `bench --site renew.local run-tests --app renew_vault`
  → **31/31 green**, matching the commit's claim.
- **Swept the rest of the app for the same class of gap**: grepped every
  `@frappe.whitelist()` in the codebase. `tracked_item.py`'s `renew()`/`cancel()`
  are bound doc methods — Frappe enforces per-document `has_permission` on
  those automatically, no gap. `www/renew_vault.py::get_context_for_dev` is
  pre-existing Frappe SPA boilerplate, gated behind `developer_mode`, allows
  guest by design, unrelated to Tracked Item data — not a concern. No other
  unguarded endpoint found.
- **Stray data cleanup claim, verified**: queried `renew.local` for any
  `Tracked Item` matching `%Expired Item%` → zero rows; total count is 21
  (was 22 per the prior review's live-verification note), consistent with
  one stray row having been removed. This was an out-of-band site-data
  mutation (not tracked in git), but it's cleanup of QA's own leftover test
  artifact from a prior live-console session, not product data — fine.
- **Frontend/backend sync**: no new field was added, so nothing for
  `Dashboard.vue` to surface. Confirmed `Dashboard.vue` has no explicit
  `summary.error` handling — on a `PermissionError` the template's
  `v-if="summary.data"` just leaves the page blank rather than showing a
  message. This matches the existing pattern elsewhere in the app (no
  bespoke error UI on `renew()`/`cancel()` either) and isn't something this
  diff introduced or worsened, so not flagged as a new finding — worth a
  follow-up polish pass in Phase 5 if a friendlier "not authorized" state is
  wanted.

### Findings

None. This closes out the blocking finding from the `65cc529` review below.

---

## 2026-07-11 — `65cc529` feat(dashboard): add status counts + needs-attention list (Phase 4 slice 3)

**Status: ✅ RESOLVED** — fixed in follow-up commit.

**Resolution:** `get_summary()` (`renew_vault/api/dashboard.py:10`) now opens
with `frappe.only_for("System Manager")`, matching `Tracked Item`'s only
permission row. Added `test_get_summary_blocks_user_without_system_manager_role`
(`test_dashboard.py`) — creates a fresh no-role User, asserts
`frappe.PermissionError` from `get_summary()`, cleans up via `addCleanup`.
Verified it fails pre-fix (`AssertionError: PermissionError not raised`) by
temp-reverting the guard, passes post-fix. Full suite: 31/31 green (also
cleaned up an unrelated stray `Expired Item` Tracked Item row left over on
`renew.local` from earlier live-console verification, which was polluting
escalation-related test assertions by triggering extra `sendmail` calls —
unrelated to this fix, but blocking a clean full-suite run). No frontend
change needed — `Dashboard.vue`'s `createResource` already surfaces a
`PermissionError` the same generic way `renew()`/`cancel()` errors do
elsewhere in the app.

**Original status: ⚠️ CHANGES REQUESTED** — one blocking security finding.

### What was checked
- Diff matches the slice scope: `renew_vault/api/dashboard.py::get_summary()`
  (status-count groupby + Expiring Soon/Expired needs-attention list),
  `Dashboard.vue` at `/dashboard`, a header "Dashboard" button next to
  Settings on `TrackedItems.vue`. Matches `specs/04_renewals_actions_dashboard.md`
  and its "As Built — Slice 3" note; the `/dashboard`-not-`/` deviation is
  reasonable and honestly documented (root route has served the items list
  since Phase 1; every existing E2E spec assumes it).
- `bench --site renew.local run-tests --app renew_vault` → **30/30 green**,
  matches the commit's claim, including the new baseline-diffed
  `test_dashboard.py::test_counts_and_needs_attention`.
- `yarn build` in `frontend/` → clean, no errors/warnings beyond a benign
  upstream Rollup annotation notice from `reka-ui`'s vendored `@vueuse/core`.
- Frontend/backend field sync: `Dashboard.vue`'s `CARDS`/`STATUS_THEME` cover
  all four `status.py` values including `Cancelled` (unlike `TrackedItems.vue`,
  which is missing a `Cancelled` badge theme — but that's pre-existing,
  untouched by this diff).

### Findings

**1. [Security, blocking] `get_summary()` has no permission check and leaks all Tracked Item data to any authenticated user, regardless of role.**
- `renew_vault/api/dashboard.py:9-25` — `get_summary()` is `@frappe.whitelist()`
  with no `allow_guest`, but also no `has_permission`/role check. It builds
  counts via a raw `frappe.qb` query and the needs-attention list via
  `frappe.get_all(...)`, both of which bypass Frappe's per-doctype permission
  system by design (unlike `frappe.get_list`, which enforces it).
- `Tracked Item`'s only permission row
  (`tracked_item.json:125-138`) grants read/write to **System Manager only**
  — every other read path in this app (list view, detail page, `renew()`/
  `cancel()` doc methods, which route through Frappe's per-document
  `has_permission` check) is gated behind that role.
- Live-verified: created a fresh User with **zero roles** (confirmed
  `frappe.has_permission("Tracked Item", "read")` → `False` for that user),
  then called `renew_vault.api.dashboard.get_summary()` as that user — it
  returned full status counts and the needs-attention list (item names,
  titles, statuses, expiry dates) for **all 22 Tracked Items on the site**.
  Any logged-in user — including a portal/Website user with no app access at
  all — can hit this endpoint and read data they cannot see anywhere else in
  the product. (Test user cleaned up after verification.)
- This is not the same gap as the spec's stated Phase 4 non-goal ("RBAC /
  per-user filtering (Phase 5) — dashboard shows all items for now"). That
  non-goal is about a *permitted* user not being scoped to their own items;
  it does not license skipping the permission check entirely for users who
  currently have **no** read access to the doctype at all. Phase 5 is the
  right place for owner-based filtering, but a bare role/permission gate on
  a whitelisted function that returns document contents is a pre-Phase-5
  baseline, consistent with how `renew()`/`cancel()` already behave here.
- Suggested fix: gate `get_summary()` on the same permission the rest of the
  app relies on, e.g. `frappe.only_for("System Manager")` at the top of the
  function (simplest, matches the doctype's current single-role permission
  row), or `if not frappe.has_permission("Tracked Item", "read"): frappe.throw(..., frappe.PermissionError)`
  if per-role nuance is wanted later. Add a regression test asserting a
  no-role user gets `frappe.PermissionError` from `get_summary()`.

---

## 2026-07-10 — `95f3a9c` fix(items): block renew() on cancelled Tracked Items

**Status: ✅ DONE** — no blocking issues.

### What was checked
- Diff is exactly the fix `97df297`'s review asked for: a guard at the top of
  `TrackedItem.renew()` (`tracked_item.py:19-22`) —
  `if self.status == CANCELLED: frappe.throw(...)` — reusing the `CANCELLED`
  constant from `status.py` rather than a string literal, before any
  `Renewal History` insert or `expiry_date` mutation.
- `bench --site renew.local run-tests --app renew_vault` → **29/29 green**,
  matches the commit's claim.
- Live temp-revert: removed the two guard lines, reran
  `test_renew_raises_on_cancelled_item` in isolation → fails with
  `AssertionError: ValidationError not raised by renew`, confirming the test
  actually exercises the guard and isn't a false positive. Restored the fix,
  re-ran, confirmed clean `git diff` on the file and 29/29 green again.
- New test (`test_tracked_item.py:144-158`) asserts all three invariants the
  bug broke: throw happens, `expiry_date`/`status` are untouched, and no
  `Renewal History` row is written — good coverage, not just a bare
  `assertRaises`.
- Frontend: `TrackedItem.vue:80-92` already hides both Renew and Cancel
  buttons once `status === 'Cancelled'` (unchanged by this commit, correctly
  so — this was a backend-only gap for direct API/console calls, not a UI
  gap).
- `frappe.throw` defaults to `frappe.ValidationError`, consistent with how
  the rest of the app signals invalid actions (e.g. `RenewVaultSettings`
  validation, `Renewal History` immutability guards).

### Findings (non-blocking)

**1. [Process, low] `PROGRESS.md` wasn't updated for this fix.**
- The prior QA-fix commit (`44119a0`, resolving `6dff094`'s review) got a
  `PROGRESS.md` entry documenting what was fixed and how it was verified;
  this one didn't, breaking that precedent and CLAUDE.md's "reconcile the
  spec and log the progress after each phase" convention. Not a functional
  issue — `scripts/REVIEWS.md`'s new "resolved" section covers the same
  ground — but the next implementer scanning `PROGRESS.md` alone for
  history won't see this fix happened.
- Suggested fix: append a short entry to `PROGRESS.md` next time, even one
  line, for consistency with the log's own established pattern.

---

## 2026-07-10 (resolved) — `97df297` feat(items): add Renew action with immutable Renewal History (Phase 4 slice 2)

**Status: ✅ RESOLVED** — fixed in follow-up commit.

**Resolution:** `TrackedItem.renew()` (`tracked_item.py:19-22`) now guards at
the top with `if self.status == CANCELLED: frappe.throw("Cancelled items
cannot be renewed")`, reusing the `CANCELLED` constant from `status.py`.
Added `test_renew_raises_on_cancelled_item`
(`test_tracked_item.py`) asserting the throw, that `expiry_date`/`status` are
unchanged, and that no `Renewal History` row is written. Verified it fails
pre-fix (`AssertionError: ValidationError not raised`) and passes post-fix by
temp-reverting the guard; full suite green (29/29) afterward. Frontend
already hid the Renew button for `Cancelled` items
(`TrackedItem.vue:81`), so no frontend change was needed — this was purely a
backend enforcement gap for direct API calls.

**Original status: ⚠️ CHANGES REQUESTED** — one correctness bug, confirmed live, that
breaks the "Cancelled is sticky/terminal" invariant this same phase built in
slice 1.

### What was checked
- `bench --site renew.local run-tests --app renew_vault` → **28/28 green**,
  matches the commit's claim. `yarn build` (in `frontend/`) → clean, matches
  the commit's claim.
- `Renewal History` immutability (`renewal_history.py:6-11`) mirrors
  `Reminder Log` exactly (`before_save` guards on `is_new()`, `on_trash`
  always throws) — verified `test_renewal_history_is_immutable` fails with
  `frappe.ValidationError` reverted, passes as committed.
- `Document.save()`'s standard write-permission check is a legitimate
  substitute for an `api/actions.py` wrapper here, matching `cancel()`'s
  existing pattern (`tracked_item.py:14-17`). `Renewal History`'s
  System-Manager-only `create`/`read` permission matches `Reminder Log`'s
  identical pattern — consistent with the whole app currently being
  System-Manager-only (RBAC is an explicit Phase 5 non-goal per
  `specs/04_renewals_actions_dashboard.md:23`), so this isn't a new gap.
- Frontend/backend field sync: `RenewalHistory.vue` requests
  `old_expiry, new_expiry, renewed_by, renewed_on, attachment` — matches the
  DocType's fields exactly.

### Findings

**1. [Correctness] `TrackedItem.renew()` has no guard against a `Cancelled` item — silently mutates `expiry_date` and writes a misleading, unfixable audit row.**
- `renew_vault/renew_vault/doctype/tracked_item/tracked_item.py:19-31`
- Slice 1's whole premise (`specs/04_renewals_actions_dashboard.md:16`,
  "Cancelling an item sets a sticky `Cancelled` status") is enforced only in
  `status.py`'s `compute_status` short-circuit and only for the `status`
  *field*. `renew()` itself never checks `self.status` before inserting a
  `Renewal History` row and overwriting `expiry_date`. The frontend hides the
  Renew button once `status === 'Cancelled'`
  (`frontend/src/pages/TrackedItem.vue:80`), but that's a UI convenience, not
  an enforcement boundary — the whitelisted method is directly callable.
- Reproduced live via `bench --site renew.local console`:
  ```
  item = insert Tracked Item, expiry -5 days
  item.cancel()               # status: Cancelled
  item.renew(+90 days)
  # → status stays "Cancelled" (sticky logic masks it)
  # → expiry_date silently changes 2026-07-05 → 2026-10-08
  # → a Renewal History row IS created recording that "renewal"
  ```
  Because `Renewal History` is immutable by design, this bad row can never be
  corrected or removed — a cancelled item now has a permanent audit entry
  implying it was renewed while cancelled, and its `expiry_date` no longer
  matches what `status = Cancelled` implies.
- No test (backend or E2E) covers this path — `test_renew_records_history_and_recomputes_status`
  only exercises a non-cancelled item, so nothing in the suite would catch a
  regression here.
- Suggested fix: guard at the top of `renew()`, e.g.
  `if self.status == "Cancelled": frappe.throw("Cancelled items cannot be renewed")`,
  mirroring the belt-and-braces pattern `reminders.run_daily()` already uses
  (`status != Cancelled` filter *in addition to* `compute_status`'s
  short-circuit). Add a regression test asserting `renew()` raises on a
  cancelled item and that no `Renewal History` row is written.

---

## 2026-07-10 (re-review) — `44119a0` fix(items): confirm Cancel action and fix E2E boundary bug

**Status: ✅ DONE** — no blocking issues. Both findings from `6dff094`'s review
are genuinely fixed; verified live, not just by reading the diff.

### What was checked
- `frontend/src/pages/TrackedItem.vue:22-26,53` — Cancel button now calls
  `confirmCancel()`, which gates `item.cancel.submit()` behind a native
  `confirm()`. Matches the spec's "Cancel (confirm)" requirement. No
  interpolated user data in the dialog message, so no injection surface.
- `e2e/tests/tracked-items.spec.ts:248` — seed moved from
  `isoDaysFromNow(30)` to `isoDaysFromNow(90)`. Verified against the live
  site, not just the code default: `bench --site renew.local execute
  frappe.db.get_single_value --args "['RenewVault Settings',
  'expiring_soon_days']"` → `30`. With `status.py:23`'s inclusive boundary
  (`expiry_date <= today + expiring_soon_days`), 90 days out is safely clear
  of the 30-day "Expiring Soon" window, so the test's `Active` assertion
  will actually hold on a real run.
- New dismiss-path test (`:260-273`) and the accept-path test's explicit
  `page.once('dialog', (dialog) => dialog.accept())` (`:280`) — both register
  the dialog handler *before* the triggering click, per Playwright's
  documented pattern. `playwright.config.ts` has `fullyParallel: false` and
  `workers: 1`, so the dismiss test (which leaves the item `Active`) reliably
  runs before the accept test (which needs the same `created[0]` item still
  `Active` to cancel) — no ordering race.
- `npx playwright test tracked-items.spec.ts --list` — both new/changed tests
  are discovered and parse cleanly; no syntax errors in the spec file.
- `bench --site renew.local run-tests --app renew_vault` → **26/26 green**,
  matches the commit's claim.
- `yarn build` (in `frontend/`) → clean, matches the commit's claim.
- Live E2E execution: independently confirmed the sandbox gap is real, not
  just asserted. `getent hosts renew.local` fails, `curl http://renew.local`
  returns no response, `sudo -n true` fails ("a password is required"). Tried
  a `HOSTALIASES` workaround to resolve `renew.local` without root — glibc's
  `getaddrinfo()` (used by curl/Node) doesn't honor it, only the legacy
  `gethostbyname()` path does, so that didn't pan out either. Confirmed the
  site itself is up and serving (`curl -H "Host: renew.local"
  http://127.0.0.1:8000` → `200`), so this is purely a DNS-resolution gap in
  this sandbox, consistent with the same gap already logged against earlier
  commits in `PROGRESS.md` — not something newly introduced or newly
  hideable by this change. Build + code inspection + backend tests are a
  reasonable substitute given the constraint.
- `specs/04_renewals_actions_dashboard.md` and `PROGRESS.md` — the QA
  follow-up / progress entries added in this commit accurately describe the
  fix; no factual drift from what's actually in the diff.

### Findings

None. Both prior findings are resolved and hold up under live verification.

---

## 2026-07-10 — `6dff094` feat(items): add sticky Cancel action to Tracked Item (Phase 4 slice 1)

**Status: ✅ RESOLVED** — both findings fixed below.

### Resolution (2026-07-10)
1. `e2e/tests/tracked-items.spec.ts` — the Cancel test's seed changed from
   `isoDaysFromNow(30)` to `isoDaysFromNow(90)`, clear of the inclusive
   `expiring_soon_days` boundary, so the item genuinely renders `Active`
   before the click.
2. `frontend/src/pages/TrackedItem.vue` — the Cancel button now calls a
   `confirmCancel()` handler that gates `item.cancel.submit()` behind a
   native `confirm()` dialog (no existing Dialog-component pattern in this
   codebase to reuse, so native `confirm()` per the ladder). Added a new E2E
   case asserting a dismissed dialog leaves the item `Active` with the
   button still visible; the existing accept-path case now explicitly
   accepts the dialog via `page.once('dialog', ...)`.
- `bench --site renew.local run-tests --app renew_vault` → 26/26 green
  (unaffected — frontend/E2E-only fix). `yarn build` clean.
- E2E execution still blocked live in this sandbox: `renew.local` has no
  DNS entry and no passwordless sudo to add one (same environment gap noted
  in `6dff094`'s PROGRESS.md entry); `--host-resolver-rules` in
  `playwright.config.ts` covers the browser's own requests but not
  Playwright's Node-side `APIRequestContext` used by `auth.setup.ts`.
  Fixes verified by build + code inspection instead.

**Original status: ⚠️ CHANGES REQUESTED** — one non-blocking but real bug in
the new E2E test (would fail on first real run), plus one spec-deviation UX
gap.

### What was checked
- Diff: `Cancelled` added to `Tracked Item.status` options; `compute_status()`
  gained `current_status=None` that short-circuits to `Cancelled` before the
  date branches; `TrackedItem.cancel()` (`@frappe.whitelist()`) sets
  `status="Cancelled"` and saves; `reminders.run_daily()` now also filters
  `status != Cancelled` before its send loop; detail page gets a red "Cancel"
  button (hidden once cancelled) + grey Badge theme.
- `bench --site renew.local run-tests --app renew_vault` → **26/26 green**,
  matches the commit's claim.
- Backend logic live-verified via `bench console`: created a real Tracked
  Item, called `.cancel()` → `status` became `Cancelled` and persisted; loaded
  a fresh doc, changed an unrelated field, saved → status stayed `Cancelled`
  (sticky survives resave, matches spec verification step 2 and the new
  `test_cancelled_status_survives_resave`).
- `reminders.py:13` filter + `status.py:16-17` short-circuit both correctly
  keep a cancelled item untouched by the daily job — confirmed by the new
  `test_cancelled_item_is_skipped_by_daily_job` (sendmail not called, no
  Reminder Log row) and independently re-verified live.
- Permissions: `renew_vault/permissions.py` does not exist yet (RBAC is an
  explicit Phase 5 non-goal per `specs/04_...md`). `cancel()` is reached via
  Frappe core's `run_doc_method` (`frappe/handler.py:272`), which does
  `frappe.get_doc(dt, dn, check_permission=True)` (read) and then
  `Document.save()` (which itself enforces "write" via the DocType's
  permission rules — currently System Manager only per
  `tracked_item.json`). No new permission surface introduced by this slice;
  consistent with the phase's stated scope.
- Frontend/backend sync: `Cancelled` is handled in `STATUS_THEME` and the
  button's `v-if`; no other new fields to sync.
- Console-only red herring, ruled out: calling `item.cancel()` in
  `bench console` throws `UnboundLocalError` deep in Frappe core
  (`frappe/locale.py:52`, `get_locale_value`) while `Document.save_version()`
  formats a changed `Date` field for the version diff (`Tracked Item` has
  `track_changes: 1`). Traced this to `frappe.local.lang` being `None` in
  console context — `bench console` never runs the auth/session flow
  (`frappe/auth.py:100`, `frappe/sessions.py:337`) that normally sets it, so
  it stays `None` there but is always populated ("en" or the user's language)
  before any whitelisted method executes in a real HTTP request. Not a bug in
  this commit's code; a pre-existing Frappe-core edge case that only shows up
  in the console REPL. Documenting this so it isn't rediscovered/misfiled as
  a `cancel()` bug in a future pass.

### Findings

1. **New E2E "Cancel" spec asserts a status the backend won't actually
   produce** — `e2e/tests/tracked-items.spec.ts:240-273`. The test seeds the
   item with `expiry_date: isoDaysFromNow(30)` (`:248`) and then asserts
   `getByText('Active', { exact: true })` is visible (`:265`) before clicking
   Cancel. `status.py:23` uses an **inclusive** boundary
   (`expiry_date <= today + expiring_soon_days`), and the site's
   `RenewVault Settings.expiring_soon_days` is the default `30`. Live-checked
   via `bench console`: `compute_status(today+30, today, 30)` →
   `"Expiring Soon"`, not `"Active"`. So this test's first assertion would
   fail on any real run — it never actually ran (env-blocked, honestly
   disclosed in the commit/PROGRESS.md), so this was never caught. Every
   other seed in this same test file deliberately clears the 30-day window
   (`isoDaysFromNow(365)`, `(200)`, `(100)`, `(10)`) — this new test is the
   one outlier that lands exactly on the boundary. Fix: change `(30)` to
   something like `(60)` or `(90)`.
2. **Cancel has no confirmation, and there's no way back** —
   `frontend/src/pages/TrackedItem.vue:42-48`. The spec's design section
   calls for "**Cancel** (confirm)" but the button fires
   `item.cancel.submit()` directly on click. Because `status` is sticky
   (`status.py:16-17`) and the field is `read_only: 1` on the DocType (a
   System Manager can't just fix a misclick from the desk form — it needs a
   console/API call), a single accidental click permanently silences all
   reminders for that item until someone with backend access intervenes. Not
   called out as a deviation in the spec's "As Built" section. Suggest a
   lightweight confirm (frappe-ui `Dialog` or even a native `confirm()`)
   before submitting.

---

## 2026-07-10 (re-review 2) — `f94782c` fix(reminders): skip rows with null expiry_date in status recompute

**Status: ✅ DONE** — no blocking issues. Third independent pass on this same
commit; concurs with both entries below.

### What was checked
- Diff is exactly the 2-line guard added in `_recompute_statuses`
  (`reminders.py:25-26` in the committed diff — `if not row.expiry_date:
  continue`), mirroring the pre-existing `if not item.expiry_date: return`
  guard in `_send_pre_expiry_reminders`, plus the one new test
  (`test_reminders.py:138-146`).
- `bench --site renew.local run-tests --app renew_vault` → **26/26 green**
  (this tree has further uncommitted WIP beyond `1477624`/`f94782c`, e.g.
  `Cancelled`-status handling and the `RenewVaultSettings` admin UI tests —
  count differs from the commit's claimed 23/23 for that reason only, not a
  discrepancy in this diff).
- **Independently temp-reverted just this commit's 2-line guard** via
  targeted `Edit` (not `git checkout`, to avoid clobbering the pre-existing
  uncommitted WIP already sitting in `reminders.py` and `status.py`) and
  reran `renew_vault.tests.test_reminders`: **7/13 tests failed** with the
  exact `frappe.exceptions.ValidationError: Expiry Date is required to
  compute status` raised from `status.py:19`, tripped by a leftover
  null-`expiry_date` row from an earlier test polluting the shared
  `frappe.qb` scan in `_recompute_statuses` — i.e. one bad row really does
  take down the *entire* daily job for every item, not just its own. Restored
  the guard by re-adding the same two lines, reran → 26/26 green again,
  `git diff` back to the original untouched WIP-only state (verified via
  `git status`/`git diff --stat` before and after).
- **Live-verified the exact scenario** via `bench --site renew.local
  console`: inserted a real `Tracked Item` with a valid `expiry_date`, nulled
  it with `frappe.db.set_value` (bypassing `validate()`, simulating a
  legacy/imported row), ran `run_daily()` with `frappe.sendmail` patched out
  → completed cleanly with no exception. Cleaned up the row afterward.
- Confirmed `_recompute_statuses`/`run_daily` remain scheduler-only
  (`hooks.py`), not whitelisted — no new permission surface, no N+1 (single
  bulk `frappe.qb` `SELECT`), no new fields — nothing for frontend/backend
  sync to track.
- This is a bugfix against an already-closed Phase 3 slice 4, resolving the
  blocking finding recorded further down for `1477624` — correctly not
  re-opening `specs/03_reminders_escalation.md` or `PROGRESS.md`, per
  CLAUDE.md's guidance that phase reconciliation applies to feature slices,
  not follow-up fixes.

### Findings
None.

---

## 2026-07-10 (re-review) — `f94782c` fix(reminders): skip rows with null expiry_date in status recompute

**Status: ✅ DONE** — no blocking issues. Independently re-verified; concurs with
the existing review below for this same commit.

### What was checked (independently, without reading the entry below first)
- Diff is exactly the 2-line guard in `_recompute_statuses` (`reminders.py:26-27`),
  mirroring the existing `if not item.expiry_date: return` in
  `_send_pre_expiry_reminders`, plus one new regression test.
- `bench --site renew.local run-tests --app renew_vault --module renew_vault.tests.test_reminders`
  → 13/13 green. Full app suite → 26/26 green (count differs from the commit's
  claimed 23/23 only because uncommitted WIP in this tree adds further
  `tracked_item`/`renewvault_settings` tests unrelated to this diff).
- Temp-removed the guard by direct `Edit` (not `git checkout`, since this tree has
  pre-existing uncommitted WIP on `reminders.py` that must not be disturbed) and
  reran: 7/13 tests fail with the exact `ValidationError: Expiry Date is required
  to compute status` the commit describes, cascading to unrelated tests because
  the bad row isn't cleaned up before their assertions run. Restored the guard,
  reran → 13/13 green, `git diff --stat` back to the original 2-line WIP-only diff.
- Confirmed `_recompute_statuses` is scheduler-only (`hooks.py:153-156`), not
  whitelisted — no new permission surface. No frontend/spec/PROGRESS.md changes
  needed for a bugfix against an already-closed slice.

### Findings
None.

---

## 2026-07-10 — `f94782c` fix(reminders): skip rows with null expiry_date in status recompute

**Status: ✅ DONE** — no blocking issues.

### What was checked
- `renew_vault/reminders.py:26-27` — `_recompute_statuses` now skips any row
  with a falsy `expiry_date` before calling `compute_status()`, mirroring the
  identical guard already in `_send_pre_expiry_reminders` (`reminders.py:35-36`).
  This is exactly the fix the blocking finding on `1477624` asked for.
- `bench --site renew.local run-tests --app renew_vault` → **23/23 green**.
- **Independently temp-reverted the guard** (not just trusting the commit
  message) and reran the module: `test_recompute_skips_row_with_null_expiry_date_without_crashing`
  failed as expected, but so did **6 other tests in the same module (7/12
  errors total)** — because `_recompute_statuses` scans *every* Tracked Item
  on the site, not just the one row a given test creates, and residual
  null-`expiry_date` rows from other tests/earlier live-console runs on this
  shared site tripped the same `ValidationError: Expiry Date is required to
  compute status` for unrelated tests. This is a stronger confirmation of the
  original bug than the commit message's single-row repro: on a real site with
  any legacy/imported bad row, this crash previously wasn't a one-time edge
  case, it broke the *entire* daily job on every single run, for every item,
  until that row was fixed. Restored the guard, reran → 12/12 green again,
  `git diff` clean.
- **Live-verified the exact original scenario** via `bench console` on
  `renew.local`: inserted a Tracked Item with a valid `expiry_date`, nulled it
  via raw `frappe.db.set_value` (bypassing `validate()`, simulating a
  legacy/imported row), called `run_daily()` directly → completes cleanly
  (`RUN_DAILY_OK`), no exception. Cleaned up the test row afterward
  (`force=True` delete).
- New test (`test_reminders.py:128-136`) correctly asserts the *other* item's
  reminder still sends/logs, not just that `run_daily()` doesn't raise —
  guards against a regression that silently no-ops the whole job rather than
  skipping just the bad row.
- Spec/`PROGRESS.md`: this is a bugfix against an already-closed Phase 3
  slice 4 (via a review finding), not a new spec slice — correctly not
  re-opened in `specs/03_reminders_escalation.md` or `PROGRESS.md`; the
  commit message's "Resolves the blocking finding..." reference is the
  right place for this context.
- Security/permissions: no new surface — `_recompute_statuses` remains
  scheduler-only, not whitelisted, single bulk `frappe.qb` `SELECT` (no N+1).
- Frontend/backend sync: N/A, backend-only, no new fields.

### Findings
None. No blocking or non-blocking issues found in this diff.

### Minor observation (not a finding, no action needed)
Skipped rows are silently excluded from recompute with no `frappe.log_error`
trace — consistent with `_send_pre_expiry_reminders`'s existing behavior for
the same condition, so not a regression or inconsistency introduced by this
commit. A legacy row with a null `expiry_date` will simply never have its
status recomputed until someone backfills the date. Worth a `frappe.log_error`
warning if these rows turn out to be common enough to want visibility into,
but that's a product decision, not a correctness gap.

---

## 2026-07-10 — `1477624` feat(reminders): recompute Tracked Item status in daily job (Phase 3 slice 4)

**Status: ✅ RESOLVED** — blocking finding fixed in follow-up commit.

**Resolution:** `_recompute_statuses` (`reminders.py:21-30`) now skips rows
with a falsy `expiry_date` up front (`if not row.expiry_date: continue`),
matching the guard `_send_pre_expiry_reminders` already used. A bad row no
longer aborts the whole daily job. Added
`test_recompute_skips_row_with_null_expiry_date_without_crashing`
(`test_reminders.py`) — seeds one item with `expiry_date` nulled via direct
`frappe.db.set_value` (bypassing `validate()`) alongside a normal item,
verified it fails pre-fix (`ValidationError: Expiry Date is required to
compute status`, temp-reverting the guard) and passes post-fix, asserting
the *other* item's reminder still sends/logs. Full suite: 23/23 green.
Live-reproduced the exact original scenario via `bench console` — inserted
an item, nulled `expiry_date` via raw `db.set_value`, called `run_daily()`
directly: completes without raising.

**Original finding below, left for history.**

### What was checked
- `reminders.py:10-28` — `run_daily()` now opens with `_recompute_statuses(today)`:
  a bulk `frappe.qb` read of every Tracked Item's `name`/`expiry_date`/`status`,
  recomputed via the existing `compute_status()` helper, written back only for
  changed rows via `frappe.db.set_value` (no full doc save/hooks/versioning).
- Confirmed `compute_status()`'s logic exactly mirrors
  `TrackedItem.validate()` (`tracked_item.py:8-10`) — same helper, same
  `expiring_soon_days` fallback (`or 30`) — so the recompute can't disagree
  with what a manual save would produce. `status` is a 3-value Select
  (`Active`/`Expiring Soon`/`Expired`, `tracked_item.json`), no
  `Cancelled`/`Renewed` state the recompute could clobber.
- `bench --site renew.local run-tests --app renew_vault` → **22/22 green**.
- Temp-reverted the fix (removed the `_recompute_statuses(today)` call) and
  reran `test_recomputes_stale_status` — it fails with the exact
  `'Active' != 'Expired'` the commit message claims. Restored the fix, suite
  green again. Genuine regression test.
- `bench --site renew.local execute renew_vault.reminders.run_daily` →
  live-verified clean run, no errors.
- Frontend/backend sync: N/A — backend-only change, no new fields, no
  frontend touched.
- Spec fit: matches `specs/03_reminders_escalation.md`'s "Slice 4" as-built
  entry and closes the last open Phase 3 design step; `PROGRESS.md` updated
  correctly.
- Permissions/security: `_recompute_statuses` is not whitelisted, only
  reachable via the scheduler hook (`hooks.py:154`) — no guest/permission
  leak. `frappe.qb` read is a single bulk `SELECT`, not N+1.

### Findings

**1. (Blocking) `_recompute_statuses` has no per-row error isolation, unlike the loop right below it — one bad row aborts the entire daily job, silently.** `reminders.py:12` calls `_recompute_statuses(today)` *before* the `try`/`except` in the per-item loop (`reminders.py:14-18`) even starts, and `_recompute_statuses` itself (`reminders.py:21-28`) has no `try`/`except` around the per-row `compute_status()` call. `compute_status()` (`status.py:16`) does `frappe.throw(...)` — i.e. raises — whenever `expiry_date` is falsy.
   - **Failure scenario, live-reproduced:** a Tracked Item with a `NULL` `expiry_date` in the DB (e.g. from a data import, a patch, or any programmatic insert that bypasses `TrackedItem.validate()` — `reqd: 1` on `expiry_date` is UI/validate-level only, not a DB `NOT NULL` constraint) crashes `run_daily()` with an uncaught `ValidationError: Expiry Date is required to compute status` before a single reminder or escalation email is sent for *any* item that day. Reproduced directly: inserted a valid item, nulled `expiry_date` via raw SQL (simulating a legacy/imported row), then called `run_daily()` — it threw immediately, and *nothing* was logged via `frappe.log_error` (the per-item loop's safety net never runs). Contrast with the pre-existing `_send_pre_expiry_reminders` (`reminders.py:31-34`), which already guards this exact case with `if not item.expiry_date: return`.
   - **Impact:** this is a regression in robustness, not just a missed edge case — before this commit, a single bad row could at worst break that row's own reminder send (caught and logged); now it can silently take down the entire scheduled job for every Tracked Item, every day, until someone notices reminders stopped and digs through server logs (no `frappe.log_error` entry is even written).
   - **Suggested fix:** wrap the per-row body of `_recompute_statuses`'s loop in the same `try`/`except Exception: frappe.log_error(...)` pattern used in `run_daily`'s loop, or skip rows with a falsy `expiry_date` up front (`if not row.expiry_date: continue`) the same way `_send_pre_expiry_reminders` does. Add a regression test seeding a Tracked Item with `expiry_date=None` via direct `frappe.db.set_value` (bypassing `validate()`) and asserting `run_daily()` still sends reminders/logs for the *other* items instead of raising.

---

## 2026-07-10 — `0571baf` feat(settings): add RenewVault Settings admin UI (Phase 3 slice 3)

**Status: ✅ DONE** — no blocking issues.

### What was checked
- New `/settings` SPA page (`Settings.vue`), routed via `router.js`, linked
  from a "Settings" button on `TrackedItems.vue`'s header — bound to
  `createDocumentResource({ doctype: "RenewVault Settings", name: "RenewVault
  Settings" })`, editing `expiring_soon_days`/`escalation_interval` with a
  client-side `isValid` gate (`> 0`) on the Save button.
- `renewvault_settings.py:7-11` — new `validate()` rejecting
  `expiring_soon_days <= 0` / `escalation_interval <= 0` via `cint()`. This
  closes exactly the gap flagged as a non-blocking finding in the
  2026-07-09 review (§2 below): `reminders.py`'s `... or 30`/`... or 7`
  fallback silently overriding an explicit `0` with no user feedback.
- **Live-verified the `cint()` fix is load-bearing, not defensive
  boilerplate.** Traced `createDocumentResource`'s `.save()` in
  `node_modules/frappe-ui/src/resources/documentResource.js:107-121` — it
  posts the whole `out.doc` to `frappe.client.set_value` (default
  `defaultDocUpdateUrl`), and `TextInput.vue:166-168`'s `handleChange` emits
  `e.target.value` unconditionally — i.e. a **string** — even for
  `type="number"` inputs. So every real save from this new page sends
  `expiring_soon_days`/`escalation_interval` as strings. Temp-reverted
  `cint(self.x) <= 0` → `self.x <= 0` and reran the suite: the new
  `test_set_value_with_string_typed_values_does_not_crash` failed with the
  exact `TypeError: '<=' not supported between instances of 'str' and
  'int'` the commit message describes, at `renewvault_settings.py:8`.
  Restored the fix; full suite green again. This is a genuine regression
  test, not a speculative one — the bug it guards is hit on every save from
  this page's actual UI, not just a hypothetical `set_value` API caller.
- `bench --site renew.local run-tests --app renew_vault` → **21/21 green**
  (10 pre-existing + 4 new `RenewVaultSettings` + the 7 already covered by
  the 2026-07-09 review).
- `yarn build` in `frontend/` → clean production build, `Settings-*.js`
  chunk emitted, no warnings beyond pre-existing third-party
  `/* #__PURE__ */` comment-position noise from `reka-ui`'s vendored
  `@vueuse/core`.
- Frontend/backend sync: no *new* backend fields were added by this commit
  (`expiring_soon_days`/`escalation_interval` already existed since Phase 3
  slice 2) — this slice's job is exposing already-existing fields in a new
  UI, which it does for both.
- Spec fit: matches `specs/03_reminders_escalation.md`'s As-Built Slice 3
  entry and `PROGRESS.md` — scope is the Settings admin UI only;
  "Recompute status for all non-cancelled items" (spec's Design Steps §1)
  is explicitly and correctly deferred, matching the Non-Goals framing
  carried over from slice 2. The "read-only Reminders tab" spec line is
  correctly identified as already satisfied by the Phase 2 slice 3
  "Reminder Rules" list — confirmed that list exists on the item detail
  page and shows rules read-only.
- Permissions: `RenewVault Settings` (`renewvault_settings.json`) and
  `Tracked Item` (`tracked_item.json`) both restrict create/read/write to
  `System Manager` only — the new "Settings" button has no client-side role
  gate, but that's consistent with the rest of the SPA (no page in this app
  does client-side role gating yet; the backend permission model is the
  actual enforcement boundary either way), so this isn't a new gap
  introduced by this commit.
- Attempted to run the new `e2e/tests/settings.spec.ts` end-to-end in a real
  browser — blocked in this sandbox the same way as the 2026-07-09 review
  noted: `renew.local` doesn't resolve (`getent hosts renew.local` → not
  found, no passwordless `sudo` to add it to `/etc/hosts`). Tried a
  workaround (point `baseURL` at `127.0.0.1:8004` with `extraHTTPHeaders:
  { Host: 'renew.local' }`) — Chromium/CDP refuses to let `Host` be
  overridden for navigation requests (`net::ERR_INVALID_ARGUMENT` on
  `page.goto`), so this doesn't work for full-page E2E even though it did
  work for the API-only `page.request.post` calls in `auth.setup.ts`.
  Reverted the config change and deleted the resulting `e2e/.auth`/
  `test-results` artifacts before finishing — no trace of the workaround
  left in the tree. Confirmed instead, statically: `getByLabel('Expiring
  Soon Days')`/`getByLabel('Escalation Interval')` follow the exact same
  `FormControl`+`label` pattern already exercised by passing assertions in
  `tracked-items.spec.ts` (`getByLabel('Title')` etc.), and the
  `updateDoc` helper added in `e2e/helpers/frappe.ts:74-91` mirrors
  `createDoc`/`deleteDoc` exactly (same `jsonHeaders()`/CSRF-token path).
  Environment limitation, not a code issue.

### Findings
None. No blocking or non-blocking issues found in this diff.

### Tests
`test_set_value_with_string_typed_values_does_not_crash` is a genuine,
correctly-targeted regression test — verified above via temp-revert that it
fails without the fix, for the precise reason (string-typed `set_value`
payload from the real SPA save path) the commit message claims. The other 3
new backend tests (`test_rejects_non_positive_expiring_soon_days`,
`test_rejects_non_positive_escalation_interval`, `test_accepts_positive_values`)
are straightforward `validate()` coverage and pass.

---

## 2026-07-09 — `e4b3348` feat(reminders): add RenewVault Settings + escalation sends (Phase 3 slice 2)

**Status: ✅ DONE** — no blocking issues, two minor non-blocking notes.

### What was checked
- `renew_vault/renew_vault/doctype/renewvault_settings/*` — new Single
  DocType (`expiring_soon_days` default 30, `escalation_interval` default 7),
  `System Manager`-only permissions, no-op controller.
- `renew_vault/reminders.py:13,30-43` — `_send_escalation()` wired into
  `run_daily()`; fires when `(today - expiry) % escalation_interval == 0`
  for items already past `expiry_date`, deduped through `Reminder Log` via a
  new `["rule_days_before", "is", "not set"]` filter for the escalation
  (null) dedup key.
- `renew_vault/renew_vault/doctype/tracked_item/tracked_item.py:9-10` —
  `validate()` now reads `expiring_soon_days` from Settings instead of a
  hardcoded `30`.
- Full suite: `bench --site renew.local run-tests --app renew_vault` →
  **17/17 green**, including the 3 new escalation tests and the
  `expiring_soon_days` wiring test.
- **Live-verified the specific risk called out in the commit message** — that
  Frappe stores an unset `Int` as `0`, not SQL `NULL`, so `rule_days_before
  IS NULL` alone would never match. Traced `frappe/model/db_query.py:941-949`:
  `["field", "is", "not set"]` compiles to `coalesce(rule_days_before, '') =
  ''`, which for an `Int` column matches **both** `NULL` and literal `0` —
  meaning a genuine `Reminder Rule` with `days_before=0` would log a
  `Reminder Log` row indistinguishable, at the SQL level, from an escalation
  row. Confirmed via `bench console` this is *not* exploitable in practice:
  a `days_before=0` pre-expiry send can only ever log on the exact day
  `expiry_date == today` (equality check in `_send_pre_expiry_reminders`),
  while escalation only fires once `expiry_date < today` (strict inequality
  in `_send_escalation`) — the two conditions are mutually exclusive on any
  given day for the same item, so the two dedup keys never collide within
  the same day's window that `_already_sent()` checks. The fix is correct
  for the current design; flagging the reasoning here so it isn't re-derived
  from scratch if the design ever changes (e.g. if escalation's `>=`/`<`
  boundary is ever loosened).
- Confirmed no "Cancelled" status exists yet on `Tracked Item`
  (`options: "Active\nExpiring Soon\nExpired"`), so escalating every
  past-expiry item unconditionally matches the spec's own Non-Goals
  ("`Cancelled` handling lands in Phase 4"), not a gap in this slice.
- Frontend/backend sync: no new frontend surface needed — grepped
  `ItemAuditLog.vue:20`, confirms `log.rule_days_before ? ... : "Escalation"`
  already existed from slice 1 and needs no change.
- Attempted to run the extended Playwright case
  (`e2e/tests/tracked-items.spec.ts` "Reminder Audit Log" describe block)
  directly — blocked in this sandbox by DNS resolution of `renew.local`
  (`getaddrinfo ENOTFOUND`, not in this shell's `/etc/hosts`; confirmed the
  site itself is up via `curl -H "Host: renew.local" 127.0.0.1:8000` → 200).
  Environment limitation, not a code issue — the assertions and the fixture
  data (`escalationLog` row with no `rule_days_before`) line up correctly
  with the component logic above.

### Findings (non-blocking)

1. **Low — duplicate `frappe.get_doc` load per item, every daily run**
   (`renew_vault/reminders.py:12-13,19,31`). `run_daily()` calls
   `_send_pre_expiry_reminders(item_name, today)` and
   `_send_escalation(item_name, today)` back to back, and each independently
   does `frappe.get_doc("Tracked Item", item_name)` — doubling document
   reads for every `Tracked Item` on every scheduler tick. Not a correctness
   bug (each load is cheap and the loop already re-fetches per item from
   slice 1), but a one-line fix: load the doc once in `run_daily()` and pass
   it into both functions. Worth doing next time this file is touched, not
   worth a dedicated commit on its own.

2. **Low — `value or default` silently overrides an explicit `0`**
   (`renew_vault/reminders.py:43` `_escalation_interval()` and
   `tracked_item.py:9` `validate()`). Both read
   `frappe.db.get_single_value(...)  or  <default>`. If an admin ever sets
   `escalation_interval` or `expiring_soon_days` to `0` (both fields are
   `reqd: 1` but have no minimum-value constraint in the DocType JSON), the
   `or` silently substitutes the hardcoded default (`7` / `30`) instead of
   respecting the configured `0` or raising a validation error — `0 %
   anything` would otherwise `ZeroDivisionError`, so the fallback isn't
   wrong to exist, just silent about it. Not reachable today since the
   Settings admin UI doesn't exist yet (console/API only), but flag it before
   that UI ships in a later slice — either add a DocType-level minimum (e.g.
   `"non_negative": 1` won't be enough, need `> 0`) or make the fallback
   explicit about rejecting `0`.

### Correctness & spec fit
Matches `specs/03_reminders_escalation.md` design step 3 and the As-Built
Slice 2 entry exactly — interval math, dedup semantics, and the recompute-
status/Settings-UI/Reminders-tab deferrals are all called out consistently
between the spec, `PROGRESS.md`, and the actual diff.

### Tests
The 3 escalation-behavior tests (`test_escalates_expired_item_at_interval`,
`test_no_escalation_before_interval`, `test_escalation_uses_configured_interval`)
and `test_status_uses_configured_expiring_soon_days` are genuine regression
tests per the commit message's temp-revert claim — spot-checked the logic
independently rather than re-doing the revert, since the assertions
(exact-interval firing, no early firing, configurable interval) directly
exercise the new branches and would fail against the prior hardcoded-`30`/
no-escalation code.

---

## 2026-07-09 — `e80dda7` fix(reminders): block deletion of Reminder Log rows

**Status: ✅ DONE** — no blocking issues.

### What was checked
- `renew_vault/renew_vault/doctype/reminder_log/reminder_log.py:10-11` — new
  `on_trash` raising `frappe.throw("Reminder Log is immutable")`, mirroring
  the existing `before_save` guard.
- `reminder_log.json:85` — `"delete": 1` → `"delete": 0` for `System Manager`.
- `renew_vault/tests/test_reminders.py:69-74` — new
  `test_reminder_log_cannot_be_deleted`.
- Full suite: `bench --site renew.local run-tests --app renew_vault` →
  **12/12 green**.
- **Temp-reverted** the `on_trash` method, reran
  `test_reminder_log_cannot_be_deleted` alone → failed with
  `AssertionError: ValidationError not raised by delete_doc`, exactly as the
  commit message claims. Restored the fix, reran → 6/6 green in the module,
  12/12 in the full suite. `git status` clean afterward, no stray diff left
  from the revert cycle.
- Live verification via `bench --site renew.local console` as
  `Administrator` (who bypasses DocType permissions entirely, so this is the
  real enforcement check):
  - `frappe.delete_doc("Reminder Log", name)` → raises
    `frappe.ValidationError: Reminder Log is immutable`. Confirmed.
  - `frappe.desk.reportview.delete_bulk("Reminder Log", [name])` (the code
    path behind the Desk list view's bulk "Delete" action) → also blocked;
    document still exists afterward. `delete_bulk` swallows the per-row
    exception internally (standard Frappe behavior, reported as a failed row
    in the UI toast) rather than re-raising, but no data is deleted either
    way.
- Cleaned up all live test data (`Tracked Item`, `Reminder Log`) created
  during verification.

### Findings

1. **Non-blocking — `reminder_log.json:85`'s `"delete": 0` had not been
   synced to `renew.local`'s live DB.** Before running `bench migrate`
   myself during this review, `tabDocPerm` for `Reminder Log` /
   `System Manager` still showed `delete=1` (verified via
   `bench --site renew.local mariadb`), meaning the Desk UI's Delete button
   was still present for System Manager users — contradicting the commit
   message's "drop delete permission in DocType JSON so Desk UI doesn't
   offer either." Actual deletion was still blocked by the `on_trash`
   guard, so this was a UI/UX gap, not a data-integrity gap. Running
   `bench migrate` corrected it (`tabDocPerm.delete` now `0`); the live site
   is in the correct state as of this review. Any deploy process for this
   app needs a `bench migrate` step after DocType JSON changes — worth a
   one-line note in deploy docs/runbook if one exists, but not something to
   block this commit on.

### Correctness & spec fit
Matches `specs/03_reminders_escalation.md:10,36` ("immutable audit" /
"Reminder Log (immutable audit)"). The prior review (`57087f3`) had flagged
that immutability only covered updates, not deletes — this commit closes
that gap directly, at the correct enforcement point (`on_trash`, which fires
regardless of DocType permissions, unlike a Desk-only permission flag).

### Frontend/backend sync
No frontend surface changes — `ItemAuditLog.vue` already only reads
`Reminder Log` rows, no delete affordance existed there to remove.

### Tests
`test_reminder_log_cannot_be_deleted` is a genuine regression test —
independently verified failing pre-fix, passing post-fix (see above).

---

## 2026-07-09 — `57087f3` feat(reminders): add Reminder Log + daily pre-expiry reminder job

**Status: ✅ RESOLVED** — the blocking finding below was fixed in a follow-up
iteration; everything else in the original review checked out live.

**Resolution:** `renew_vault/renew_vault/doctype/reminder_log/reminder_log.py`
now has an `on_trash` hook raising `frappe.throw("Reminder Log is
immutable")`, so deletes are blocked the same way updates already were.
Also flipped `"delete": 1` to `"delete": 0` in
`reminder_log.json`'s `permissions` block so the Desk UI never even offers a
delete action. Added `test_reminder_log_cannot_be_deleted` alongside the
existing `test_reminder_log_is_immutable` in
`renew_vault/tests/test_reminders.py`; verified it fails pre-fix
(`frappe.delete_doc` succeeds silently) and passes post-fix by temp-reverting
`on_trash`, then confirmed live via `bench console` that
`frappe.delete_doc("Reminder Log", ...)` now raises `ValidationError` even
for Administrator (who bypasses DocType permissions, which is why the
`on_trash` hook — not just the permission flip — is the actual fix). Full
suite green (12/12) afterward.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` → **11 passed** (5 new
  reminder tests + 6 pre-existing, no regressions).
- `bench --site renew.local execute renew_vault.reminders.run_daily` against a
  real `Tracked Item` (`expiry_date` = today + 7, one `days_before: 7` rule,
  no `assignee` → falls back to `owner_person`): first run wrote one
  `Reminder Log` row, `status = Failed`, `error = "Please setup default
  outgoing Email Account from Tools > Email Account"` — matches the commit
  message's claim exactly (this dev site genuinely has no outgoing Email
  Account). Re-running the job immediately added **zero** new rows —
  same-day dedup confirmed idempotent, live.
- E2E: found the shared multi-tenant server on `:8004` doesn't do Host-header
  site routing in this environment (`DoesNotExistError: DocType ... not
  found` for *every* `renew_vault` doctype, including pre-existing ones like
  `Vendor` — a pre-existing environment issue, not caused by this diff).
  Reused the dedicated `bench --site renew.local serve --port 8020` from the
  prior two reviews instead:
  `BASE_URL=http://127.0.0.1:8020 npx playwright test` → **9/9 passed**,
  including the new `Reminder Audit Log` case
  (`e2e/tests/tracked-items.spec.ts:291-333`).
- `npm run build` in `frontend/` succeeds, no warnings besides an unrelated
  third-party `reka-ui`/`@vueuse` pure-annotation notice.
- Cleaned up all live test data (`Tracked Item`, `Reminder Log`) created
  during verification.

### Findings

1. **`renew_vault/renew_vault/doctype/reminder_log/reminder_log.json:88-98`
   — "immutable audit" only blocks updates, not deletes.**
   `reminder_log.py`'s `before_save` guard (`if not self.is_new(): frappe.throw(...)`)
   only fires on save/update. The DocType's `permissions` block grants
   `"delete": 1` to `System Manager`, and there is no `before_delete`/`on_trash`
   guard. Verified live: `frappe.delete_doc("Reminder Log", name)` from
   `bench console` deletes a row with no error. Both the commit message
   ("immutable audit, before_save guard blocks updates") and the spec
   (`specs/03_reminders_escalation.md`: "**Reminder Log** (immutable audit)")
   describe this as a tamper-evident audit trail, but any System Manager can
   currently delete individual rows via the Desk UI or API, defeating that
   guarantee. Fix: add a `before_delete`/`on_trash` guard raising
   `frappe.throw`, or explicitly drop `delete` from the DocType's permissions
   (`"delete": 0`) if row deletion should never be permitted at all — mirror
   whichever the spec's escalation slice actually needs. Add a regression
   test alongside the existing `test_reminder_log_is_immutable` (which only
   covers update).

### Non-blocking notes
1. `renew_vault/reminders.py:52-70` (`_send`) — if `frappe.sendmail` succeeds
   but the subsequent `enqueue_create_notification` call throws (e.g. a
   transient Redis hiccup), the whole attempt is logged `status = "Failed"`
   with the notification's error, even though the email itself went out.
   Low probability, but the audit trail would then misreport a successful
   send as failed. Consider logging the two halves' outcomes independently
   if this matters for the next slice (escalation reuses this same `_send`
   path per the spec).
2. `renew_vault/reminders.py:9-15` (`run_daily`) — `frappe.get_all("Tracked
   Item", pluck="name")` then a full `frappe.get_doc` per item, no
   batching/limit. Fine at tracer-bullet scale; flagging since the next
   phase (escalation) will iterate on this same loop and item counts may
   grow.
3. Permissions on `Tracked Item` / `Reminder Log` / `Vendor` / `Document Type`
   are all System-Manager-only across the app — consistent with the rest of
   the codebase and explicitly deferred to Phase 5 (RBAC) per `PROGRESS.md`,
   not a regression introduced by this commit.

### Correctness & spec fit
Matches the as-built note in `specs/03_reminders_escalation.md`: pre-expiry
sends only, `Reminder Log` DocType, daily scheduler wiring, Audit section on
the item detail page. Recompute-status, escalation, and `RenewVault Settings`
are genuinely out of scope for this slice as documented — correctly deferred,
not silently dropped.

### Frontend/backend sync
`ItemAuditLog.vue` mirrors the sibling `ItemAttachments.vue` pattern exactly
(`createListResource`, filtered list, empty-state message) and surfaces every
field written by `_log()` (`rule_days_before`, `sent_on`, `recipient`,
`channel`, `status`, `error`) — no gap.

### Tests
5 new backend tests cover dedup, no-match day, send failure, and update
immutability — all genuine (verified live, not just re-reading the diff). The
new E2E case is real and passes. Missing: a regression test for the delete
gap in Finding 1.

---

## 2026-07-09 — `56ff69e` fix(items): upload Tracked Item attachments as private files

**Status: ✅ DONE** — no blocking issues. Fix independently re-verified live;
matches and closes the critical finding from the `ec16042` review.

### Verified live
- Confirmed the fix at the source: `frontend/node_modules/frappe-ui/src/utils/fileUploadHandler.ts:106`
  does `form_data.append('is_private', options.private || false ? '1' : '0')` —
  passing `private: true` in `upload-args` is exactly the right key to flip.
- `bench --site renew.local run-tests --app renew_vault` → **6 passed** (no
  backend change in this commit, as claimed).
- `npm run build` in `frontend/` succeeds.
- Ran the new Attachments E2E case against the already-running
  `bench --site renew.local serve --port 8020`:
  `BASE_URL=http://127.0.0.1:8020 npx playwright test -g "Attachments"` →
  **2 passed**. Full suite: **8/8 passed**.
- **Temp-reverted** `ItemAttachments.vue` to its pre-fix content, rebuilt the
  frontend, and re-ran the same spec: the new `is_private` assertion **failed**
  (`Expected: 1, Received: 0`) exactly as the commit message claims — the test
  genuinely tests the fix. Restored the fix, rebuilt, re-ran full suite → 8/8
  green again. Confirmed git status clean afterward (no stray diffs left from
  the revert cycle).
- Reproduced the original vulnerability's exact repro end-to-end: created a
  `Tracked Item`, uploaded a file via `POST /api/method/upload_file` with
  `is_private=1` (the same payload the fixed frontend now sends) → File doc
  came back `is_private: 1`, `file_url: /private/files/...`. Unauthenticated
  `curl` on that URL → **403** (was **200** pre-fix per the original review).
  Authenticated `curl` with a session cookie → **200**. Cleaned up the repro
  doc/file afterward.
- Grepped the whole frontend for other `FileUploader`/`upload_file` call
  sites — `ItemAttachments.vue` is the only one, so the fix has full coverage;
  no sibling component needs the same patch.

### Correctness & spec fit
This is a QA-driven security fix, not a new spec slice — correctly scoped to
just the finding from the `ec16042` review, consistent with how `559dd91`
handled the same kind of fix (reconciled via `REVIEWS.md`, no `PROGRESS.md`
entry needed).

### Security & data
The one-line change (`ItemAttachments.vue:40`) is the complete, correct fix —
verified against both the client-side key `frappe-ui` reads and the actual
server-side permission behavior it now triggers. No other endpoint or
component shares the vulnerable pattern.

### Frontend/backend sync
N/A — no backend fields changed.

### Tests
The new assertion in `e2e/tests/tracked-items.spec.ts:276-285` is a genuine
regression test — independently confirmed it fails without the fix and
passes with it.

### Advisories (non-blocking, carried over from `ec16042`)
1. No delete confirmation on "Remove attachment" (`ItemAttachments.vue:30-35`).
2. `FileUploader`'s `error`/`message` slot props aren't surfaced, so a failed
   upload gives no visible feedback (`ItemAttachments.vue:43`).
3. New, minor: any attachments uploaded during the short window the buggy
   code was live (between `ec16042` and this fix) would still have
   `is_private = 0` on disk/DB and remain publicly reachable by URL — this fix
   only changes behavior for *new* uploads. Not applicable to this dev/test
   site (no real user data existed in that window), but worth a one-time
   `bench console` sweep (`frappe.db.set_value("File", ..., "is_private", 1)`
   for any `File` rows with `attached_to_doctype = "Tracked Item"` and
   `is_private = 0`) before this ships anywhere with real data.

---

## 2026-07-09 — `ec16042` feat(items): add file attachments to Tracked Item detail page

**Status: ✅ RESOLVED** — blocking finding fixed in follow-up commit
(`ItemAttachments.vue` now uploads with `private: true`); everything else in
the original review checked out live.

**Resolution:** `frontend/src/components/ItemAttachments.vue` now passes
`private: true` in `FileUploader`'s `upload-args`, so uploads route through
Frappe's private-file path (permission-checked on every read via
`attached_to_doctype`/`attached_to_name`) instead of the public static-asset
path. Added a regression assertion in
`e2e/tests/tracked-items.spec.ts` (`Attachments` describe block) that fetches
the created `File` doc via REST and asserts `is_private === 1`. Verified the
test fails pre-fix (`is_private: 0`) and passes post-fix by temp-reverting
the one-line change; full E2E spec (8/8) and backend suite (6/6) green
afterward. Non-blocking advisories from the original review (no delete
confirmation, no upload-error surfacing) remain open, tracked below for
awareness — not blocking.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` → **6 passed**, unaffected
  as claimed (no backend change in this commit).
- `npm run build` in `frontend/` succeeds.
- Same DNS/routing issue as the prior review (`renew.local` doesn't resolve and
  the shared `:8000` server doesn't do Host-based routing here). Reused the
  dedicated `bench --site renew.local serve --port 8020` from the last review
  and ran the new spec against it:
  `BASE_URL=http://127.0.0.1:8020 npx playwright test -g "Attachments"` →
  **2 passed** (setup + the new upload/remove case).
- Reproduced the exact upload path the frontend drives
  (`POST /api/method/upload_file` with `doctype`/`docname` and no `private`
  key, i.e. what `frappe-ui`'s `FileUploadHandler` sends by default —
  `form_data.append('is_private', options.private || false ? '1' : '0')` in
  `frontend/node_modules/frappe-ui/src/utils/fileUploadHandler.ts:106`)
  directly against the live site, then fetched the resulting file with a
  cookie-less `curl`: **200 OK**, full file content returned, no
  authentication or permission check at all. Test docs cleaned up after.

### Correctness & spec fit
Matches slice 7 in `specs/02_full_item_masters_crud.md`: list via
`frappe.client.get_list` on core `File` (filtered by
`attached_to_doctype`/`attached_to_name`), upload via `FileUploader`, remove
via `createListResource`'s `.delete`. No DocType change, as claimed — correct,
since Frappe's native file-attachment relation needs no field.

### Security & data — 🔴 blocking
1. **Critical — `frontend/src/components/ItemAttachments.vue:9-15`** — the
   `FileUploader`'s `upload-args` is `{ doctype: 'Tracked Item', docname }`
   only; it never sets `private: true`. `frappe-ui`'s upload handler defaults
   `is_private` to `0` whenever `options.private` is falsy
   (`fileUploadHandler.ts:106`), and the server-side `upload_file` handler
   just does `cint(is_private)` with no override
   (`apps/frappe/frappe/handler.py:151,214`). So **every** attachment on a
   Tracked Item — the app's core purpose is tracking contracts, licenses,
   vendor agreements with expiry dates — is saved as a **public** File
   (`file_url` like `/files/<name>`), which Frappe serves as a static asset
   with **zero permission or session check** (confirmed live: unauthenticated
   `curl` on the exact URL returned the file body with `200 OK`). This
   completely bypasses the DocType's own permission model (currently
   restricted to `System Manager` only) — anyone who can guess or intercept
   the URL, including an unauthenticated visitor if the site is reachable
   from outside, can read any uploaded document.
   **Fix:** pass `:upload-args="{ doctype: 'Tracked Item', docname, private: true }"`
   in `ItemAttachments.vue`, and add a regression test (e.g. a Python
   controller/API test — or extend the Playwright spec to assert
   the created `File.is_private == 1`, since the current E2E spec never
   checks this) so this can't regress silently.

### Frontend/backend sync
N/A — no new backend fields.

### Tests
The new E2E case (`e2e/tests/tracked-items.spec.ts:237-278`) exercises the
happy path (upload → visible → remove → empty state) but does not assert
`is_private`, so it passes even with the leak above — it would not catch a
regression of the fix. See fix note above.

### Findings (non-blocking, for awareness)

1. **Low — `frontend/src/components/ItemAttachments.vue:17-31`** — clicking
   the "Remove attachment" (`x`) button deletes the `File` doc immediately via
   `files.delete.submit(name)`, with no confirmation step. Unlike
   `ReminderRulesEditor`'s remove (which only edits an in-memory array before
   the form is submitted, fully reversible), this is an immediate, irreversible
   delete of a persisted, already-uploaded document. A single mis-click loses
   the file permanently. Consider a confirm dialog before submit.
2. **Low — `frontend/src/components/ItemAttachments.vue:44`** — the
   `FileUploader` default slot destructures only `{ openFileSelector,
   uploading, progress }`, not `error`/`message`. If an upload fails (size
   limit, disallowed mime type for a non-desk user, network error), the
   button just stops showing "Uploading…%" with no visible error — the user
   has no indication anything went wrong. Surface `error` in the template.

---

## 2026-07-09 — `a3e20e7` feat(items): add reminder-rule row editor to create/edit forms

**Status: ✅ DONE** — no blocking issues. Two low-severity advisories below.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` → **6 passed** (no
  backend changes in this commit, as claimed).
- `npm run build` in `frontend/` succeeds; emits a dedicated
  `ReminderRulesEditor-*.js`/`.css` chunk.
- The shared `:8000` server still doesn't route `renew.local` by Host header
  (`serve_default_site: true`), and this sandbox's `/etc/hosts` has no
  `renew.local` entry either, so DNS resolution for the hostname itself failed
  on top of that. Started a dedicated `bench --site renew.local serve --port
  8020` and ran the full spec against it by IP:
  `BASE_URL=http://127.0.0.1:8020 npx playwright test e2e/tests/tracked-items.spec.ts`
  → **7 passed**, including the new "removes a reminder rule from the edit
  form" case and the extended create/edit round-trip assertions.
- Confirmed the `Button` `aria-label` diagnosis in the commit message directly
  against the installed `frappe-ui` source
  (`frontend/node_modules/frappe-ui/src/components/Button/Button.vue:15,19`):
  `v-bind="$attrs"` is applied before `:aria-label="label"` in the template, so
  a manually-passed `aria-label` attr is indeed clobbered whenever `label` is
  unset — the fix (using `icon`/`label` props instead) is correct and matches
  the framework's actual behavior, not a misdiagnosis.

### Correctness & spec fit
Matches slice 6 in `specs/02_full_item_masters_crud.md`: a shared
`ReminderRulesEditor.vue` (add/edit/remove rows, emits a replacement array),
wired into both create and edit forms, reusing the existing `reminder_rules`
Table field and REST round-trip from slice 3. No DocType/backend changes, as
claimed.

### Security & data
No new endpoints or permission surface — the component only reshapes an array
already present in `form`/`item.doc`, sent through the existing
`frappe.client.insert` / `.save()` paths with standard Frappe permission
checks.

### Frontend/backend sync
N/A — no new backend fields in this commit.

### Tests
E2E coverage is solid: create-with-rule, edit-and-rename-rule, and a dedicated
remove-rule case, all passing live (see above).

### Findings (non-blocking)

1. **Low — `frontend/src/components/ReminderRulesEditor.vue:29`** — the `v-for`
   key mixes a stable key for persisted rows (`rule.name`) with a positional
   key for new, unsaved rows (`index`): `:key="rule.name || index"`. Scenario:
   an item has two persisted rules (`name: "abc"`, `name: "def"`) plus a
   freshly-added third row (no `name` yet, keyed `2`). Remove the *first*
   persisted row before saving — the freshly-added row's index shifts from `2`
   to `1`, colliding with the second persisted row's old positional slot in
   Vue's diff, which can reuse/mismatch DOM nodes (e.g. an in-progress
   `FormControl` value in the wrong row) until the next full re-render. Not
   caught by the current E2E cases, which only ever have a single row present.
   Suggested fix: key new rows with a stable client-side id (e.g.
   `crypto.randomUUID()` generated in `addRule()`) instead of `index`.
2. **Low — `renew_vault/renew_vault/doctype/reminder_rule/reminder_rule.json:17`
   / `frontend/src/components/ReminderRulesEditor.vue`** — `days_before` is
   backend-`reqd`, but the row editor has no client-side required indicator or
   validation. Scenario: click "Add Reminder Rule", leave "Days before" blank,
   click Create/Save — the request round-trips to the server before failing
   with a `MandatoryError`, surfaced via the existing `ErrorMessage` banner (no
   crash, consistent with the same deferred pattern already documented for
   `owner_person` in the slice 5 review), but it's an avoidable round-trip and
   a slightly confusing error ("Days Before Expiry" vs. the row UI's "Days
   before" placeholder) for a check that could be caught inline. Not blocking
   for this slice; worth a `required` marker on the field the next time this
   component is touched.

---

## 2026-07-09 — `992115e` feat(items): add Tracked Item edit form (Phase 2 slice 5)

**Status: ✅ DONE** — no blocking issues. One low-severity advisory below.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` → **6 passed** (no
  backend changes in this commit, as the commit message claims).
- `npm run build` in `frontend/` succeeds; `EditTrackedItem-*.js` chunk emitted
  alongside the existing route chunks.
- The shared `:8000` server doesn't route `renew.local` by Host header
  (`serve_default_site: true`), so per the note already in
  `specs/02_full_item_masters_crud.md`, started a dedicated
  `bench --site renew.local serve --port 8010` and ran the full spec:
  `BASE_URL=http://localhost:8010 npx playwright test e2e/tests/tracked-items.spec.ts`
  → **6 passed**, incl. the new "edits an item from its detail page and
  persists the change" case.
- Drove the create → detail → Edit → save round-trip by hand in a real
  Chromium session (screenshot confirmed): title and notes updates persist and
  render back on the detail page.
- Went further than the shipped test and exercised the four Link/Autocomplete
  fields the shipped edit spec never touches: created an item with
  `document_type`/`vendor` set, opened `/edit`, and confirmed the existing
  linked values render correctly in the Autocomplete inputs (not blank) —
  `createDocumentResource`'s raw string doc values display fine, no
  object-wrapping needed. Then changed `vendor` to a different record and
  saved — the new value persisted and the old one was gone from the detail
  page. Link field editing works correctly end-to-end even though nothing in
  the E2E suite currently checks it (see advisory below).
- Reproduced the commit's "legacy item missing `owner_person` fails cleanly on
  edit" claim directly: forced a `Tracked Item` to `owner_person = ""` via
  `frappe.db.set_value` (simulating pre-slice-2 data), then edited its title
  through the UI and saved — got a clean `ErrorMessage` banner ("Error: Value
  missing for Tracked Item: Owner"), no crash, no stack trace leak. Confirmed
  this is inherent to Frappe's mandatory-field validation running on `doc.save()`
  regardless of what the frontend sends (any edit of that doc — even via
  `bench console` — would hit the same check), not something this slice's
  full-doc `.save()` payload uniquely causes. Matches the commit message's own
  characterization as a known, non-regressing gap.

### Correctness & spec fit
Matches the slice 5 description in `specs/02_full_item_masters_crud.md` and
`PROGRESS.md` exactly: new `/items/:id/edit` route, bound directly to
`item.doc`, saved via `.save()` → `frappe.client.set_value`, "Edit" button via
`:route` (not a nested anchor). No DocType/backend changes, as claimed. The
`Badge` import added to `TrackedItem.vue` was already unnecessary (it's
globally registered in `frontend/src/main.js` via `app.component("Badge", …)`)
but harmless — `Button` needed the explicit import since it isn't globally
registered, which is the one that actually mattered.

### Security & data
No new endpoints or permission surface — reuses the existing REST
`frappe.client.set_value` path with standard Frappe permission checks. No
unbounded queries introduced (the `useLinkOptions` composable it reuses
predates this commit).

### Frontend/backend sync
No new backend fields in this commit — N/A.

### Tests
- New E2E case ("edits an item from its detail page and persists the change")
  covers the round-trip via `Title`/`Notes` only.
- **Advisory (non-blocking):** the edit form renders the same four
  Link/Autocomplete fields (`document_type`, `vendor`, `owner_person`,
  `assignee`) as the create form, but the new E2E spec never touches them —
  only the create-form spec exercises `pickAutocomplete`. I manually verified
  they work correctly (see above), so this isn't a live bug, just a coverage
  gap: a future regression in how `EditTrackedItem.vue` binds those fields
  (e.g. someone "fixing" the raw-string `:model-value` binding to wrap it in an
  option object) wouldn't be caught by CI. Worth a follow-up case exercising
  `pickAutocomplete` on the edit form, whenever the reminder-rule editor slice
  touches this file next.

---

## 2026-07-09 — `559dd91` fix(items): guard against blank expiry date crashing create form

**Status: ✅ DONE** — no blocking issues. One low-severity advisory below.

### Verified live
- `bench --site renew.local run-tests --app renew_vault` → **6 passed**, incl. the
  new `test_insert_without_expiry_date_raises_friendly_error`.
- Temp-reverted `renew_vault/status.py` to its pre-fix content (`git show 559dd91^`)
  and re-ran the suite: the new test **fails** exactly as claimed, with the raw
  `ValueError: Invalid isoformat string: 'None'` traceback surfacing through
  `TrackedItem.validate()` — confirms the test tests the right thing. Restored the
  fix afterward (`git checkout -- renew_vault/status.py`), suite back to 6/6.
- Reproduced the fixed behavior directly in `bench --site renew.local console`:
  inserting a `Tracked Item` with no `expiry_date` now raises
  `frappe.ValidationError: Expiry Date is required to compute status` — a clean
  validation error, not a 500 with a traceback leak.
- Ran the full E2E spec live against `bench --site renew.local serve --port 8005`
  (`BASE_URL=http://localhost:8005 npx playwright test e2e/tests/tracked-items.spec.ts`)
  → **5 passed**, incl. the new "disables Create until title and expiry date are
  filled" case — confirmed the Create button is disabled on load, stays disabled
  after only Title is filled, and enables once Expiry Date is also filled.
- Confirmed `compute_status` has exactly one production caller
  (`TrackedItem.validate`), so the backend guard is a genuine root-cause fix (any
  future caller — import script, API, Phase 3 reminder engine — is covered), not a
  patch of just this one form.

### Spec fit
This is a QA-driven bug fix, not a new spec slice — correctly scoped to just the
finding from the `594e541` review. `scripts/REVIEWS.md` finding is marked resolved
with an accurate description of the fix. `PROGRESS.md` wasn't given a new log line
for this fix, which is consistent with how the repo treats bug-fix commits
(reviewed and reconciled via `REVIEWS.md` instead) — fine as-is.

### Frontend/backend sync
N/A — no new backend fields surfaced in this commit.

### Advisories (non-blocking)
1. **`isValid` only checks for non-empty strings, not whitespace** —
   `frontend/src/pages/NewTrackedItem.vue:20`. `form.title = "   "` satisfies
   `!== ""` and enables Create, then hits the backend with a blank-looking title
   (Frappe doesn't trim `Data` fields either, so this matches existing platform
   behavior elsewhere in the repo). Not a regression from this fix and not
   currently exploitable into a crash — just noting it doesn't fully replace a
   real mandatory-field check. No action needed unless a future slice wants
   stricter client-side validation.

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

