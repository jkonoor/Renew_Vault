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
- **Tracked Item** — enable the `Cancelled` value in `status`; `compute_status`
  already treats it as sticky.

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
