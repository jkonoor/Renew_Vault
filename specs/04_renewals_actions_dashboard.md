# Phase 4: Renewals, Actions, Dashboard

Date: 2026-07-07
Status: **Draft**

## Goal

Close the lifecycle loop: users can **renew** an item (new expiry + audit trail)
or **cancel** it (sticky, stops reminders), and a dashboard surfaces what needs
attention. This is what makes Phase 3's escalation stop.

## Product Outcome

- Renewing an item records the old→new expiry in an immutable history, updates the
  expiry, and recomputes status back to Active.
- Cancelling an item sets a sticky `Cancelled` status that the daily job skips.
- The item detail shows a **Renewals** history tab.
- A dashboard shows status counts (Active / Expiring Soon / Expired / Cancelled /
  Total) and a "Needs attention" list (Expiring Soon + Expired).

## Non-Goals

- RBAC / per-user filtering (Phase 5) — dashboard shows all items for now.
- Manager-only settings gating (Phase 5).

## Design (per layer)

### DocTypes
- **Renewal History** (immutable) — `tracked_item` (Link, reqd), `old_expiry`
  (Date), `new_expiry` (Date), `renewed_by` (Link → User), `renewed_on`
  (Datetime), `attachment` (Attach). Read-only after create.
- **Tracked Item** — enable the `Cancelled` value in `status`. Add a
  `current_status=None` kwarg to `compute_status` (final signature
  `compute_status(expiry_date, today, expiring_soon_days=30, current_status=None)`);
  it short-circuits `Cancelled` (sticky) before the date branches. Backward
  compatible — existing Phase 1/3 call sites and tests are unaffected.

### Backend
- `Tracked Item` doc methods: `renew(new_expiry, attachment=None)` writes a
  Renewal History row, sets `expiry_date`, recomputes status; `cancel()` sets
  `status = Cancelled`.
- `api/actions.py` — thin `@frappe.whitelist` wrappers: `renew(item, new_expiry,
  attachment)` and `cancel(item)` → permission check → call the doc method.
- `api/dashboard.py` — `@frappe.whitelist` returning status counts + needs-attention
  rows via `frappe.qb` (aggregate, not expressible as a plain list filter).

### Frontend
- Item detail: **Renew** (Dialog: new expiry + optional attachment) and **Cancel**
  (confirm) actions; **Renewals** tab lists Renewal History for the item.
- `/` Dashboard: count cards (colors: Active=green, Expiring Soon=amber,
  Expired=red, Cancelled=grey) + needs-attention list, from `api/dashboard.py`.

## Verification

1. Renew an expired item with a future date → Renewal History row (old→new),
   status back to Active, escalation stops on next `run_daily`.
2. Cancel an item → status sticks to `Cancelled`; `run_daily` skips it; re-saving
   doesn't flip it back.
3. Dashboard counts match the underlying data; needs-attention lists the right items.
4. `bench --site renew.local run-tests --app renew_vault` — renew/cancel +
   sticky-cancel tests.

## Definition of Done

Users can renew and cancel; history is recorded; the daily cycle stops
accordingly; the dashboard reflects reality. Next: lock it down with RBAC + polish.

## As Built — Slice 1 (Cancel action)

- `status.compute_status` gained the `current_status=None` kwarg exactly as
  designed above; `Tracked Item.validate()` passes its own `self.status`.
- `TrackedItem.cancel()` is a `@frappe.whitelist()` doc method that sets
  `status = "Cancelled"` and saves directly — no `api/actions.py` wrapper.
  Deviation from the design above: frappe-ui's `createDocumentResource`
  already exposes whitelisted doc methods via `whitelistedMethods`, so the
  thin API wrapper layer added nothing for this one no-argument action.
  `api/actions.py` is deferred to the **renew** slice, which does need a
  permission check ahead of an argument-taking call.
- `reminders.run_daily()` now filters `status != Cancelled` before sending,
  in addition to `compute_status`'s sticky short-circuit — belt and braces
  so a cancelled item is never touched by the loop at all.
- Frontend: a red "Cancel" button next to "Edit" on the item detail page,
  hidden once `status === "Cancelled"`; grey Badge theme added for the new
  status value.
- Renewal History DocType, `renew()`, and the dashboard are not part of this
  slice — carried forward to the next iteration.

### QA follow-up (2026-07-10)

- The design's "**Cancel** (confirm)" was implemented as a plain click in
  the first pass; QA flagged the missing confirmation as a real deviation
  (sticky + read-only status means a misclick needs backend access to
  undo). Fixed: the button now calls `confirmCancel()`, gated behind a
  native `confirm()`.
- QA also caught the new E2E test seeding its item exactly on the
  `expiring_soon_days` boundary (30 days out, inclusive comparison in
  `status.py`), so it would never have actually rendered `Active`. Fixed by
  seeding 90 days out; added a companion case covering the dialog-dismiss
  path.

## As Built — Slice 2 (Renew action)

- **Renewal History** DocType added (immutable — `before_save`/`on_trash`
  throw after creation, mirroring `Reminder Log`'s pattern exactly):
  `tracked_item`, `old_expiry`, `new_expiry`, `renewed_by`, `renewed_on`,
  `attachment`.
- `TrackedItem.renew(new_expiry, attachment=None)` — inserts the Renewal
  History row, then sets `expiry_date` and saves (status recomputes via the
  existing `validate()` hook, since `current_status` at that point is the
  pre-renewal status, not `Cancelled`).
- Deviation from the design: **no `api/actions.py` wrapper**, reversing the
  plan noted in slice 1. The `frappe-app-dev` skill's API reference
  explicitly flags "don't wrap a doc-scoped whitelisted method in a
  standalone API" as an anti-pattern, and `Document.save()` already runs
  Frappe's standard write-permission check — the same mechanism `cancel()`
  already relies on. A wrapper would have added a layer with no new
  behavior.
- Frontend: a green "Renew" button (hidden once `Cancelled`) opens a Dialog
  (new expiry date, required + an optional file attachment uploaded via the
  existing `FileUploader` pattern against the Tracked Item, whose URL is
  passed straight through as the `attachment` string). A new **Renewals**
  section (`RenewalHistory.vue`, modeled on `ItemAuditLog.vue`) lists the
  item's renewal rows; it force-remounts (`:key`) after a successful renew
  since the list resource has no other reload hook wired to the dialog.
- 2 new backend tests (temp-revert-verified: both fail with
  `AttributeError` before the method exists) — 28/28 backend tests green.
  1 new E2E case, `yarn build` clean.
- **Sandbox environment finding**: the long-standing "renew.local doesn't
  resolve, so live/E2E verification is blocked" note in earlier slices had
  a second, more specific cause beyond DNS — `common_site_config.json`'s
  `default_site: v16.local` means the bench dev server on ports 8000/8004
  (started without `--site`) is pinned to `v16.local` for *every* request
  regardless of the `Host` header, so `renew_vault`'s routes 404 there even
  with a working `/etc/hosts` entry. Running `bench --site renew.local
  serve --port <free-port>` pins that process to the right site instead, so
  hitting `http://127.0.0.1:<port>` directly serves `renew_vault` correctly
  with no DNS/hosts changes needed at all. Used this to browser-verify the
  Renew flow (screenshots) and to run the **full** `tracked-items.spec.ts`
  suite live for the first time in this sandbox (11/12 passed).
- **Pre-existing bug found, not fixed (out of scope for this slice)**: the
  1 failing test — `Edit Tracked Item > removes a reminder rule from the
  edit form` — reproduces identically against the unmodified `44119a0`
  code (verified via `git stash`), so it predates this slice. The failure
  screenshot shows a blank page after the edit-form Save navigates back to
  the detail page. Needs its own investigation in a future iteration.
- Dashboard (status counts + needs-attention list) remains for the next
  slice.

## As Built — Slice 3 (Dashboard)

- `renew_vault/api/dashboard.py` — a plain `@frappe.whitelist()` function
  `get_summary()` (not a doc method, so no `api/actions.py`-style wrapper
  question applies), aggregating status counts via one `frappe.qb`
  `groupby` query and listing `Expiring Soon` + `Expired` items
  (`needs_attention`) via `frappe.get_all`, ordered by `expiry_date`.
- Deviation from the design: the dashboard lives at **`/dashboard`**, not
  `/` — the root route has been the Tracked Items list since Phase 1, and
  every existing page/E2E spec/bookmark assumes that. Repointing `/` would
  be a routing refactor bundled into a feature slice, not the thinnest
  tracer bullet. Linked from a new "Dashboard" button on the list header,
  matching the existing "Settings" button pattern exactly.
- Frontend: `Dashboard.vue` — five count cards (Total + one per status,
  reusing the same `STATUS_THEME` Badge colors as the list/detail pages)
  and a Needs Attention list linking back into each item's detail page.
- 1 new backend test (`test_dashboard.py`, diffs counts against a baseline
  `get_summary()` call rather than asserting absolute numbers, since the
  dev site already carries data from prior manual/E2E verification runs) —
  30/30 backend tests green. 1 new E2E spec (`dashboard.spec.ts`) — 13/14
  E2E green (the 1 failure is the pre-existing `removes a reminder rule`
  bug noted in slice 2, unrelated to this change). `yarn build` clean.
  Real-browser screenshot verified against the live site (Playwright
  `chromium`, no console errors) — `chromium-cli` was unavailable in this
  sandbox, consistent with the environment gaps noted throughout Phase 4.
  **Phase 4 complete.**
