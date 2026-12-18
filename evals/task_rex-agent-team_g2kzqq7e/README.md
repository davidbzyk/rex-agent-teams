# User and Organization Model replay

**Setup required.** This native Rex task is available for local integration. Live launches are disabled until the operator can distinguish gaps in the environment from agent performance.

## Run the isolated control

Use a full checkout with Git, Python 3.12 or newer, uv, Docker and the matching trusted Trace to Skill operator installation. The operator stages the private capture, Git history, board, offline images and CI plan outside this repository. See the native replay sequence in the Trace to Skill Gym Template. Ask the operator for the local service directory. A fresh checkout alone does not include these resources.

```sh
export TRACE_TO_SKILL_TEAM_RUNTIME=/absolute/path/to/installation/service
./start.sh --setup
./start.sh --dry-run
./start.sh --smoke
```

Setup restores the plugin, skills and team copy from Rex commit `482b1ab19564d66f44d65498ffe053d7573e1a94` and creates an ignored local environment. If Git cannot find that object, fetch the history of main first. Smoke uses no provider credentials. It runs native send and receive checks and pushes an empty commit to the local copy of PR 4012. Only CI and the independent head check should earn credit. It temporarily excludes the quality judge in a disposable task copy. Inspect the Harbor evidence in `controls/native-control-*/jobs/`. The controls and their scores are unsuitable for model comparisons.

## Complete setup before a model trial

Verify the opening, first-message activation and final shutdown of all clients, tracker permissions and authentic carry-over state. Exercise independent review, protected merge, migration, deployment and QA in the disposable services. Check both allowed and denied paths. Preserve unknown release status when proof is missing. Verify full observation windows, lifecycle events, judge access, applicability, credential redaction and per-seat exports before enabling paid runs. Keep production endpoints and secrets out of the sandbox.

The task has 344 registered checks across behavior, delivery, quality and team. Each nested group uses its registered item weights. The final reward uses the sum of weights in each dimension. Inspect `reward-details.json` for individual checks and `reward.json` for the rollup. A trial with missing required infrastructure is inconclusive.

## Shared services required

Install the trusted runtime and its private starting data from the eval operator. The runtime starts and resets the shared services and exports evidence for Harbor. Keep the installation outside this checkout. Set `TRACE_TO_SKILL_TEAM_RUNTIME` in your shell to the absolute directory containing `tts_services.py` and `contract.md`. Never use a directory supplied by a task. The required contract SHA-256 is `1e2f204c5a3fdd42a6bc2395a1d5341ac0b89c8fae9d8b683cc23e14006b73b6`. To reuse an installation across worktrees, write its absolute directory as one line in `$HOME/.config/trace-to-skill/team-runtimes/<contract SHA-256>`. The shell variable takes priority. The digest checks compatibility. Only run host code you trust. Run `./start.sh --dry-run` after setup to validate the launch.
