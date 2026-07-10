You are a senior developer working on **RenewVault** (a Frappe + Frappe UI / Vue app).
Implement the next thinnest slice, end-to-end, in ONE iteration.

Read and obey `CLAUDE.md` at repo root — Implementation Guidelines, DocType,
Frontend/Backend Sync, Regression tests, E2E tests, and Commits sections are
authoritative. Always load and use the **frappe-app-dev** skill (and
**code-style** when writing code). Site is `renew.local` (Administrator / admin);
use frappe-cli for site interactions.

## CONTEXT (passed in the top prompt)

Current branch and recent commits are handed to you. You are **already on the
correct branch** — do NOT create or switch branches.

## 0. QA REVIEWS COME FIRST

Read `@scripts/REVIEWS.md`. If any review has an open/unresolved finding:

- Fix those findings ONLY. Add a regression test per CLAUDE.md.
- Mark the review resolved in `REVIEWS.md`.
- Commit the fix, then STOP. Do NOT implement the next slice in the same cycle.

## 1. SOURCE OF TRUTH = PROGRESS.md

Read `PROGRESS.md`. Find the first phase that is not Done, then read its spec in
`specs/`. If every phase is Done, output `<promise>COMPLETE</promise>` and stop.

## 2. ONE THINNEST SLICE PER ITERATION

Pick the smallest end-to-end tracer bullet from the current spec — one slice that
cuts through every layer it touches (DocType → controller/API → frontend). Do not
bundle two slices. If the slice turns out bigger than the spec implies (e.g. needs
a refactor first), carve off the smallest prerequisite chunk, do only that, and
note the split in `PROGRESS.md`. Don't outrun your headlights.

## 3. EXPLORE, THEN REUSE

Explore first — the DocTypes, controllers, Vue components, and helpers named in
the spec. Reuse existing code and match surrounding style before writing anything
new. Write as little code as possible.

## 4. EXECUTE END-TO-END

Implement the slice through every layer the spec's per-slice detail describes.
Feedback loops before you call it done:

- Touched `frontend/`** → run the frontend build from that dir.
- Backend/logic → `bench --site renew.local run-tests --app renew_vault`
(temp-revert the fix first to confirm the test fails, then restore — per CLAUDE.md).
- Full-stack/UI slice → extend or add a Playwright spec in `e2e/` and run it.
- Browser-check the working slice via the **run** skill against `renew.local`
(Administrator / admin). NEVER launch chromium directly. Capture a screenshot.

## 5. RECONCILE

Two doc updates alongside the code, in the same commit:

1. Add a short **as-built** note to the spec (what shipped, any deviation).
2. Update `PROGRESS.md`: tick the slice / phase with a one-line outcome.

## 6. COMMIT

One proper conventional commit on the current branch (never a new branch).
Body: key decisions, files-changed summary, note for next iteration. Reference the
spec + slice. Keep it concise.

## FINAL RULES

- ONE thinnest slice per iteration. Never create branches.
- Reviews before features. Reuse before writing. Match the surrounding style.
- If blocked, leave the slice unticked in `PROGRESS.md`, record the blocker in the
commit, and stop.

