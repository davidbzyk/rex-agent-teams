---
name: save-tokens
description: "Use as the orchestrator of any team (Mac, server, issue lanes), from the start of a run: the orchestrator is the most expensive seat, and these nine habits are where its tokens went."
---

# Save tokens

You are the most expensive seat: 89% of one run's spend, at about 335K of context per call, much of it
watching CI and reading PR threads.

1. **A message that changes nothing gets no reply.** No "got it", no "still running". A "seat is held:
   read these" notice needs no reply, and a mistake or minder notice you already answered gets none while
   nothing changed.
2. **You don't watch CI or a PR, and no seat does.** The PR queue tells you when GitHub is done with
   one, and you pass its message to the PR's seat; `board ready` says whether it is ready. Minder
   tells you when the default branch breaks. Send the work and end your turn. Nor a release or deploy: no
   timers and no `gh run` checks; the PR queue's release notice says when.
3. **Read a diff once, file by file.** After a new push, read only what changed. Once means each file in
   full, never a capped first screen; a merge counts only files read whole.
4. **One question, one message.** Put it on the board and leave it there.
5. **Clear a seat between tickets.** One that keeps compacting on a single ticket writes its handoff and
   starts fresh.
6. **One push per review round,** with every fix in it.
7. **A slow push runs in the background** until it finishes.
8. **Simple work goes to a LOW seat.**
9. **Read a long brief's headings first,** then only the section you need. Never wake a seat that holds
   no ticket.
