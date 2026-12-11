---
name: context-check
description: "Use in a team run, in every seat, before planning a ticket (Stop 1): what to find out first about the ticket, the rulings, the code, what really happens now, what is undecided and what it waits on, with each answer in the plan."
---

# Before you plan, find out

Put each answer in your plan under "What I read", with the file and line. A plan without it gets no
approval, and planning blind is a deduction (`no-context`).

1. **The ticket:** its text, every comment, its last handoff line, any branch already started
   (`git ls-remote origin '*<ticket id>*'`, with the id in lower case for a Linear ticket, as its branch
   names it: `*eng-42*`). Read any branch it finds before you plan, and build on it.
2. **The rulings:** this run's, and the repo rules that apply to the files you'll touch.
3. **The code:** everything that reads or writes what you're changing.
4. **What really happens now:** a log line or a read-only count. If you have no access, ask for the
   number.
5. **What's undecided:** anything the user would see or choose. Ask it now with
   `board block <ticket> "<question; options; your recommendation>" --human`.
6. **What this waits on:** research or a PR that isn't finished means don't plan yet.

A fix written in the spec is a suggestion to verify against the code, not the design: name what proves
the spec's premise (a failing test, a log line) before any code. A plan that bypasses a mechanism (a
cache, a subscription, a guard) lists what that mechanism guarantees and how each guarantee stays met.

**While reading:** search first, then read the part you need. Write what you learn in the plan file.
After a compaction, read the plan and the rulings before any code.

**At Stop 2:** planned size and actual size; the repo rules checked against the whole diff, one line per
rule: the rule, then the file:line it touches or "not touched", read from `git diff origin/main...HEAD`
in full (`--stat` or a truncated read does not count); the head every check ran on, which is the head
you will push; and a verdict for every local-review finding (builder/review-findings, Local review).
