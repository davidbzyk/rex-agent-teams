---
name: live-qa
description: "Use for a team ticket of the qa class, and by the orchestrator when a release is cut: access first, the list of what nobody has checked, the released app itself, the result on the ticket and in the project, and what closes the ticket."
---

# QA after release

## The QA seat

You are on MEDIUM or higher and did not build the change. This is a check of the running app, so
there is no code and no PR.

1. **Access first.** On a Mac seat, use the user's open browser (your own tab). In a lane, `state-load`
   each sign-in file (sandbox.md order), open one signed-in page and record which user it showed;
   without a working sign-in, use a documented test account, else run the release commit locally with
   the app's test login, labelled "local at <sha>, not live". Block only the checks that need the live
   site (`board block <ticket> "<what is missing>" --human`), and run every other check before you block.

   **1a. The released commit.** Before any browser work, read the commit the deploy released from the
   deploy's own log or a version endpoint and run `git merge-base --is-ancestor <merge commit> <released
   commit>`; a workflow run's `headSha` is not the release.
2. **The list.** Start from each PR's "not verified" list and the ticket's goal. A spec that narrows the
   ticket's goal (a longer dwell, one browser) lists each dropped case as a known limit in the report.
3. **Check the released app.** Merged, green and mocked are not QA.

   **3a. Thresholds and verdict.** On a checked page, any console error, any 4xx or 5xx, or an unexpected
   fallback is a FAIL unless the spec names it as expected; a check that errored was not read. PASS
   covers only the checks that ran: a main claim not checkable from here goes on a ticket blocked for a
   human and is named as not verified. A speed claim needs a before number, from the spec or measured on
   the old release.
4. **Before you name a cause,** list every source you counted from and any you didn't.
5. **Write it on the ticket and in the project:** the release, what you did, what happened, what you
   couldn't check. Evidence goes in the handoff text: numbers, commit, URLs, never a run-folder path.
6. **Pass closes the ticket.** A failure adds a fix ticket and keeps this one open; a missing
   prerequisite or a check you could not run blocks it.

## Data kept in the browser

When the change stores data in the browser (IndexedDB, a cache, a service worker), the first visit stays
open at least 2 s after the data arrives, each visit's dwell is recorded, a cache failure is re-run once
with that dwell before a fix ticket, and an "at once" claim is checked for a quick return before the
store writes.

## The orchestrator

- **At merge,** close the build ticket as usual. A merge does not ship, so it does not start QA.
- **When you cut a release,** add one QA ticket for it:
  `board add "QA: <release>" --class qa --needs <the build tickets in it, comma separated>`
  (a QA fix reuses the QA ticket it came from). It is an internal ticket for the same tracker issues,
  which stay open.
- **After the release succeeds,** assign it, with each PR's acceptance criteria, the environment and what
  it needs. QA runs per release, not per merge. Ask the user at once for anything missing.
- **Before you add a QA ticket,** check the environment as its spec will describe it (a signed-out request
  to each page, each sign-in file loaded) and write the result in the spec; never "public pages"
  unchecked. Every spec gives a pass/fail threshold per criterion. A user's request about QA goes word for
  word to the seat holding the QA ticket.
- **A lane has `lane-browser` (sandbox.md);** QA needing the user's own sign-in goes to a Mac seat.
- **Never turn a seat's FAIL into a PASS:** a changed criterion is a ruling with code evidence, posted
  beside the FAIL. The seat writes its result on the board; you post it to the tracker quoting its verdict
  word. On a target that deploys on merge, QA runs per deploy from the PR queue's release notice.
- **On pass,** close the QA ticket and the tracker issue. **On failure,** block the QA ticket on the fix
  ticket, then reopen it and repeat QA after the fix releases.
- **Nothing runs to check** (docs, rules, tests or skill text alone)? Record why on the tracker issue and
  close it at merge, with no QA ticket. A release made only of such changes gets none either.
- A run older than the class needs the template's `[steps.qa]` block copied into its `team.toml`.
