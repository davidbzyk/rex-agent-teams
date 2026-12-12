# Cloud lanes

A lane is one VM in Docker's cloud (8 CPUs and 16 GB, unless you say otherwise) with one repo in it and the whole agent team open in Rex. The agents don't run on your Mac: you watch their terminals in its Rex app, and it keeps a copy of their record. When the team is finished, it ends its own lane, and your Mac keeps the logs. **A running lane spends Docker credits, working or not.**

```
./lane up <lane> [owner/repo]     # start one, in about a minute; prints the address to open in Rex
                                  # name it after its board: it goes on with the board of the last lane of that name
./lane board <lane>               # open its board in your browser
./lane ls                         # what is running; lanes.csv keeps each lane's ssh address and board link
./lane rm <lane>                  # end one yourself: save its logs, check them, delete it
```

- [Starting a lane](docs/starting.md): opening a lane in Rex, who can read your keys, changing the image
- [Ending a lane](docs/ending.md): how a lane ends, what is saved and where
- [Fixing problems](docs/problems.md): what you see, why, and what to do

## Set up, once per Mac

You need an Apple silicon Mac, a git clone of this repo, Docker, Docker's [`sbx`](https://docs.docker.com/ai/sandboxes/) command, the Rex app and its `rex` command, `jq`, Postgres 18 running on the Mac, and `gh` signed in. Run everything from this folder, `plugins/rex-agent-team/docker-sandbox-environments`, in the clone: an installed plugin's folder is replaced at each update, and your keys in it would go too.

1. Sign in to Docker and let SSH reach its cloud. The second command adds one `Include` line to `~/.ssh/config`.
   ```
   sbx login
   sbx --cloud setup ssh
   ```
2. Make your settings file, `.env`, and fill it in. The [next section](#your-settings) says what goes in it.
   ```
   cp .env.example .env && chmod 600 .env
   ```
3. Give lanes your keys. A lane gets them only when it is created, so do this first.
   ```
   ./secrets
   ```
4. Build the image and upload it.
   ```
   ./build
   ./lane upload
   ```

Then [start one](docs/starting.md#start-one).

## Your settings

Everything about your build is in `.env`, which git ignores. Only `LANE_REPO` and a key for each model you use are needed. [`.env.example`](.env.example) explains every setting.

**A quiet lane:** your Mac stays connected to a running lane, however quiet, so it keeps billing and a late `lane-done` still ends it. `lane-done` takes no arguments; with any, `--help` included, it only prints its usage. It also refuses, and lists why, while `board left` names anything: a PR with no merge recorded, a ticket still taken, a started ticket with no handoff. `./lane rm` ends a lane whatever is left. With nothing new in its record for `LANE_IDLE` seconds (1200 by default), your Mac types a nudge to its orchestrator and shows a notification, and again each time that passes. **How long a lane lives:** Docker ends every lane 24 hours after it was made, and `LANE_TTL` (23h50m by default, the longest Docker takes) is how long one may sit idle. With an hour of the 24 left, your Mac tells the orchestrator once to wrap up: finish or park each ticket, push, write the handoff, then run `lane-done`. When a lane ends, each pane it can read is saved as HTML in `lane-saved/panes/` (see [Ending a lane](docs/ending.md)).

| To choose | Set |
|---|---|
| The GitHub repo a lane clones | `LANE_REPO=owner/my-repo` |
| What to run in the fresh clone, after `lane-ready` | `LANE_SETUP="make install"` |
| How a ticket is reviewed before its first push | `LANE_REVIEW="make review"` |
| Which agents to leave out | `LANE_WITHOUT=neon,hydrogen,grok` |
| Roster B in place of roster A, for one lane | `LANE_ROSTER=b` ([roster B](docs/starting.md#roster-b)) |
| A GPT-6.3 Astra orchestrator (roster C), for one lane | `LANE_ROSTER=c` ([roster B](docs/starting.md#roster-b)) |
| Your API keys | `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `DEEPSEEK_API_KEY` |
| Your own CLI API proxy | `LANE_PROXY`, `LANE_PROXY_KEY`, `LANE_TAILSCALE_KEY` ([below](#your-own-cli-api-proxy)) |

GitHub needs no setting: `./secrets` uses your `gh` sign-in.

**Python:** the team's own scripts need 3.14, which Docker's image has. If your repo has a `uv.lock`, its code runs on the version it asks for, which `uv` installs.

**The repo's pre-push hook:** a lane clones the repo and runs `lane-ready` in it, so the hook can pass on a seat's first push without `--no-verify`. `lane-ready` reads what the repo pins: the Node in `.nvmrc` (an exact version, a major, or an alias such as `lts/*`), the tools in `mise.toml`, the packages in `uv.lock`, each folder's `packageManager` pnpm (fetched with corepack, and made corepack's default when the whole repo pins one version, so `pnpm --dir web` works from the root), git's `core.hooksPath` (the relative `.githooks`, so each worktree runs its own hook) when the repo has `.githooks/pre-push` and git does not resolve the hooks folder to the checkout's own `.githooks`, and each tracked `setup.sh` that sits beside a `package.json` and a `pnpm-lock.yaml`, run in the checkout being prepared by its own interpreter (bash when its first line names bash, itself when executable, else `sh`) and followed by a check that pnpm itself, offline, says the tool's installed packages match its lockfile (with the `verify-deps-before-run` setting pnpm 10 added; a folder that pins an older pnpm, which ignores the setting, is named as not checkable). The commands `lane-ready` runs (`setup.sh`, `make`, `mise`, `uv`, corepack) run without the lane's tokens and keys (any variable named like a token, key, secret or password is dropped first); `LANE_SETUP` and `lane-setup` run after it with them. It fixes what it can and names what it cannot. `lane-ready --check` changes nothing and exits 1 if anything is missing: the lane sets that as the run's `setup_check`, so the orchestrator hears about it before a seat pushes. A seat runs `lane-ready` in each new worktree, which needs its own `.venv`.

**Browser:** every agent has a headless one, `lane-browser`. It is signed in to nothing until you hand it your own sign-ins, one admin and one ordinary user, which the brief tells every seat to load. On your Mac, sign in to the site in a visible browser (with its two-factor step) and save it, once for each user:

```
PLAYWRIGHT_CLI_SESSION=admin npx -y @playwright/cli@0.1.25 open --headed https://<site>
PLAYWRIGHT_CLI_SESSION=admin npx -y @playwright/cli@0.1.25 state-save local/auth-admin.json
```

The same with `user` and `local/auth-user.json`. `local/` stays out of git. Every `./lane up` puts both in the lane's home folder, readable by its user alone, before any seat starts; they never go in the image. Each file is a live session that any seat can use, and some sites tie a session to the machine or address that made it. A lane's save never takes them.

**Context:** Claude Code and Pi seats compact their conversation at about 400k tokens and Antigravity seats at 800k, not near the end of a 1M window. Claude Code reads `autoCompactWindow` in `home/.claude/settings.json`, Pi reads `compaction.modelOverrides` in `home/.pi/agent/settings.json`, and Antigravity reads `AGY_CLI_AUTO_COMPACT_OVERRIDE` from the image. Codex and Grok compact on their own, earlier. A change reaches lanes after `./build` and `./lane upload`.

**Second AI:** it runs inside the lane, on the lane's own Claude login (your proxy, when the lane uses one), and what it calls out is part of the record your Mac copies. See [A second AI checks every seat](../../../README.md#a-second-ai-checks-every-seat).

## Your own CLI API proxy

Optional. If you run a proxy that answers with your CLI logins, such as [CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI), lanes can call it over [Tailscale](https://tailscale.com). Every agent then uses it, with its one key, and the lane gets no other model key or login. GitHub still comes from Docker, which `./secrets` gives your `gh` sign-in. It has to answer every model in the roster. Antigravity calls it as the Gemini API, so its models get a `gemini-api://` name in the lane.

1. In Tailscale's [access controls](https://login.tailscale.com/admin/acls), make a tag for lanes and let it reach only the proxy:
   ```
   "tagOwners": {"tag:lanes": ["autogroup:admin"]},
   "grants": [
     {"src": ["autogroup:member"], "dst": ["*"], "ip": ["*"]},
     {"src": ["tag:lanes"], "dst": ["<the proxy's Tailscale IP>"], "ip": ["tcp:8317"]},
   ],
   ```
   **Take out the rule Tailscale starts you with**, from `*` to `*`. With it, an agent in a lane can reach every machine you have. If other machines of yours have tags, give those their own rules.
2. Make an [auth key](https://login.tailscale.com/admin/settings/keys): **Reusable**, **Ephemeral**, and tagged `tag:lanes`. It lasts 90 days at most.
3. Put all three in `.env`:
   ```
   LANE_PROXY=https://my-server.my-tailnet.ts.net:8317
   LANE_PROXY_KEY=<a key the proxy gives its users>
   LANE_TAILSCALE_KEY=tskey-auth-...
   ```

Every new lane uses them. To stop, empty `LANE_PROXY`. A lane that is already running keeps its access until you end it. An image from before this needs a new `./build && ./lane upload`.
