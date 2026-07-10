# RenewVault — Implementation Plan

## Context

Build **RenewVault**, a self-hosted document-lifecycle app: register documents with expiry dates, auto-track status, fire reminder + escalation emails until action is taken, and keep an immutable audit + renewal history. Users own/are-assigned documents and only see their own; managers see all. Frontend is a **frappe-ui Vue SPA** (the only user surface); Frappe Desk stays for admins only.

This is a new Frappe app built on the existing bench. Scope = **full spec** (all entities, escalation, renewal history, audit, dashboard, search, RBAC) in the first build.

### Environment facts (verified)

- **Bench:** `/home/joshy/innogenio/frappe-bench-v16/` → app at `apps/renew_vault` (already scaffolded).
- **Frappe 16** (16.25.0). Target v16 APIs.
- **Frontend reference:** `apps/`wiki
- **Backend layering reference:** `apps/wiki , apps/frappe`
- Site to install on: `**renew.local`** (dev site with `developer_mode`).

---

## Confirmed decisions


| Decision    | Choice                                                                                                                                                                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| v1 scope    | Full spec                                                                                                                                                                             |
| Data model  | Tracked Item hub; reminder rules = child table; Renewal History + Reminder Log = own DocTypes; Document Type + Vendor = Link masters                                                  |
| Status      | Stored field, recomputed daily + on save; `Expiring Soon` threshold from settings; `Cancelled` manual/sticky                                                                          |
| Reminders   | Same daily job. Pre-expiry: each rule fires once on `expiry - days_before` (deduped via Reminder Log). Post-expiry: escalate every `escalation_interval` days until renewed/cancelled |
| Channels    | `frappe.sendmail` + built-in Notification Log (bell); every attempt → Reminder Log                                                                                                    |
| Recipient   | assignee, owner for escallation                                                                                                                                                       |
| Permissions | Roles `RenewVault User` (own/assigned via `permission_query_conditions`) + `RenewVault Manager` (all)                                                                                 |
| Frontend    | frappe-ui SPA is the only user surface; DocTypes locked from Desk for non-admins                                                                                                      |


---

## Implementation roadmap (phases)

Built as **tracer bullets** — each phase is a thin vertical slice through every
layer that ships and verifies on its own, then the next phase layers on. The
sections below (Data model, Backend, Frontend) are the full-system reference the
phases draw from. Each phase gets its own spec in `specs/`; progress tracked in
`PROGRESS.md`.

| Phase | Spec | Scope (deliverable) |
|---|---|---|
| **1 — Tracer bullet** | `specs/01_tracer_bullet_tracked_item.md` | Tracked Item (title, expiry_date, computed status) + `status.py` helper + SPA list with status badge at `/renew_vault`. Proves DocType → controller → helper → SPA-over-REST end to end. |
| **2 — Full item + masters + CRUD** | `specs/02_full_item_masters_crud.md` | Expand Tracked Item (owner_person, assignee, document_type, vendor, issue_date, notes, attachments, `reminder_rules` child); Document Type + Vendor masters; Reminder Rule child table. SPA create/edit form + detail (info only). CRUD via DocType REST. Still no reminders. |
| **3 — Reminders + escalation** | `specs/03_reminders_escalation.md` | RenewVault Settings (single); Reminder Log doctype; `reminders.run_daily()` daily job (status recompute + pre-expiry + escalation) with Reminder Log dedup; `frappe.sendmail` + Notification Log. Audit tab shows Reminder Log. Verified via `bench execute`. |
| **4 — Renewals + actions + dashboard** | `specs/04_renewals_actions_dashboard.md` | Renewal History doctype; `renew()` / `cancel()` doc methods + `api/actions.py`; `Cancelled` sticky; detail-page Renewals/Audit tabs; `api/dashboard.py` aggregates + dashboard cards + needs-attention list. |
| **5 — RBAC + polish + tests** | `specs/05_rbac_polish_tests.md` | Roles `RenewVault User` / `Manager`; `permission_query_conditions` + `has_permission`; fixtures; Settings page (Manager only); list filters/search; `ui-design` polish; controller/unit tests + Playwright e2e. |

Rule of thumb: don't build a doctype, field, endpoint, or role before the phase
that first needs it. Everything below is the target; the phase table decides when.

---

## Data model (DocTypes)

**Tracked Item** (`autoname` field-based, e.g. `naming_series` or by `title`)

- `title` (Data, reqd), `document_type` (Link → Document Type), `vendor` (Link → Vendor)
- `owner_person` (Link → User, reqd), `assignee` (Link → User) — note: don't use reserved `owner`; use `owner_person`
- `issue_date` (Date), `expiry_date` (Date, reqd)
- `status` (Select: Active / Expiring Soon / Expired / Cancelled; read-only, set by code)
- `notes` (Text), attachments via standard `attach` field(s) or the File sidebar
- `reminder_rules` (Table → **Reminder Rule**)

**Reminder Rule** (child, `istable`)

- `days_before` (Int, reqd), `label` (Data, optional)

**Renewal History** (own DocType, immutable after submit or via read-only fields)

- `tracked_item` (Link → Tracked Item, reqd), `old_expiry` (Date), `new_expiry` (Date), `renewed_by` (Link → User), `renewed_on` (Datetime), `attachment` (Attach)

**Reminder Log** (own DocType, immutable audit)

- `tracked_item` (Link), `rule_days_before` (Int, nullable — null = escalation), `sent_on` (Datetime), `recipient` (Data/Link User), `channel` (Select: Email / In-App), `status` (Select: Success / Failed), `error` (Small Text)
- Used for **dedup**: "already sent rule R for item I on date D?"

**Document Type** (master) — `title` (Data). **Vendor** (master) — `title`, optional `contact_email`.

**RenewVault Settings** (Single DocType)

- `expiring_soon_days` (Int, default 30), `escalation_interval` (Int, default 7), optional `email_template` link.

---

## Backend

Scaffold: already created via `bench new-app renew_vault`; install with `bench --site renew.local install-app renew_vault`. Follow `frappe-app-dev` skill `references/new-app.md`.

Module: `renew_vault`. Follows the **standard Frappe pattern** (same as `apps/wiki`):
logic on DocType controllers, thin `api/*.py` whitelisted wrappers, `frappe.db` /
`frappe.qb` as the data layer. **No `services/` or `repositories/`** — the ORM is the
data layer. One carve-out: `status.py`, a pure DB-free helper shared by the controller
and the daily job.

```
apps/renew_vault/renew_vault/
  hooks.py, modules.txt
  renew_vault/doctype/{tracked_item,reminder_rule,renewal_history,reminder_log,document_type,vendor,renewvault_settings}/
  renew_vault/status.py      pure compute_status() helper (+ __main__ self-check)
  renew_vault/reminders.py   run_daily() scheduler entry
  api/                       dashboard.py, actions.py   (@frappe.whitelist only; CRUD via DocType REST)
  permissions.py             permission_query_conditions + has_permission
  www/renew_vault.py + renew_vault.html (built)
  fixtures/                  roles + custom perms (Role: RenewVault User/Manager)
```

**Controllers & helper**

- `doctype/tracked_item/tracked_item.py`: `validate()` recomputes `status` via
  `renew_vault.status.compute_status(...)` and guards `Cancelled` sticky; `renew(...)`
  and `cancel()` are **doc methods** (logic lives on the doc, no service wrapper).
- `renew_vault/status.py`: pure
  `compute_status(expiry_date, today, expiring_soon_days=30, current_status=None) -> str`,
  reused by controller and daily job (scalars only — no `settings`/doc objects).
  **Leaves a self-check** (`assert`-based `__main__`) covering the three date branches
  + sticky-cancel.

**Scheduler** (`hooks.py` `scheduler_events["daily"]`) → `renew_vault.reminders.run_daily()`:

1. Recompute status for all non-cancelled items (bulk `frappe.qb` read).
2. Pre-expiry: for each item × rule, if `today == expiry - days_before` and no Reminder Log row for (item, days_before, today) → `send()`.
3. Post-expiry escalation: for each `Expired` non-cancelled item, if `(today - expiry) % escalation_interval == 0` → `send()` (log with `rule_days_before = null`).
4. `send()` = resolve recipient (assignee or owner) → `frappe.sendmail` + `frappe.publish`/Notification Log → write Reminder Log (Success/Failed + error). Wrap each item in try/except so one failure doesn't abort the job.

- Idempotent by design (Reminder Log dedup) so a re-run same day is safe.

**Renewal action** (`api/actions.py` `renew(item, new_expiry, attachment)`): thin wrapper
→ calls the Tracked Item `renew()` doc method (writes Renewal History row old→new, sets
`expiry_date`, recomputes status). `cancel(item)` → the `cancel()` doc method sets
`status = Cancelled`.

**Permissions** (`hooks.py`):

```python
permission_query_conditions = {"Tracked Item": "renew_vault.permissions.tracked_item_query"}
has_permission = {"Tracked Item": "renew_vault.permissions.tracked_item_has_permission"}
```

`tracked_item_query(user)` → Managers/System Manager: `""`; Users: ``owner_person`=%(user)s OR `assignee`=%(user)s`. `has_permission` mirrors per-doc. Masters readable by all authenticated. Ship roles + DocType perms as **fixtures** so install is reproducible.

---

## Frontend (frappe-ui SPA)

Copy  wiki's setup, use ui frappe skills(no vendored frappe-ui, no PWA unless wanted):

```
apps/renewvault/
  package.json            # dev/build scripts delegate to frontend/  (copy crm root)
  frontend/
    index.html            # mounts #app, loads /src/main.js
    vite.config.js        # frappeui({frappeProxy, lucideIcons, jinjaBootData,
                          #   buildConfig:{ indexHtmlPath:'../renewvault/www/renewvault.html', emptyOutDir:true }})
                          # import frappeui from 'frappe-ui/vite'  (npm, no local-vendored branch)
    package.json          # frappe-ui, vue, vue-router, pinia, tailwind, @vitejs/plugin-vue, vite
    tailwind.config.js, postcss.config.js
    src/ main.js, App.vue, router.js, pages/, components/, data/
```

`main.js`: `setConfig('resourceFetcher', frappeRequest)`, `app.use(FrappeUI)`, pinia, router; dev boot via `/api/method/renewvault.www.renewvault.get_context_for_dev` (mirror crm.py exactly).

`www/renewvault.py`: copy `crm.py` — `get_context()` (permission check → boot), `get_context_for_dev()`, `get_boot()` with `default_route="/renewvault"`.

`hooks.py`: `website_route_rules = [{"from_route": "/renewvault/<path:app_path>", "to_route": "renewvault"}]`.

**SPA pages** (vue-router):

- `/` **Dashboard** — status count cards (Active / Expiring Soon / Expired / Cancelled / Total) + "Needs attention" list. Data from `api/dashboard.py`.
- `/items` **List** — search (title/vendor), filters (type/status/owner/assignee/vendor), sort by expiry. Backed by `repositories` via `api/items.py` (or frappe-ui `createListResource` on Tracked Item).
- `/items/:id` **Detail** — info + tabs: Renewals (Renewal History), Reminders (rules), Audit (Reminder Log). Renew / Cancel actions.
- `/items/new` **Create/Edit** — form with reminder-rule child rows.
- `/settings` **Settings** — threshold + escalation interval (Manager only).

Use frappe-ui components (`ListView`, `Button`, `FormControl`, `Dialog`, `Badge` for status). Apply the `**ui-design` skill** for layout/hierarchy/spacing; status colors: Active=green, Expiring Soon=amber, Expired=red, Cancelled=grey.

Data layer: prefer frappe-ui `createResource`/`createListResource` hitting DocType REST + the few custom `@frappe.whitelist` endpoints (dashboard aggregates, renew/cancel). Avoid hand-rolling a fetch layer.

---

## Build & run

- Backend: `bench --site <site> migrate` (creates DocType tables), restart.
- Frontend dev: `cd apps/renewvault/frontend && yarn && yarn dev` (needs `developer_mode` on site + `bench start` running for proxy).
- Frontend prod: `yarn build` → writes `renewvault.html` + assets; serve at `/renewvault`.

## Verification

1. **Status unit check**: run `python renew_vault/status.py` self-check (assert the 3 date branches + sticky cancel).
2. **Reminder engine**: create a Tracked Item with `expiry = today + 7` and a `days_before=7` rule; run `bench --site <site> execute renew_vault.reminders.run_daily`; assert one Reminder Log row + email in the dev mail log; re-run same day → **no** second row (dedup). Set `expiry = today - escalation_interval`; run → escalation row logged.
3. **Permissions**: as a `RenewVault User`, list shows only own/assigned items; as Manager, all.
4. **SPA end-to-end**: `yarn dev`, drive `/renewvault` via the `run`/browser tools — dashboard counts, list filter, create item, renew (history row appears), cancel (status sticks). One recorded pass with the browser MCP.
5. `bench --site <site> run-tests --app renew_vault` for the controller/service tests.
6. write e2e tests , use agent-browser, playwright. Refer apps/wiki

## Deliberate scope notes (ponytail)

- Reuse frappe-ui `createListResource` + DocType REST instead of a bespoke API for CRUD; custom endpoints only for aggregates + renew/cancel. Add more endpoints only when a real query can't be expressed as a list filter.
- Dedup via existing Reminder Log rows (no extra "sent" flags/state table).
- No Slack/webhook channel, no vendored frappe-ui, no PWA — add when asked.
- Attachments via Frappe's native File attach, not a custom uploader.

