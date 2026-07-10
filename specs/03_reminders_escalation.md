# Phase 3: Reminders + Escalation Engine

Date: 2026-07-07
Status: **Done**

## Goal

Make RenewVault act on its own: a single idempotent daily job recomputes status,
fires pre-expiry reminders per rule, escalates expired items, and records every
attempt in an immutable Reminder Log. Thresholds come from a Settings single.

## Product Outcome

- On the day `expiry_date - days_before`, each reminder rule emails the recipient
  once (deduped — a re-run the same day sends nothing new).
- Once expired, an item escalates every `escalation_interval` days until it's
  renewed or cancelled.
- Every send (success or failure) is visible in the item's Audit tab.
- Reminders land as email **and** an in-app Notification Log (bell).

## Non-Goals

- Renewal History / renew action (Phase 4) — escalation just keeps firing until
  Phase 4 gives users a way to stop it. `Cancelled` handling lands in Phase 4.
- RBAC (Phase 5). Slack/webhook channels (not planned).

## Design (per layer)

### DocTypes
- **RenewVault Settings** (Single) — `expiring_soon_days` (Int, default 30),
  `escalation_interval` (Int, default 7), optional email template link.
  The Phase 1 signature is unchanged — `compute_status(expiry_date, today,
  expiring_soon_days=30)` — the daily job/controller just pass
  `settings.expiring_soon_days` instead of the default (no `settings` object goes
  into the helper; it stays pure).
- **Reminder Log** (immutable audit) — `tracked_item` (Link), `rule_days_before`
  (Int, nullable — null = escalation), `sent_on` (Datetime), `recipient`
  (Data/Link User), `channel` (Select: Email / In-App), `status` (Select: Success
  / Failed), `error` (Small Text). Also the dedup key.

### Backend — `renew_vault/reminders.py`
`run_daily()`, wired via `hooks.py` `scheduler_events["daily"]`:
1. Recompute status for all non-cancelled items (bulk `frappe.qb` read).
2. Pre-expiry: for each item × rule, if `today == expiry - days_before` and no
   Reminder Log row for (item, days_before, today) → `send()`.
3. Escalation: for each `Expired` non-cancelled item, if
   `(today - expiry) % escalation_interval == 0` → `send()` (log `rule_days_before
   = null`).
4. `send()` = resolve recipient (assignee, else owner) → `frappe.sendmail` +
   `frappe.publish`/Notification Log → write Reminder Log (Success/Failed + error).
   Each item wrapped in try/except so one failure can't abort the job.

Idempotent by design (Reminder Log dedup) → safe to re-run the same day.

### Frontend
- Item detail **Audit** tab: `createListResource` on Reminder Log filtered by item.
- **Reminders** tab: shows the item's reminder rules (read view).

## Verification

1. Item with `expiry = today + 7` and a `days_before=7` rule; run
   `bench --site renew.local execute renew_vault.reminders.run_daily` → one
   Reminder Log row + email in dev mail log; re-run same day → **no** second row.
2. Set `expiry = today - escalation_interval`; run → an escalation row (null
   `rule_days_before`). Run again next-interval-day only.
3. Force a `send()` failure (bad recipient) → row logged `Failed` with error, job
   still completes for other items.
4. `bench --site renew.local run-tests --app renew_vault` — dedup + branch tests.

## Definition of Done

The daily job reminds and escalates correctly, is idempotent, logs every attempt,
and surfaces in the Audit tab. Next: let users renew/cancel to stop the cycle.

## As-Built

- **Slice 1 (this iteration):** `Reminder Log` DocType + `reminders.run_daily()`
  doing pre-expiry sends only (step 2 of the design) + `hooks.py` daily
  scheduler wiring + the item detail **Audit** section (`ItemAuditLog.vue`).
  `send()` resolves `assignee or owner_person`, calls `frappe.sendmail` (queued,
  matching the rest of the app's send patterns) then
  `notification_log.enqueue_create_notification` for the in-app bell, and
  writes one `Reminder Log` row per attempt (`channel="Email"`) regardless of
  which half failed — the Notification Log itself is the audit trail for the
  in-app half, so no second Reminder Log row is written for it. Immutability
  is enforced with a `before_save` guard that throws on update (insert-only).
  Deviation from the design doc: recompute-status (step 1), escalation (step
  3), and `RenewVault Settings` are **not** in this slice — pre-expiry sends
  only need each item's own `Reminder Rule` rows, not Settings, so bundling
  them in would have widened the slice. Verified live: `bench execute
  renew_vault.reminders.run_daily` against a real item logs one row, a
  same-day rerun adds none (idempotent), and — since this dev site has no
  default outgoing Email Account — the send genuinely fails and is logged
  `Failed` with the real error, exercising verification item 3 for free.
  5 backend tests (dedup, no-match day, send failure, immutability — the
  immutability guard was temp-reverted to confirm its test fails without the
  fix) + 1 new E2E case, real-browser screenshot verified, no console errors.
  Escalation + Settings + the read-only Reminders tab remain for the next
  slice.
- **Slice 2 (this iteration):** `RenewVault Settings` (Single) DocType
  (`expiring_soon_days` default 30, `escalation_interval` default 7) +
  escalation (design step 3) in `reminders.py`. `run_daily()` now calls
  `_send_escalation()` per item after pre-expiry sends: for each item whose
  `expiry_date` has passed, if `days_expired % escalation_interval == 0` and
  no Reminder Log row for (item, `rule_days_before` unset, today) → `_send()`
  with `days_before=None`, which now branches to an escalation-worded
  subject/message. `_already_sent()` uses an `["rule_days_before", "is", "not
  set"]` filter for the escalation dedup key, since Frappe stores a `None`
  Int value as `0`, not SQL `NULL` — `["field", "=", None]` would silently
  never match. `TrackedItem.validate()` now reads `expiring_soon_days` from
  Settings (falling back to 30) instead of the hardcoded default, so the new
  field isn't dead. Deviation from the design doc: recompute-status (step 1)
  and the optional email-template link are still deferred — escalation dedup
  works by computing `Expired`-ness directly from `expiry_date` each run
  rather than trusting the persisted `status` field, so it doesn't need a
  bulk recompute step; the read-only Reminders tab also remains for a later
  slice. No frontend changes were needed — `ItemAuditLog.vue` (built in
  slice 1) already renders a falsy `rule_days_before` as "Escalation".
  9 backend tests (escalation fires at interval, not before, dedup rerun,
  configurable interval, `expiring_soon_days` wiring — the 3 escalation
  behavior tests were temp-reverted to confirm they fail without the fix) +
  1 extended E2E case asserting an escalation row renders in the Audit tab,
  real-browser screenshot verified (`Expired` badge + "Escalation — Email to
  Administrator — Failed" audit line). Live-verified via `bench execute
  renew_vault.reminders.run_daily` against a real item expired exactly one
  `escalation_interval` ago: one Reminder Log row, `Failed` (no outgoing
  Email Account on this dev site, same as slice 1), same-day rerun added
  zero rows. Recompute-status + Settings admin UI + Reminders tab remain.
- **Slice 3 (this iteration):** `RenewVault Settings` admin UI — a new
  `/settings` page (`Settings.vue`) bound directly to
  `createDocumentResource`'s `settings.doc` and saved via its `.save()`
  action, linked from a "Settings" button on the Tracked Items list header.
  Also closed the gap flagged in the prior QA review: `RenewVaultSettings`
  now has a `validate()` rejecting `expiring_soon_days`/`escalation_interval`
  values `<= 0` (previously silently overridden by `reminders.py`'s `or
  30`/`or 7` fallback with no feedback to the user). Building the UI surfaced
  a real bug during live verification: `frappe.client.set_value` (the SPA's
  save path) sends Int fields as unconverted strings, so the naive `self.x <=
  0` comparison crashed with a 500 (`TypeError` comparing `str` to `int`) —
  fixed with `frappe.utils.cint()`, matching the existing pattern in
  `reminders.py`. Recompute-status (design step 1) and the read-only
  Reminders tab remain — the "Reminder Rules" list on the item detail page
  (built in Phase 2 slice 3) already satisfies that requirement, so no
  further frontend work is needed there. 4 backend tests (reject-zero,
  reject-negative, accept-positive, and a dedicated string-typed-input case
  — all temp-revert-verified) + 1 new E2E case (create/edit/reload
  round-trip via the real SPA, with before/after values restored via a new
  `updateDoc` e2e helper), real-browser screenshot verified. Full suites
  green: 21/21 backend, 10/10 E2E.
- **Slice 4 (this iteration):** Recompute-status (design step 1) — `run_daily()`
  now opens with `_recompute_statuses(today)`, a bulk `frappe.qb` read of every
  Tracked Item's `name`/`expiry_date`/`status`, recomputing via the existing
  `compute_status()` helper and writing back only rows whose status actually
  changed (`frappe.db.set_value`, not a full document save, to avoid
  versioning/hooks overhead on a scheduled job). This was the last open design
  step — an item that sits untouched (no user save) was drifting from
  `Active` to `Expiring Soon`/`Expired` in the SPA without anything
  refreshing its stored `status`, since only `TrackedItem.validate()`
  recomputed it. Backend-only, no schema/frontend changes. 1 new test
  (`test_recomputes_stale_status`, temp-revert-verified: fails with
  `'Active' != 'Expired'` without the fix) — 22/22 backend tests green.
  Live-verified via `bench execute renew_vault.reminders.run_daily` against a
  real item whose status was forced stale (`Active`) with an expiry 3 days in
  the past — recomputed to `Expired` after the run. **Phase 3 complete** — no
  design steps remain.
