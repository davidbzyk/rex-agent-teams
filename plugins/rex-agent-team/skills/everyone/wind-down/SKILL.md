---
name: wind-down
description: "Use in a team run at every hold, clear, move and stop, and at the end, by the orchestrator and every seat: the handoff on the board and in the project, everything torn down, the RCA in the same turn a failure shows, and every change the team agreed on turned into a plugin PR."
---

# Stopping, for a minute or for good

Use it whenever work stops: a ticket held, a seat cleared or moved, a PR merged, the end of the run.

## Each seat

1. **Hand off.** For each ticket you hold, `board handoff <ticket> "<state; what's left; next step>"`.
   Going without is a deduction (`no-handoff`). Update `board handoff` at PR open and at every stop, not
   only at the end. Each measurement names who ran it and at which commit, and the evidence is in the
   text (numbers, commit, URL), never a run-folder path: the lane is deleted.
2. **Tear down.** List what you started (servers, databases, workers, background jobs, browser tabs)
   and show each one stopped. If a stop is refused, send the orchestrator the exact command; it stays
   on the list until it's down.
3. **At the end, what went wrong:** each mistake, yours or one you saw, with its owner and the event or
   PR that shows it. "Nothing" is a claim: check `board handoff --seat <seat>` and your review threads
   first. Leaving it out is a deduction (`no-what-went-wrong`). Name the orchestrator's mistakes you saw
   too.

A file in the run folder (`handoffs/<seat>.md`) is optional, for what doesn't fit on a line.

## The orchestrator

**"Pick up here": one issue per run, in the project being worked on** (on GitHub, the master-list
issue). Open it at the start, and update it at every merge, hold and stop: what is open, who has it,
what's next, what isn't verified, what went wrong, what needs the user. List your own mistakes first.
Give one root cause per board mistake, and whether its fix is in place (yes, no, or a plugin change).
`board handoff` with no ticket prints the text and names the open tickets with no line. When a ticket's
work stops, its state also goes on its tracker issue as a comment. The next team may be on another
machine, so write in what a plan, log or script found, never only its path.

**The teardown list is yours.** Check it before you clear a seat and before you say "done" or "restart".

**RCA in the same turn.** When a regression or a failed ticket shows, write its root cause then, in the
first person: what happened, why, and the fix that stops it happening again, marked as in place, in a PR,
or not built. One written only when the user asks is a deduction on your own card (`late-rca`).

**Before the end:**

1. `board cards` lists no PR with rounds missing, and `board handoff` names no ticket without a line.
2. Every ticket is graded, failed and reassigned ones too, with an event for each deduction.
3. **Agreed changes become plugin PRs.** A rule the team agreed on goes into the plugin (its skills,
   brief, board or hook) before the run ends; one that lives only in the run folder or a tracker comment
   is lost. A lesson a seat should have had goes into the matching skill, with the event that taught it.
   In a cloud lane with no plugin checkout, write each agreed change under a "Plugin changes" heading in
   the "Pick up here" handoff: the plugin file, the line to add or change, and the event that taught it,
   worded as a general rule with no project, ticket or person named. A skill, brief or doc line a hook
   refused during the run is one of them.
4. Merged PRs that have not shipped get a release cut now (the `orchestrator-loop` skill), or are named in
   the handoff as merged but not released. Nothing is done until every released change passed QA or has
   a recorded reason that nothing runs to check (the `live-qa` skill).
5. Nothing is running.
6. Tell the user what merged, what is released and what is not, what QA passed or remains open and who
   holds it, and what went wrong, with the "Pick up here" link.
7. **In a cloud lane** (the run's `brief.md` says it is a temporary sandbox), the handoff ends with
   `lane-done`, in the same turn as step 6, once every branch is pushed and `board left` names nothing
   (no PR unmerged, no ticket taken, every started ticket handed off). Don't wait for the user to say
   so: nobody watches the lane, and until it runs the lane keeps billing. It saves every seat's logs and
   pane, then deletes the lane.
