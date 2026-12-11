# Fixing problems

| You see | Why | Do this |
|---|---|---|
| The lane is not in the Rex app | The app keeps its own host list, apart from the `rex` command's | `./lane show <lane>`, then Add Remote Host… |
| Claude: `Not logged in`, or Codex: `Missing environment variable` | The keys did not reach the seat's shell | `grep -c export ~/.lane-env` in the lane. If the file is short, run `./secrets` and start a new lane |
| Antigravity: `UNAUTHENTICATED (code 401)`, or a sign-in page | It is not signed in. A sign-in that a `local/secrets` passed in lasts an hour | Sign in from its pane, or leave those seats out with `LANE_WITHOUT` |
| Antigravity: `search_web: Error 400 unknown provider for model gemini-3.1-flash-lite-preview` | The proxy does not answer the helper model Antigravity's search uses | Add that model to the proxy; until then the seat fetches the primary pages directly |
| Grok: `Server error: Something went wrong` | Docker's cloud proxy refuses HTTP/2 | `http_compatibility = "http1.1"` under `[network]` in `~/.grok/config.toml` |
| `unable to get local issuer certificate` | The shell did not read `~/.lane-env`, which names Docker's certificate | Open a new shell, and check that `/etc/sandbox-persistent.sh` sources the file |
| `served by a managed integration` from `sbx secret set-custom` | Docker has its own setting for that host | `sbx --cloud secret set <service>` |
| `invalid key` from Tailscale, as `./lane up` runs | The auth key expired, or was made for one use | `./lane rm <lane>`, as it is billing. Put a new key in `LANE_TAILSCALE_KEY` and start again |
| `lane-join: this lane cannot see ...` | Tailscale does not let lanes reach the proxy | `./lane rm <lane>`, as it is billing. Check `LANE_PROXY` and the `tag:lanes` rule in your [access controls](../README.md#your-own-cli-api-proxy), and start again |
| `pre-push: ...` asks for a review | Your repo wants its own review before a first push | Set `LANE_REVIEW` in `.env` and start a new lane |
| A push stops in the pre-push hook on `ERR_PNPM_BAD_PM_VERSION`, a missing tool, or a package that is not installed | The hook needs what the repo pins, and a fresh clone or worktree has not got it all | In the clone or the worktree, `lane-ready --check` names what it finds missing (Node, mise tools, uv packages, pnpm, the hook, and a tool package with its own `setup.sh`), and `lane-ready` fixes those; for any other package, follow the repo's own install steps |
| The orchestrator cannot read Linear | The lane was made before Linear was connected, or with another `LANE_MCP` | Connect it on Docker's MCP page and start a new lane |
| `no tunnel to the board` | Another program has that port, or the lane is stopped | `./lane ls`, then `./lane board <lane>` |
| `could not copy ...` from `./lane` | Postgres is not running on the Mac, or the lane is stopping | `pg_isready`, then `./lane sync <lane>` |
| `lane-done` says "not ending the lane" | The board still has an unmerged PR, a taken ticket or a started ticket with no handoff | Tell the orchestrator to settle what it lists. To end the lane anyway, `./lane rm <lane>` |
| The team ran `lane-done` and the lane is still up | The Mac is not copying it, or a check failed | Read `sync/<lane>.log`. If a check failed, `./lane rm <lane>` tries again. Otherwise, `./lane sync <lane>` |
| `No space left on device` in the lane | Its 30 GB disk is full | Remove the worktrees of merged branches, and caches |
| A seat answers in its own pane and the orchestrator hears nothing | The seat has not read the brief, which gives the reply command | Tell it to read the run's `brief.md` |

To look inside a lane without Rex: `sbx --cloud exec -it <lane> bash`.
