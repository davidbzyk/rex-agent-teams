---
description: Start (or top up) the issue lanes on this Mac as one Rex session, `lanes`, with a window per seat
argument-hint: "[repo dir] [lineup file] [--fresh] [--dry-run]"
---

Start the issue lanes. The user's words: `$ARGUMENTS`. The script opens one Rex session, `lanes`, and for each seat (`orchestrator`, `lane1`, ..., `watch`, plus `board`) a window labelled with the seat's name, then types the seat's launch line into that window's shell. The Rex server keeps the session running when the app closes or restarts.

- `<lanes>` is `${CLAUDE_PLUGIN_ROOT}` resolved to an absolute path.
- **Lineup**: the file they name, else `<lanes>/lineups/lanes.json`: the lanes' own roster (`<lanes>/lineups/lanes-roster.json`), plus a watcher.
- **Repo dir**: the one they name, else the current directory.

1. In any terminal on this Mac, run `python3 <lanes>/scripts/lanes_up.py --dir <repo dir> --lineup <lineup> --dry-run`, then the same without `--dry-run`. It opens the session with a window per seat, types each new seat's launch line into its shell (`export TEAM_TRANSPORT=rex TEAM_SEAT=<seat> TEAM_RUN=<run>; <command>`, with `--plugin-dir` added to a `claude` command so the plugin's inbox hooks load), and writes the run's roster. Running it again reopens only the windows that are missing and types nothing into a seat already running; `--fresh` kills the lanes session and starts the lineup in a new run folder. A lineup with a `store` refuses a run that keeps its record in files, and names `--fresh` as the way to a run on Postgres. To look at lanes started on another machine, run `python3 <lanes>/scripts/lanes_up.py --view-from <host> --lineup <lineup>`: it reads that host's Rex server (`rex -S <host>`), says which seats run there and opens its board page. The Rex app shows that host's session itself once the host is added (`rex hosts`). It starts, types into and closes nothing.
2. In the orchestrator window, the user starts the work with `/rex-issue-lanes:start-team` and what they want worked on (`start-lanes` is the same command). Seats started by hand get their roster from `lanes_up.py --roster`, which starts nothing.

On the first start, before any lane gets work, the orchestrator checks:

- `team send lane1 "ping: run <rex-agent-team>/bin/team send orchestrator pong --from lane1 --run <RUN_DIR>"`, and the pong comes back into its context as an agent-team message.
- One `team clear` lands in a lane: peek it afterwards.
- The board window shows the board.

If a check fails, stop and tell the user what you saw.
