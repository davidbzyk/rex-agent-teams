# Running this team eval

Use a trusted checkout. You need Python 3, Git, uv and access to the Team Harness
repository and its Harbor dependency. For a live trial, start Docker and make the
task's verifier image available locally.

```sh
cp -n .env.example .env
chmod 600 .env
```

Edit `.env` beside `start.sh`. Use one literal value per line. No shell commands
or variable expansion are evaluated. Keep this file and raw job logs private.

- Set `TEAM_HARNESS_GIT_URL` to the HTTPS clone URL supplied by the project maintainer.
  Authenticate through Git, without credentials in the URL. The local builder launcher
  already has a runtime. A published eval can also use a prepared Trace to Skill
  workspace by exporting `TRACE_TO_SKILL_WORKSPACE` and leaving the URL blank.
- Set `LANE_PROXY` to your CLI API proxy root and `LANE_PROXY_KEY` to its bearer key.
  Use a URL reachable from the hub and verifier containers. The launcher maps the
  pair to `TEAM_MODEL_UPSTREAM` and `TEAM_MODEL_UPSTREAM_KEY`. An exported pair
  takes precedence over the file. To reuse an existing CLI API configuration, leave
  both fields blank and set `LANE_PROXY_ENV_FILE` to its path. Only `LANE_PROXY` and
  `LANE_PROXY_KEY` are read from that file. Choose a proxy serving the roster's APIs.
- Choose `REWARDKIT_JUDGE` and `REWARDKIT_MODEL`. The launcher routes `claude-code`
  and `agy` to the same proxy and allows its hostname in the verifier. Other judges
  use their own credentials exported in the shell. The task defines each seat's model.

```sh
./start.sh --setup
./start.sh --check
./start.sh --dry-run
```

Setup prepares the pinned runtime through uv or checks the existing environment.
It creates a missing `.env` and leaves existing values alone. The proxy check calls
`GET /v1/models` without generating tokens. It checks host access only. Harbor's dry
run checks task and import wiring. The team hub handles model login, so Harbor can
report unresolved agent authentication. Neither check starts agents or tests the judge.

Run `./start.sh` for a live trial. It can incur model charges. Additional Harbor flags
pass through. New jobs go under `jobs/`. Each recorded seat trajectory lives at
`jobs/<job>/<trial>/agent/<seat>/trajectory.json`.
