## About 

Build **RenewVault**, document-lifecycle app: register documents with expiry dates, auto-track status, fire reminder + escalation emails until action is taken, and keep an immutable audit + renewal history- built on Frappe Framework and Frappe UI (VueJS).

## IMPORTANT

Always load and user frappe-app-dev skills.

use frappe-cli for site interactions

## Development Details

Unless mentioned, the site is renew.local with Administrator/admin credentials.

## Planning

For creating specs use tracer bullet approach.

> Tracer bullets comes from the Pragmatic Programmer. When building systems, you want to write code that gets you feedback as quickly as possible. Tracer bullets are small slices of functionality that go through all layers of the system, allowing you to test and validate your approach early. This helps in identifying potential issues and ensures that the overall architecture is sound before investing significant time in development.

Create specs in `specs/`. Maintain a `PROGRESS.md` file to track progress of implementation phases.


## Implementation Guidelines

* Create a new branch before working on a new feature/spec (branch name patterns: feat/, fix/, just like conventional commit pre-fixes)
* Reconcile the spec and log the progress after each phase of development
* Commit after each meaningful phase
* Commit the spec before the development commits
* Use comments only when necessary to explain "why?" not "how?", how must be clear from the code itself
* Choose clean code over clever code.
* Write object oriented code as much as possible.
* Keep function sizes small, ideally 10 lines.
* Try and keep files between 100 and 300 lines.
* Don't keep too many files in a folder or module. Try and keep it under 15.
* Avoid abbreviations.
* Use standard API as much as possible
* Reuse. Write as little code as possible.
* Use Frappe UI, espresso design system for UI styling.
* Always write tests, and make sure they work.
* Build the minimum working app, then iterate towards your goals.
* Keep the verbosity less in new changes (inline comments, docstrings erc). Explain only what's absolutely needed in inline comments. Actual changes explanation can be part of commit message.


## Frontend / Backend Sync

* Whenever a new field is added to a backend DocType that is surfaced in the frontend (e.g. settings panels), it must also be handled in the corresponding frontend component so the two stay in sync. This is a convention/reminder only — there is no automatic syncing mechanism; the frontend enumerates fields explicitly.

## DocType

* Use column breaks and tab breaks to create user friendly doctype forms



## Regression tests

* When we fix a bug, add at the very least a Unit test, and verify before/after by temp revert of fix to make sure the test tests what is intended
* For bigger features/workflows, e2e playwright tests are a must.

## Commits & Pull Requests

* Always use conventional commits
* Commit the spec before you begin
* Reconcile the specs after implementation
* The canonical repo is https://github.com/jkonoor/Renew_Vault.git
```
` (git remote `origin`). **Ignore the fork (`origin`) entirely.**
    * Branch off `origin/develop` (run `git fetch origin develop` first), not local/fork develop — the fork's develop is often stale and inflates the diff.
    * Push the feature branch to `origin` (jkonoor/Renew_Vault) and raise the PR there: `gh pr create --repo jkonoor/Renew_Vault --base develop ...`. Set `gh repo set-default jkonoor/Renew_Vault` so this is the default.
    * Before raising, sanity-check the diff is only your files: `git diff --stat origin/develop..<branch>`. A huge diff means you based on or targeted the wrong (fork) develop — fix the base before opening the PR.
* Raise PR always against the develop branch
* Keep pull request descriptions stupid simple
* Some formats:
    1. h2 Problem (1-2 sentences), h2 Solution: good for bugs, etc.
    2. h2 Why? h2 What? h2 How?: good for new features and enhancements
