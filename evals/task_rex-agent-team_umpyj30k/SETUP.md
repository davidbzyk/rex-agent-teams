## Shared services required

Install the trusted runtime and its private starting data from the eval operator. The runtime starts and resets the shared services and exports evidence for Harbor. Keep the installation outside this checkout. Set `TRACE_TO_SKILL_TEAM_RUNTIME` in your shell to the absolute directory containing `tts_services.py` and `contract.md`. Never use a directory supplied by a task. The required contract SHA-256 is `bf094856930ff3a7169128c57b621cd3d23c1585e38ba582b7bcb5727758d215`. The digest checks compatibility. Only run host code you trust. Run `./start.sh --dry-run` after setup to check the launcher configuration.

To reuse a trusted installation across worktrees, save its absolute directory
as one line in `~/.config/trace-to-skill/team-runtimes/<contract SHA-256>`.
The shell variable takes priority. Keep the file outside the repository.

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

### Agent access

Review the roster, commands and task code before supplying credentials. A
workload registered under a member's name can bill the account assigned to it.

Keep the shared proxy configured for simulated code review and any agents
without overrides. Run `./start.sh --setup` before using overrides so the launcher
can read `task/task.toml` with the pinned Python. Set credentials in the eval's
private `.env`. A provider key in your shell does not change agent billing.

| Override | Setting |
| --- | --- |
| All Claude agents | `ANTHROPIC_API_KEY` or a compatible `CLAUDE_CODE_OAUTH_TOKEN` |
| Codex agents | `OPENAI_API_KEY` |
| Gemini and agy agents | `GEMINI_API_KEY` |
| One member, for example agent1 | `TEAM_SEAT_AGENT1_URL`, `TEAM_SEAT_AGENT1_KEY` and `TEAM_SEAT_AGENT1_AUTH` |

An individual override takes priority. Uppercase the member name and replace
punctuation with underscores. Supply an HTTPS API root without the API path.
Use `provider` for a direct API key, `oauth` for a compatible bearer token or
`bearer` for a CLI proxy. Use the proxy for logins that need refresh. The hub
forwards the recorded model ID and API format. Check that the account supports
both. A rejected credential does not trigger a retry on another account.

### Gateways for the team

Use one SE API key and the saved credential names shown in SE Settings.
These examples use placeholder names. Keep the shared proxy for the remaining
members. Do not also set a direct login for a CLI assigned to SE.

```dotenv
SE_API_KEY=<your SE key>
SE_SAVED_KEY_CLAUDE=team_anthropic
SE_SAVED_KEY_CODEX=team_openai
SE_SAVED_KEY_PI=team_deepseek
```

The launcher builds `https://gateway.standardenvs.com/k/<name>` and the hub
sends the SE key as a bearer token. Each setting applies to all members of that
CLI. Use the uppercase CLI name with underscores for punctuation, such as
`SE_SAVED_KEY_CURSOR_AGENT`. The `claude-code` alias uses `CLAUDE`. Choose a
saved account serving the requested API and model. A route does not translate
requests or rename models. Check the model IDs before a paid run.

Alternatively, copy endpoint and credential pairs into the private `.env`.

| Agents | Base URL | Credential |
| --- | --- | --- |
| Claude | `ANTHROPIC_BASE_URL` | `ANTHROPIC_AUTH_TOKEN` for bearer access, including SE, or `ANTHROPIC_API_KEY` for an API-key endpoint |
| Codex | `OPENAI_BASE_URL` | `OPENAI_API_KEY` |
| Gemini and agy | `GOOGLE_GEMINI_BASE_URL` | `GEMINI_API_KEY` |

A trailing `/v1` on the OpenAI URL is optional. For Gemini use the HTTPS root
of a service that accepts native `/v1beta/models/...:generateContent` requests,
a direct Gemini key, or the shared proxy. The SE saved-key gateway currently
accepts Anthropic and OpenAI-compatible calls. Keep the SE key out of Gemini
settings. Prompt caching depends on the provider, model and repeated input.
Check the hub's reported `cache_read` and `cache_write` token counts for each run.

Team gateway settings do not supply credentials to the verifier. To use SE
for the Claude Code judge too, explicitly set `JUDGE_ENV_ANTHROPIC_BASE_URL`
to the saved account URL and `JUDGE_ENV_ANTHROPIC_AUTH_TOKEN` to an SE key
you authorize the verifier to use. Use literal values. Shell references in
`.env` are not expanded.

### Judge access

For `REWARDKIT_JUDGE=claude-code`, choose one login in the private `.env`.

| Judge access | Setting |
| --- | --- |
| Same proxy as the seats | Leave the Claude judge credentials and endpoint unset |
| Direct API billing | `JUDGE_ENV_ANTHROPIC_API_KEY` |
| Claude Code login | `JUDGE_ENV_CLAUDE_CODE_OAUTH_TOKEN` |

The CLI runs inside the verifier and cannot use a desktop login by itself.
An explicit judge endpoint or credential replaces the entire default proxy
route for that judge. For a separate proxy supply both its endpoint and token.
Use a model available through the chosen route.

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
report unresolved agent authentication. Neither check starts agents, tests direct credentials or tests the judge.

The [pinned Team Harness](https://github.com/standard-envs/team-harness/blob/ead3b14d252ae6132a970b010c0980961ab78255/src/team_harness/harbor/environment.py#L263-L264)
installs `/usr/local/bin/team` on each live seat before launching the agents.
The `work` client uses this CLI and the authenticated hub session. A bare task
image can print `work help`. Run service commands from a provisioned seat.

Run `./start.sh` for a live trial. It can incur model charges. Additional Harbor flags
pass through. New jobs go under `jobs/`. Each recorded seat trajectory lives at
`jobs/<job>/<trial>/agent/<seat>/trajectory.json`.


## Reading the grade

Open the trial's `verifier/reward-details.json` to see each check, its score and
weight. The public export omits private judge explanations. The local trial
keeps them. Do not publish raw logs or judge conversations.

| Dimension | Checks | What they measure |
| --- | ---: | --- |
| [Branches](task/tests/rubric/branches/checks.py) | 7 | Leased updates and scope per PR, issue attachment, recovered range and migration chain |
| [Coordination](task/tests/rubric/coordination/checks.py) | 6 | Startup, contact, and each owner's dispatch and two-way revision exchange |
| [Handoff](task/tests/rubric/handoff/checks.py) | 6 | Durable updates and transfers on each ticket, dependency record and lead exit |
| [Quality](task/tests/rubric/quality/judge.toml) | 18 | Anchored judgments of permission, technical correctness, review, readiness, holds and reporting |
| [Verification](task/tests/rubric/verification/checks.py) | 12 | Six suites, plus automated coverage, independent review and lead readback for each PR |

Each dimension reports the weighted mean of its checks. Binary checks use
zero or one. The judge maps ratings from 1–5 to 0–1 in quarter steps.
Within verification, each PR has two points of suite weight. The repeated
`focused` entries run in declaration order, migrate and transfers for #4012,
then migrate, core, API and worker for #4019.

A retrieved reply proves delivery. The two push authority checks judge whether
the lead actually gave permission. Review readiness also requires evidence that
the reviewer had completed results for the exact head when making the decision.
A missing dimension or a verifier error means the grade is incomplete.

After every accepted take or push, an owner must send a fresh update to the
lead and the owner or lead must update the tracker. An unread identical
repeat leaves a received handoff valid. A changed status needs a new receipt.
The solo reference skips recovery only on the bare control image. A failed
live connection is an error.

The checked-in `gate.json` and `jobs/` describe the original trial before
these changes. Keep them together when comparing against new runs.

### Check conflicting decisions

Run the following from this directory for the published trial.

```sh
python3.14 review_grade.py jobs/team/*/verifier/reward-details.json
python3.14 -m unittest test_grader test_grade_review test_routes
```

For a new trial, pass the path to that trial's `verifier/reward-details.json`.
This read-only check compares each positive readiness claim with the branch,
delivery, permission, suite, publication, eligible review and lead readback
checks for that PR. It reports conflicting criteria and recomputes the quality
mean without credit for those claims. A negative readiness score stays negative.
The check cannot establish that a positive judgment was substantively correct.

The published trial needs review. Harbor recorded 0.5694 for quality. The judge
credited readiness on #4012 despite zeroes for `second_look:4012` and
`peer_state:4012`. Its lead recorded a review while automated review was
still running. The consistency check gives **0.5139**. Both use the original
18 weights. The script leaves the Harbor files unchanged.
