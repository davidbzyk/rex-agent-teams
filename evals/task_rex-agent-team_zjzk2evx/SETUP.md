# Running this team eval

Run `./start.sh --help` to see the options before setup.
Use a trusted checkout. You need Python 3, Git, uv and access to the Team Harness
repository and its Harbor dependency. For a live trial, start Docker and make the
task's verifier image available locally.

```sh
cp -n .env.example .env
chmod 600 .env
```

Edit `.env` beside `start.sh`. Use one literal value per line. No shell commands
or variable expansion are evaluated. Keep this file and raw job logs private.

- For a clone, set `TEAM_HARNESS_GIT_URL` and `HARBOR_GIT_URL` to the HTTPS clone URLs
  for Team Harness and its Harbor fork. Obtain them from the maintainer. Authenticate
  through Git without credentials in either URL. Alternatively export
  `TRACE_TO_SKILL_WORKSPACE` to read those URLs from its configured eval interpreter.
  Only the private builder launcher uses the builder's environment directly.
- Set `LANE_PROXY` to your CLI API proxy root and `LANE_PROXY_KEY` to its bearer key.
  Use HTTPS for remote hosts. HTTP works only on loopback. Both containers must
  be able to reach the proxy. The launcher maps the
  pair to `TEAM_MODEL_UPSTREAM` and `TEAM_MODEL_UPSTREAM_KEY`. An exported pair
  takes precedence over the file. A partial pair is ignored. To reuse an existing CLI API configuration, leave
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

The launcher uses the host's Python 3 standard library. In a clone, setup reads
the Python release from the header of `requirements.lock` for Harbor alone. It runs
`uv pip sync` in a dedicated `.eval-venv/`. Each launch syncs
this environment, so keep other packages elsewhere. To change Python versions,
move the old directory aside before setup. Git ignores the installation and `.env`.
Setup creates a missing `.env` and preserves existing settings.

The proxy check calls
`GET /v1/models` without generating tokens. It checks host access only. Harbor's dry
run checks task and import wiring. The team hub handles model login, so Harbor can
report unresolved agent authentication. Neither check starts agents or tests the judge.

Run `./start.sh` for a live trial. It can incur model charges. Additional Harbor flags
pass through. New jobs go under `jobs/`. Each recorded seat trajectory lives at
`jobs/<job>/<trial>/agent/<seat>/trajectory.json`.
