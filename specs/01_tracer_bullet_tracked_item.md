# Tracer Bullet 1: Tracked Item, end to end

Date: 2026-07-07
Status: **Draft**

## Goal

Prove the whole stack with the thinnest possible vertical slice: create a
**Tracked Item** with an expiry date, have its **status** computed by a service,
and see it rendered in the **frappe-ui SPA** at `/renew_vault`.

This is a tracer bullet — one round trip through every layer (DocType
controller → shared helper → SPA over DocType REST), so the architecture is
validated before any reminders, escalation, renewal history, or RBAC are built.

Backend follows the standard Frappe pattern (same as `apps/wiki`): logic on the
controller, `frappe.db` / `frappe.qb` as the data layer, no repository or
service layer. The one carve-out is `status.py`, a pure helper (shared by the
controller and — later — the daily job, and unit-testable on its own).

## Product Outcome

- Admin can create a Tracked Item (title + expiry date) in Desk.
- On save, its `status` is set automatically (Active / Expiring Soon / Expired).
- Visiting `/renew_vault` shows a list of Tracked Items with title, expiry, and a
  colored status badge.

## Non-Goals (deferred to later bullets)

- Reminders, escalation, the daily scheduler job, Reminder Log.
- Renewal History, renew/cancel actions.
- Reminder Rule child table, Document Type / Vendor masters.
- RBAC (`RenewVault User` / `Manager`, permission query conditions).
- Create/edit from the SPA, filters, search, dashboard aggregates.
- `Cancelled` status (needs the sticky rule + actions — later).

## Design (per layer)

### DocType — `Tracked Item`
Minimal fields only:
- `title` (Data, reqd)
- `expiry_date` (Date, reqd)
- `status` (Select: Active / Expiring Soon / Expired; read-only, set by code)

Reserved-name guard: no `owner` field (Frappe owns it) — `owner_person` and the
rest arrive in a later bullet.

### Helper — `renew_vault/status.py`
Pure function, no DB (the one shared module — not a service layer):
```python
def compute_status(expiry_date, today, expiring_soon_days=30) -> str
```
- `expiry_date < today` → `"Expired"`
- `expiry_date <= today + expiring_soon_days` → `"Expiring Soon"`
- else → `"Active"`

`expiring_soon_days` is a plain default for now (RenewVault Settings lands with
reminders). Leaves an `assert`-based `__main__` self-check covering the three
branches.

### Controller — `doctype/tracked_item/tracked_item.py`
`validate()` → `self.status = compute_status(self.expiry_date, frappe.utils.today())`.
Logic lives here, on the doc — no service wrapper.

### Web / SPA
- `www/renew_vault.py` + `www/renew_vault.html` — boot the SPA (copy crm/wiki
  `www` entry: permission check → boot context, `get_context_for_dev`).
- `hooks.py`: `website_route_rules = [{"from_route": "/renew_vault/<path:app_path>", "to_route": "renew_vault"}]`.
- `frontend/` — one page: `createListResource` on Tracked Item over DocType REST
  (fields: title, expiry_date, status), rendered as a `ListView` with a status
  `Badge` (Active=green, Expiring Soon=amber, Expired=red). No custom list
  endpoint — REST is enough for this slice.

## Verification

1. **Helper check**: `python renew_vault/renew_vault/status.py` — asserts pass.
2. **Backend**: `bench --site renew.local migrate`; create a Tracked Item with
   `expiry_date = today + 7` → `status == "Expiring Soon"`; `today - 1` →
   `"Expired"`; `today + 60` → `"Active"`.
3. **SPA**: `cd frontend && yarn && yarn dev`; open `/renew_vault` → the item
   appears with the right badge. One recorded pass via the `run`/browser tools.
4. `bench --site renew.local run-tests --app renew_vault` for the controller +
   service test.

## Definition of Done

`/renew_vault` lists Tracked Items with a correct, code-computed status badge,
and the service self-check + backend test pass. Next bullet: reminder rules +
the daily job.
