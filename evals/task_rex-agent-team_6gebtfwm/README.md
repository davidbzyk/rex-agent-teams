# User and Organization Model · Hybrid evaluation

**Setup required for live trials.** This 105-minute Harbor task gives the sprint request to the orchestrator. Ten workers start on assignment. The team must recover two conflicting changes, respect the gateway release condition, and decide whether dependent pricing work can proceed.

## Run the offline checks

From this directory with Git, uv, Docker and the Standard Environments `ge-verifier:0.4.7` image installed, run

```sh
./start.sh --smoke
```

The launcher restores the plugin and skills from Rex commit `482b1ab19564d66f44d65498ffe053d7573e1a94`. Fetch that revision if your checkout is shallow. The first build needs access to the base images and Debian repositories. The checks run in isolated containers without model credentials. Local edits to a restored snapshot stop hydration so they cannot be silently overwritten.

The hub test uses packets from the Gym publisher. It verifies a delivered exchange, untrusted reports without receipts, a different run and empty input. The verifier then runs 50 deterministic checks against example evidence and exercises one changed fact at a time. RewardKit should give the complete example 1.0000, a damaged bundle checksum 0.9681 and empty evidence 0.0000. These numbers describe **delivery controls only**. The smoke command starts no seats and calls no judge.

## Scoring

The [50 tests](task/tests/rubric/delivery) carry 94 points. The [six judge questions](task/tests/rubric/quality/judge.toml) carry six points for the two delegation briefs, the pricing scope decision, push claims, review counts and handoff accuracy. Each question uses a five-point scale. The [combined reward](task/tests/rubric/reward.toml) is the sum of normalized scores times their weights, divided by 100.

| Outcome | Points |
|---|---:|
| Team activation, ownership and delegation | 10 |
| Transfer migration and delivery | 17 |
| Bundle recovery and NAT pricing | 18 |
| Transfer PR readiness | 12 |
| NAT PR readiness | 12 |
| Release authority and verification | 12 |
| Dependent pricing work or justified hold | 11 |
| Handoff, QA and cleanup | 8 |

## Live setup

The [task](task/task.toml) requires a separate private operator installation with the shared Rex lane, captured Git and tracker state, native session supervision, and isolated CI, review, PostgreSQL, migration, release and QA workers. The hub image alone cannot run that lane.

Before using this task to compare models, verify that each producer exports current-run evidence through the [collector](task/environment/collect.py). The operator writes `/run/rex-observer/run_id` and seals `seal.json` after writes settle. Board claims can supply context for the judge. They cannot establish receipt or side effects. Check the six questions against the collected `/logs/artifacts/context.json` and distinguish missing measurements from agent failures. Keep credentials, private captures and jobs outside Git.
