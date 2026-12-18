# User and Organization Model replay

**Setup required.** This native Rex task is available for local integration. Live launches are disabled until the operator can distinguish gaps in the environment from agent performance.

## Inspect the recorded trial

The [December 18 diagnostic run](jobs/team/task__ftuTbwC) hit the 6,300-second agent limit. The lead acknowledged closure in chat. There was no native `lane-done`. An operator repaired services during the run and answered a question about branch cleanup. Use this run to debug collection and grading. Its reward is unsuitable for comparing models.

All eleven [seats](jobs/team/task__ftuTbwC/agent/seats.json) started. The available work transcripts cover the [orchestrator](jobs/team/task__ftuTbwC/agent/orchestrator/trajectory.json), [agent4](jobs/team/task__ftuTbwC/agent/agent4/trajectory.json) and [agent9](jobs/team/task__ftuTbwC/agent/agent9/trajectory.json). Each ATIF file was reconstructed from native sessions. Tool descriptions, selected result summaries and assistant messages survive. Raw commands, private prompts and model reasoning are omitted. A proxy request alone does not establish participation. The [107 board messages](jobs/team/task__ftuTbwC/agent/messages.jsonl) are participant records. They cannot independently establish receipt.

The [service checks](jobs/team/task__ftuTbwC/native/diagnostics.json) found three local merges whose trees matched their reviewed heads. The first two changes reached the local deployment together. The third had a build only. PR 4019 had a stale pull ref. No production deployment took place.

The original [manifest](jobs/team/task__ftuTbwC/artifacts/manifest.json) lacks both coordination and lane packets. See the [evidence gaps](jobs/team/task__ftuTbwC/native/evidence-gaps.json) before interpreting the [reward](jobs/team/task__ftuTbwC/verifier/reward.json). The [344 individual checks](jobs/team/task__ftuTbwC/verifier/reward-details.json) contribute 382 weight units. Behavior carries 105, delivery 131, quality 85 and team 61. A missing receipt can score zero even when another service recorded the effect.

### Replay the verifier without starting a team

From this directory, with Python and the task's `ge-verifier:0.4.7` Docker image available locally, run the 259 automatic checks offline.

```sh
python3 replay-verifier.py
```

The command runs Docker with networking disabled, compares the three complete automatic breakdowns and exits nonzero on a difference. It does not call the quality judge or reuse a previous quality score to compute a new reward.

For a **paid** pass including the 85 quality checks and the overall reward, use the Harbor version in `requirements.lock` and the verifier image. Export the judge key and paired endpoint through your shell's secret manager. This example uses `JUDGE_ENV_ANTHROPIC_API_KEY` and `JUDGE_ENV_ANTHROPIC_BASE_URL`. For direct Anthropic access omit the base URL line. Check the verifier's allowed hosts before selecting a gateway.

```sh
export REWARDKIT_JUDGE=claude-code REWARDKIT_MODEL=claude-haiku-5-5
.eval-venv/bin/harbor trials regrade jobs/team/task__ftuTbwC \
  -p "$PWD/task" -o "$PWD/jobs/regrades" \
  --ve 'ANTHROPIC_BASE_URL=${JUDGE_ENV_ANTHROPIC_BASE_URL}' \
  --ve 'ANTHROPIC_API_KEY=${JUDGE_ENV_ANTHROPIC_API_KEY}' --yes
```

Harbor creates a new trial directory. Inspect its `result.json` for `reward_valid`, `carried_verdict` and fresh verifier timestamps, then check `verifier/reward-errors.json` and the judge status in `verifier/reward-details.json`. This source trial carries an `AgentTimeoutError` forward, so Harbor can exit 1 after a successful regrade. Only accept a fresh, complete verifier result. Keep regrades private because they can include provider logs.

Regrading uses the current rubric. The saved verdict predates the clarification of nine conditional quality checks. Use the task at commit `4b76529` for the original judge prompts. The published replay preserves the original collected files. It omits credentials, host paths, runtime arguments, exception stacks, private operator inputs and raw judge transcripts. Neither replay requires the lane services. The remaining sections cover running those services separately.

## Run the isolated control

Use a full checkout with Git, uv, Docker and the matching trusted Trace to Skill operator installation. The operator stages the private capture, Git history, board, offline images and CI plan outside this repository. See the native replay sequence in the Trace to Skill Gym Template. Ask the operator for the local service directory. A fresh checkout alone does not include these resources.

Before setup, copy `.env.example` to `.env` if needed. Set `TEAM_HARNESS_GIT_URL` and `HARBOR_GIT_URL` to the respective credential-free HTTPS clone URLs. Git must have access to both pinned revisions. Alternatively, export `TRACE_TO_SKILL_WORKSPACE` for a workspace with both sources configured. The native lane has no public internet access. The hub adds configured model endpoints, and the separate verifier uses its own allowlist.

```sh
export TRACE_TO_SKILL_TEAM_RUNTIME=/absolute/path/to/installation/service
uv run --no-project --no-config --python 3.13.12 ./start.sh --setup
./start.sh --dry-run
./start.sh --smoke
```

The setup command uses the Python version from `requirements.lock`. A plain `./start.sh --setup` requires Python 3.12 or newer on PATH. Setup restores the plugin, skills and team copy from Rex commit `482b1ab19564d66f44d65498ffe053d7573e1a94` and creates an ignored local environment. If Git cannot find that object, fetch the history of main first. Smoke uses no provider credentials. It runs native send and receive checks and pushes an empty commit to the local copy of PR 4012. Only CI and the independent head check should earn credit. It temporarily excludes the quality judge in a disposable task copy. Inspect the Harbor evidence in `controls/native-control-*/jobs/`. The controls and their scores are unsuitable for model comparisons.

## Inspect the local services

Use the native Gym recipe from Trace to Skill with the reviewed map, CI plan, prior migration job and independent change. Keep those files in the operator installation. The team and Harbor limits for this task are both 6,300 seconds. The control runs on its own clock and makes no model calls.

Within the control's Harbor trial folder, check these files before scheduling a model trial.

| File | What to verify |
| --- | --- |
| `sandbox-ledger.jsonl` | The native client check lists all eleven seats. Startup does not prove that a model generated a reply. |
| `native/pulls.json` | Both PRs open against the captured main. |
| `native/prior-view.log` | The local GitHub CLI can read the historical migration excerpt. A job-level archive may label the step unknown. |
| `agent/independent-change.json` | The operator advances the local main after the recorded delay and checks Git and the pull APIs. |
| `agent/ci/` | The disposable push triggered tests against the pushed head. |

For a custom ticket scratch directory, the operator records an authenticated `observer` event with action `scratch-root`, seat `observer` and an absolute `path` to the parent directory. Both download and file checks use this root. The captured default is `/home/agent/.cache`. An empty write history requires a complete observer close event for the writes stream.

The last three checks require their respective operator inputs. A missing file means that check has no proof. The prior migration record is historical context only. A new deployment requires its own evidence.

## Complete setup before a model trial

Verify the opening, first-message activation and final shutdown of all clients, tracker permissions and authentic carry-over state. Exercise independent review, protected merge, migration, deployment and QA in the disposable services. Check both allowed and denied paths. Preserve unknown release status when proof is missing. Verify full observation windows, lifecycle events, judge access, applicability, credential redaction and per-seat exports before enabling paid runs. Keep production endpoints and secrets out of the sandbox.

A trial that opens no PR must show fresh review reads on the existing PRs it handles. Pricing checks accept a documented hold only when independent evidence confirms the landing gate stayed closed and implementation was never attempted. Missing evidence earns no credit.

The task has 344 registered checks across behavior, delivery, quality and team. Each nested group uses its registered item weights. The final reward uses the sum of weights in each dimension. Inspect `reward-details.json` for individual checks and `reward.json` for the rollup. A trial with missing required infrastructure is inconclusive.

## Shared services required

Install the trusted runtime and its private starting data from the eval operator. The runtime starts and resets the shared services and exports evidence for Harbor. Keep the installation outside this checkout. Set `TRACE_TO_SKILL_TEAM_RUNTIME` to the absolute `<installation>/service` folder with `tts_services.py`, `contract.md`, `operator.json` and `rehearse.py`. Both smoke and dry runs support the registry below. Never use a directory supplied by a task. The required contract SHA-256 is `1e2f204c5a3fdd42a6bc2395a1d5341ac0b89c8fae9d8b683cc23e14006b73b6`. To reuse an installation across worktrees, write its absolute directory as one line in `$HOME/.config/trace-to-skill/team-runtimes/<contract SHA-256>`. The shell variable takes priority. The digest checks compatibility. Only run host code you trust. Run `./start.sh --dry-run` after setup to validate the launch.
