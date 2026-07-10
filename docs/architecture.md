# Architecture

## Overview

- Backend app lives in `renew_vault/` (Frappe app, Python). Follows the standard Frappe pattern (same as `apps/wiki`): logic lives on DocType controllers, whitelisted `api/*.py` modules stay thin, and `frappe.db` / `frappe.get_doc` / `frappe.qb` is the data-access layer. No repository or service layer.
- One exception: `status.py`, a pure DB-free helper shared by the controller and the daily job (so it is unit-testable in isolation).
- Frontend SPA lives in `frontend/` (Vue + Frappe UI) and is served at `/renew_vault`.
- Status and reminders are driven by a single idempotent daily scheduler job; the Reminder Log is the dedup source of truth.

This describes the **target** state. It is built incrementally in phases — see the
roadmap in `docs/implementation-plan.md` and progress in `PROGRESS.md`. Component →
phase: Tracked Item + `status.py` + SPA list = P1; masters + Reminder Rule child +
CRUD UI = P2; Reminder Log + `reminders.run_daily()` + Settings = P3; Renewal History

- renew/cancel + dashboard = P4; RBAC/permissions/fixtures + polish = P5.

## DocTypes 

Source of truth for schema is `renew_vault/**/doctype/**/**/*.json`.

- Tracked Item (`renew_vault/doctype/tracked_item/tracked_item.json`)
  - Hub doctype: a document under lifecycle management (title, `document_type`, `vendor`, `owner_person`, `assignee`, `issue_date`, `expiry_date`).
  - `status` (Active / Expiring Soon / Expired / Cancelled) is read-only, set by code.
  - Holds `reminder_rules` child rows.
- Reminder Rule (`renew_vault/doctype/reminder_rule/reminder_rule.json`)
  - Child table (`istable`) on Tracked Item: `days_before`, optional `label`.
- Renewal History (`renew_vault/doctype/renewal_history/renewal_history.json`)
  - Immutable record of a renewal (`old_expiry` → `new_expiry`, `renewed_by`, `renewed_on`, `attachment`). Links to `Tracked Item`.
- Reminder Log (`renew_vault/doctype/reminder_log/reminder_log.json`)
  - Immutable audit of every send attempt (`rule_days_before` nullable = escalation, `sent_on`, `recipient`, `channel`, `status`, `error`). Links to `Tracked Item`; also the dedup key for the daily job.
- Document Type (`renew_vault/doctype/document_type/document_type.json`)
  - Link master: `title`.
- Vendor (`renew_vault/doctype/vendor/vendor.json`)
  - Link master: `title`, optional `contact_email`.
- RenewVault Settings (`renew_vault/doctype/renewvault_settings/renewvault_settings.json`)
  - Single doctype: `expiring_soon_days` (default 30), `escalation_interval` (default 7), optional email template.

External DocTypes referenced by links:

- `User` (`owner_person`, `assignee`, `renewed_by`, recipients).

## Backend (Frappe pattern, per `apps/wiki`)

Business logic lives on the DocType controllers; `api/*.py` are thin whitelisted
wrappers (permission check → call a doc method); reads use `frappe.qb` /
`frappe.get_all` inline. No repository or service directory.

- `doctype/tracked_item/tracked_item.py` — controller. `validate()` recomputes
`status` via `renew_vault.status.compute_status`; `renew(new_expiry, attachment)`
and `cancel()` doc methods write Renewal History / set status. `Cancelled` is sticky.
- `renew_vault/status.py` — the one shared helper: pure
`compute_status(expiry_date, today, expiring_soon_days=30, current_status=None) -> str`,
reused by the controller and the daily job. Scalars only (no `settings`/doc objects)
so it stays unit-testable; the caller sources `expiring_soon_days` from Settings and
`current_status` gives sticky `Cancelled`. Carries an `assert`-based `__main__` self-check.
- `renew_vault/reminders.py` — `run_daily()` scheduler entry (`scheduler_events["daily"]`):
recompute status, fire pre-expiry reminders per rule, escalate expired items every
`escalation_interval` days, write a Reminder Log per attempt. Idempotent via
Reminder Log dedup. Reads via `frappe.qb` inline.
- `api/` — `@frappe.whitelist` entrypoints only: `dashboard.py` (aggregates via
`frappe.qb`), `actions.py` (`renew`, `cancel` → the Tracked Item doc methods).
Plain CRUD/list goes through DocType REST + frappe-ui `createListResource`, not
a custom endpoint.
- `permissions.py` — `permission_query_conditions` + `has_permission` for Tracked
Item (own/assigned for `RenewVault User`, all for `RenewVault Manager`). Roles +
perms shipped as fixtures.

## Frontend (Frappe UI)

- SPA is initialized in `frontend/src/main.js` (`setConfig('resourceFetcher', frappeRequest)`, `app.use(FrappeUI)`, pinia, router) and wrapped in `frontend/src/App.vue`.
- Data layer prefers `createResource` / `createListResource` against DocType REST, with custom `api/` endpoints only for aggregates and renew/cancel.
- Compiled assets are referenced by `renew_vault/www/renew_vault.html`.
- Pages (vue-router): `/` dashboard (status counts + needs-attention), `/items` list (search/filter/sort), `/items/:id` detail (Renewals / Reminders / Audit tabs, renew + cancel), `/items/new` create/edit, `/settings` (Manager only).
- Status colors: Active=green, Expiring Soon=amber, Expired=red, Cancelled=grey.

## Web Route Rendering

- `/renew_vault` route uses the Vue SPA entry point:
  - `renew_vault/www/renew_vault.html` loads the built frontend assets and injects boot data.
  - `renew_vault/www/renew_vault.py` provides the boot context (permission check, CSRF token, site info; `get_context_for_dev` for dev boot).
  - `hooks.py`: `website_route_rules = [{"from_route": "/renew_vault/<path:app_path>", "to_route": "renew_vault"}]`.

