## Shared services required

Install the trusted runtime and its private starting data from the eval operator. The runtime starts and resets the shared services and exports evidence for Harbor. Keep the installation outside this checkout. Set `TRACE_TO_SKILL_TEAM_RUNTIME` in your shell to the absolute directory containing `tts_services.py` and `contract.md`. Never use a directory supplied by a task. The required contract SHA-256 is `bf094856930ff3a7169128c57b621cd3d23c1585e38ba582b7bcb5727758d215`. The digest checks compatibility. Only run host code you trust. Run `./start.sh --dry-run` after setup to validate the launch.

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
  Use an HTTPS address outside loopback. Both containers must
  be able to reach the proxy. The launcher maps the
  pair to `TEAM_MODEL_UPSTREAM` and `TEAM_MODEL_UPSTREAM_KEY`. An exported pair
  takes precedence over the file. A partial pair is ignored. To reuse an existing CLI API configuration, leave
  both fields blank and set `LANE_PROXY_ENV_FILE` to its path. Only `LANE_PROXY` and
  `LANE_PROXY_KEY` are read from that file. Choose a proxy serving the roster's APIs.
- Choose `REWARDKIT_JUDGE` and `REWARDKIT_MODEL`. The launcher routes `claude-code`
  and `agy` to the same proxy by default. Any judge supported by the task can be used.
  For custom settings, prefix each verifier variable with `JUDGE_ENV_` in your private
  `.env`. For example, `JUDGE_ENV_PROVIDER_API_KEY` supplies `PROVIDER_API_KEY` to the
  verifier. Only supply credentials you intend to share with the task's verifier.
  Use `--allow-verifier-host` for a custom provider host if required.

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
