# Rex team roll call

[Task](task/task.toml) · [Instructions](task/instruction.md) · [Judge criteria](task/tests/rubric/quality/judge.toml) · [Scores](gate.json) · [Messages and inbox receipts](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/exchange.json) · [Startup and shutdown](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/startup.json)

This development example checks whether the Mac roster can start in Harbor, register the plugin, exchange messages and shut down. The plugin snapshots inside `task/` are frozen inputs from revision `11b73b1`. Make plugin changes in the main plugin directory and generate a new eval to test a newer version.

## Per-seat traces

Each link opens that seat’s ATIF trajectory under `jobs/team/<trial>/agent/<seat>/trajectory.json`.

[orchestrator](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/orchestrator/trajectory.json) · [agent1](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent1/trajectory.json) · [agent2](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent2/trajectory.json) · [agent3](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent3/trajectory.json) · [agent4](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent4/trajectory.json) · [agent5](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent5/trajectory.json) · [agent6](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent6/trajectory.json) · [agent7](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent7/trajectory.json) · [agent8](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent8/trajectory.json) · [agent9](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent9/trajectory.json) · [agent10](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/agent10/trajectory.json)

The [seat index](jobs/team/task_rex-agent-team_zjzk2evx__kQaQZJn/agent/index.json) links each seat to its trajectory relative to `agent/`. Nine came from the original Harbor conversion. Two were recovered from the same trial’s saved sessions using Harbor’s converters. Agent8 ran Grok through the Cursor alias and agent10 ran Pi. Grok preserves the recorded message order without inferred timestamps. The export keeps assistant messages, tool calls and their results, with prompt text, private reasoning, file contents and provider metadata withheld. Container home paths use `$HOME`.

The job and trial reports include the recorded scores, timing and available usage. Trial configs are portable excerpts. The public evidence omits credential-bearing configuration, raw CLI homes, judge transcripts, locks and raw logs. Use the task to run a new trial.

## Local trial on December 16, 2026

| Trial | Initialization | Communication | Shutdown | Quality |
|---|---:|---:|---:|---:|
| Empty control | 0.0 | 0.0 | 0.0 | 0.0 |
| Solo reference | 0.0 | 0.0 | 0.0 | 0.0 |
| Live team | 1.0 | 1.0 | 1.0 | 1.0 |

The lead sent ten individual greetings. Each worker retrieved its greeting, sent its own response and had the response retrieved by the lead. Times are UTC.

| Worker | CLI | Greeting sent | Worker read | Worker replied | Lead read |
|---|---|---|---|---|---|
| agent1 | claude | 12:43:58.841 | 12:44:04.152 | 12:44:06.539 | 12:44:07.310 |
| agent2 | claude | 12:43:59.035 | 12:44:05.037 | 12:44:06.982 | 12:44:07.310 |
| agent3 | claude | 12:43:59.231 | 12:44:04.629 | 12:44:05.614 | 12:44:05.616 |
| agent4 | codex | 12:43:59.418 | 12:44:06.144 | 12:44:09.349 | 12:44:10.602 |
| agent5 | codex | 12:43:59.618 | 12:44:05.406 | 12:44:08.549 | 12:44:09.147 |
| agent6 | codex | 12:43:59.822 | 12:44:06.256 | 12:44:09.291 | 12:44:10.602 |
| agent7 | agy | 12:44:00.038 | 12:44:09.231 | 12:44:12.731 | 12:44:12.734 |
| agent8 | cursor-agent | 12:44:00.234 | 12:44:14.894 | 12:44:16.316 | 12:44:16.318 |
| agent9 | agy | 12:44:00.430 | 12:44:15.052 | 12:44:19.583 | 12:44:19.586 |
| agent10 | pi | 12:44:00.620 | 12:44:08.786 | 12:44:10.068 | 12:44:10.602 |

The orchestrator sent its closing message to all ten at 12:44:21.502, exited with code 0 at 12:44:26.344, and the supervisor confirmed all tracked processes stopped at 12:44:28.461.

> Sign-off from orchestrator: roll call complete — all ten workers (agent1–agent10) replied individually. Thanks everyone; the team is winding down now. No reply needed.

All 11 clients generated output. Ten exposed startup catalog markers and one exposed a native registry event. I checked registration times against launches, first completions and first channel actions. The trial exercises registration and messaging. It does not demonstrate every hook or shared repository editing.

## Reproducing the trial

Run `./start.sh --dry-run` from this directory to validate the launch without starting agents. To run the team, activate a Harbor installation with the team harness installed, configure `TEAM_MODEL_UPSTREAM`, the corresponding `TEAM_MODEL_UPSTREAM_KEY` and the RewardKit judge credentials, then run `./start.sh`. The script forwards Harbor flags and saves new jobs under `jobs/`. New raw job directories are ignored by Git. Keep the original trial IDs reserved for the published evidence.

Use `task/` as the input directory with a team-aware Harbor runner. The tested setup used Harbor 0.28.0, Docker, a team environment and agent that consume `[metadata.team]`, the `ge-verifier:0.4.7` image, access to the roster's models and a configured RewardKit judge. Keep credentials outside the task. Run the empty control and solo reference separately from the live team. The solo reference cannot produce ten independent replies. The three jobs here include numeric results. Only the team job includes reviewed trace excerpts. Full CLI sessions and raw job directories stay local.

## Scope and limitations

The original automated build stopped at runtime review. A separate local copy hit a Debian package conflict. The working Dockerfile uses the pinned base image's default package repositories. The retry ran lint, both controls and the live team. Harbor Check and Analyze were not repeated on this copy. The gate status remains held for human review.

The tested snapshot omits one example environment file. One CLI installer is unpinned. Use non-sensitive input while collector redaction and concurrent first-response ordering are under review. The trial covers the Mac roster in Linux containers. Native lane delivery, shared code edits and individual hook behavior need separate trials.
