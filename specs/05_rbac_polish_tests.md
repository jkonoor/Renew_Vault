# Phase 5: RBAC, Polish, Tests

Date: 2026-07-07
Status: **Draft**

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
