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
