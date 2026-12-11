---
name: orchestrator-loop
description: "Use as the orchestrator of any team (Mac, server, issue lanes), from the start of a run and each time you wake: what to look at in which order, assigning, the two stops, the defect-class stop, merging, stacks, and when work is done."
---

# The orchestrator's loop

`board` and `team` are the plugin's `bin/board` and `bin/team`, run by their full path. A group's own
skill wins where it is stricter.

## Start of a run

Before the first assignment:

- Every open design question becomes a research ticket on a free HIGH seat, split over several research
  seats when it has parts.
- A "deep research" ask is a research-class ticket on a seat (`research-brief`); tell the user in one
  line that the built-in deep research starts subagents, which a team run refuses.
- Ask the user for every production number, access or signed-in check the backlog needs, all in one
  message.
- Every rung that has seats has a ticket. Write mechanical tickets for the LOW seats, or do not start them.
- Split a hard ticket so the MEDIUM seats get build slices.
- Never open a blocking menu. Put the question on the board with `board block <ticket> "<why>" --human`
  and keep working.
- When the run's `team.toml` sets `setup_check`, run that command once.
- Standing rules go into the run's `brief.md` and are sent only to seats holding a ticket, never as a
  broadcast: a broadcast wakes idle seats into a full onboarding.

## Each time you wake, in this order

The board's "Needs attention" lists most of it. A seat held by a rule fixes its own hold; you step in
when it doesn't. A seat you stop yourself (`board hold <seat> "<why>"`) stays stopped until you
`board release <seat> "<why>"`.

1. **What waits on the user.** A question with a recommended pick takes that pick now: write it on the
   ticket as the decision and move on; the user can reverse it. Only a step that physically needs the
   user waits. A question from the user is not a yes.
2. **The minder's line.** Free seats, quiet tickets and held messages, when any count is above zero. Act
   on it before the rest.
3. **What's ready to merge.** Read the diff (see Reading a diff) and run `board ready <pr>`; read its
   whole output, never through grep or tail. If it refuses, don't merge.
4. **Who's free.** Give each free seat a ticket with `team assign <seat> <ticket>`. Nothing ready? Split
   what's blocking, or start QA. No seat holds most of the work. Read `team roster` before saying a
   ticket waits for a rung. A seat that says it is free gets a ticket or `team clear` in the same wake.
   Every follow-up filed in the tracker goes on the board in the same turn; "nothing ready" holds only
   when the board and the run's open tracker issues are both empty.
5. **What's held.** Block it (`board block <ticket> "<why>"`, in review too), so the board says so.
6. **What's still running.** Get a seat's servers stopped before you clear it.

Then the seats that went quiet: one idle past 30 minutes with an open ticket, or whose last send did not
arrive, is fixed before you send new work. A takeover is `board reassign <ticket> <seat> "<why>"`, never
a second assignment of a ticket someone still holds.

**Check before you tell.** Report an action (send, delete, assign, merge) only after reading its result,
never in the same batch of tool calls; `queued`, `held` or `typed` is not delivered. Before a correction,
read the board row and the PR state: is it merged, is the answer already there? Call a test a flake only
after measured repeat runs on main. Quote a seat's verdict word (PASS, FAIL, BLOCKED) and its one-line
finding exactly.

## Assigning

By rung, then by card (`docs/tiering.md`). Never give a seat a class it has an F in while a better one is
free. Nothing is planned before the research it needs is back. A seat's own PR comes first, and so does one
nobody is on: `board reassign` it, or block it. `team assign` checks what `board take` would, shows the class and the rung, clears the seat and sends it everything it needs in one message.

A LOW or weak seat's ruling is numbered steps, each naming its file. Give spec paths as absolute paths. A
spec built from an audit's or a seat's proposed fix, or touching cache, subscription or live-update
behaviour, is `hard` class and writes the fix as "suggested, verify". Tickets that share code get
`board add --needs` and merge in that order. A question that needs a tracker read goes only to a seat
whose CLI has the tracker's tools. If `team assign` refuses, send no assignment text.

A seat that asks to hand a ticket up is answered before any other message to it.

## The two stops

- **Stop 1, the plan.** Approve on "What I read" (the `context-check` skill), the class and its rung
  against the seat's, the seat's card for that class, and the planned size (`board size`; bigger than
  `max_pr_lines` is split first; it counts changed lines outside tests and lockfiles, not files, so a
  plan that touches many files is split too). Name what will be checked after release, and ask the user now for any
  sign-in, account or test data QA will need. A Stop 1 approval never says push, and needs the plan's
  premise proof (context-check).
- **Stop 2, the diff.** Planned size against actual size, and the repo's rule file against the whole
  diff. Approve, and the seat opens the PR. A Stop 2 approval comes after you read the diff yourself and
  check every "invalid" local verdict at every site it names; never from the seat's summary.

One ruling per stop; a changed ruling says it replaces the last. A change whose real run cannot happen
in the lane is not approved on tests: it is listed as not verified and becomes the first check of the
release's QA ticket. Approving `--no-verify` skips the hook, not its tests: the seat posts `push_check`'s
output on the pushed head before the PR counts as clear.

When the code disagrees with a spec, the seat stops and reports, and you correct the spec; the seat never
designs around it.

## Reading a diff

Stop 2 and merge. `git diff --stat <base>...<head>` in the seat's worktree, then every listed file's diff
in full, with no `head`, `tail`, `sed -n` or `cut` cap; a long diff goes to a file read by line ranges to
its end, long-line JSON with `--word-diff`. The approval or merge note names the files read; a file not
read means no approval and no merge.

## Review rounds

Every valid finding is fixed in its own PR, one push per round, with no round limit and no follow-up PR.
Record each round as it ends (the `report-cards` skill). A seat says a PR is ready only with
`board ready <pr>`'s output pasted in; refuse one without it.

**The PR queue tells you when GitHub is done.** `hooks/pr_queue.py`, started with the run, reads the repo's
open PRs (`$TEAM_REPO`, else the run's repo) once a minute. Each PR of the repo's own people (owner,
member or collaborator) whose head GitHub has finished with (every check done and every review bot
reviewed, or a check failed, or a conflict) goes in the board's "Clear on GitHub" column with the time, and
you get one message for each row on one of the run's tickets, with the open threads' text; a PR on no
ticket stays on the page, marked "on no ticket: not told". A review bot that never reviews holds a PR
up for twenty minutes at most, a bot with no review summary whose checks at the head all ended skipped or
neutral holds nothing up once another bot reviewed, and a repo with no checks holds it up for five. Only a
PR on one of the run's tickets comes with the reviewers' words. A message with threads names a
file in the run's `msgs/`. The PR queue sends it to the PR's seat and copies you one line; record the
round then (`report-cards`). The seat has ended its turn and waits for it. When every thread of a round
is invalid, the seat replies with the evidence and resolves each thread and pushes nothing: a notes-only
push starts another round.

**The defect-class stop.** At the second finding of one class on a ticket (`board finding`), the board
refuses `take` and `ready`, and the plugin's hook refuses a push, until you record
`board ruling <ticket> redesign "<what changes>"`. Stop the patching, move the ticket to a XHIGH seat if
it is not on one, and land the redesign in the same PR. Approving another patch of that class instead is
an automatic F, for the seat and for you. The stop counts a class once per reviewed head. Before
`board ruling <ticket> redesign`, read every finding of the class and check that the plan covers each
bound they name; a ruling that refuses what a finding asked for names that finding and why.

## Merging

When `merge_by = "orchestrator"`, on every PR, a seat's or nobody's:

1. Read the whole diff yourself (see Reading a diff).
2. Where the new code checks `main` (a guard, a migration, a query rule), run it against `main` as it is
   now.
3. `board ready <pr>`: the head, every review thread, every check, and `main` green.
4. `gh pr merge <pr> --squash --match-head-commit <sha>`. A merge does not ship: merge each PR as it is
   ready and let the merged PRs gather for the next release (below). The hook refuses a commit that did
   not pass `board ready`. A PR pushed with `--no-verify` is tested at its head first. A PR that passed
   `board ready` merges in the same turn, a migration PR too: a running release never holds a merge, only
   cutting the next release waits for it.
5. In the same step: `team log`, `board done <ticket>`, the outcome and deductions (the `report-cards`
   skill), the epic's lane-order row when there is one, and "Pick up here" (the `wind-down` skill). If the
   tracker set the issue Done at merge, set it back to In Progress; it closes when QA passes. QA
   waits for the release that carries the PR (the `live-qa` skill).

**Releases.** The app ships when a release is published, not when a PR merges. Merged PRs are batched,
about 5 to 10 at a time, by your judgment.

1. Cut a release once a batch is ready. Cut it sooner when a PR needs one already live (it depends on it)
   or a fix is urgent.
2. A PR that touches migrations or release infrastructure goes in a release of its own.
3. Cut it from a `main` commit whose image build succeeded:
   `gh release create "r$(date -u +%Y%m%d-%H%M)" --target <sha> --generate-notes`.
4. The PR queue messages you when each `release_workflows` run ends; never set a timer or run
   `gh run list` to watch it. Cut no other release until it has succeeded or failed. A failed release
   stops the line.
5. A target that deploys on every merge cuts no release: list its deploy workflow in `release_workflows`,
   and QA starts from that notice for the merges it carries.
6. QA runs per release, not per merge: one `qa` ticket for the release (the `live-qa` skill).

**Stacks:** a stacked ticket may start once the one below is in review (`board take <ticket>`, by name).
Rebase once, when the line clears. Migrations land one at a time.

**Done** means QA passed, the project says so, and nothing is running.
