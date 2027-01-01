# OnceOnly: build spec

**One line:** a tool that checks whether an API lets someone use the same coupon twice, and fails the build if it does.

**Status:** not started. Build this first (Days 1 to 5), then EvenOdds.

## 1. What it does

Many endpoints check something, then act on it: "is this coupon unused?" then "mark it used". If two requests arrive together, both can pass the check. The coupon gets used twice.

OnceOnly:

1. Creates fresh test data, such as a new coupon.
2. Sends about 20 copies of one request so they arrive at almost the same instant. This is one **burst**.
3. Reads the app's data and checks a rule, such as "redemptions is at most 1".
4. Repeats for many bursts, then reports FAIL with evidence, or PASS with its limits stated.

**Who it is for:** backend developers and AI coding agents that write endpoints touching money, stock or one-time codes.

## 2. Scope

**Must have (version 1)**

- Command-line tool: `onceonly run spec.yaml`
- HTTP/1.1 and HTTP/2 timing engines
- YAML spec with setup, race, check and repeat
- Report in the terminal and as JSON
- Demo app with buggy and fixed versions of the same endpoints
- Hosted sandbox with a page where anyone can run a demo in one click
- GitHub Action that fails a pull request when a rule breaks
- MCP server so a coding agent can run tests
- Automated tests, CI/CD, Docker, live deployment, metrics and logs

**Should have (cut this first if late)**

- `onceonly suggest`: a language model reads an OpenAPI file or handler code and proposes specs

**Not in version 1**

- Testing other people's sites from the hosted version
- WebSockets, gRPC, HTTP/3
- User accounts on the sandbox

## 3. Safety rules (never relax these)

- The hosted version can only test its own built-in demo app. It never accepts a URL from a visitor.
- The command-line tool and MCP server allow `localhost` and `127.0.0.1` by default. Any other host needs an explicit `--allow-host` flag, typed by the person running it. The MCP server cannot turn that flag on for itself.
- Cap copies per burst (50) and bursts per run (200).
- The README says: only test systems you own or have permission to test.
- Describe it everywhere as a testing and CI tool.

## 4. Tech stack

| Part | Choice | Why |
| --- | --- | --- |
| Language | Python 3.12+ | The `h2` library gives control over individual HTTP/2 frames |
| Timing | Raw sockets + `h2` | Normal HTTP clients don't let you hold back the last byte |
| API | FastAPI | Simple, async, has built-in API docs |
| Database and queue | Postgres | `FOR UPDATE SKIP LOCKED` is enough, so no Redis |
| Agent access | Official `mcp` Python SDK, version 2 | Supports the current stateless protocol |
| Suggestions | A small, cheap model such as Claude Haiku | It only proposes; the engine proves |
| Tests | pytest | Standard |

Check current versions before installing. Do not rely on memory for the MCP SDK.

## 5. Structure

```
onceonly/
  engine/http1.py      last-byte sync
  engine/http2.py      single-write sync
  spec.py              load and validate YAML
  rules.py             check a rule against a response
  runner.py            setup -> race -> check -> repeat
  report.py            terminal and JSON output
  cli.py
  mcp_server.py
  suggest.py           optional
server/
  api.py               sandbox API and page
  worker.py            takes runs from the queue
demo_app/              buggy and fixed endpoints
action.yml             GitHub Action
tests/
docker-compose.yml
```

## 6. The timing engines (the core; my own work)

**HTTP/1.1, last-byte sync**

1. Open N connections with `TCP_NODELAY` on.
2. Send every request except its final byte. If there is no body, hold back the final byte of the headers.
3. Wait about 100 ms so those bytes arrive.
4. Send all N final bytes in a tight loop.

**HTTP/2, single write**

1. Open one connection and wait for the server's settings. Respect its limit on concurrent streams.
2. Send all headers, and each body except its last byte. Do not end any stream yet. If there is no body, plan an empty DATA frame instead.
3. Wait about 100 ms.
4. Put all final frames in one buffer and send it with one `sendall`. Keep it under about 1,400 bytes so it can fit in one network packet.

**Facts to remember**

- Uvicorn does not speak HTTP/2. For the demo, put Caddy in front or run the app with Hypercorn.
- Choose the protocol automatically: HTTP/2 if the server supports it, otherwise HTTP/1.1.

## 7. Spec format

```yaml
name: coupon-used-once
target: http://localhost:8001
setup:
  - { method: POST, path: /buggy/coupons, json: { code: "{{burst_id}}" } }
race:
  request: { method: POST, path: "/buggy/coupons/{{burst_id}}/redeem" }
  copies: 20
check:
  request: { method: GET, path: "/buggy/coupons/{{burst_id}}" }
  field: redemptions
  op: "<="
  value: 1
bursts: 20
protocol: auto
```

- `{{burst_id}}` is new for every burst, so no reset step is needed.
- Rules use a field, an operator and a value. Never run text from a spec as code.

## 8. Results

| Result | Meaning | Exit code |
| --- | --- | --- |
| FAIL | The rule broke at least once. Show the burst, the value found and the responses. | 1 |
| PASS | The rule held in every burst. | 0 |
| INCONCLUSIVE | No raced request succeeded, or the check could not be read. Never report this as a pass. | 2 |

A PASS must say what it means: after n clean bursts, we are about 95% confident the bug appears in fewer than roughly 3/n of bursts **under these conditions**. With 20 bursts that is 15%. It does not prove the endpoint is safe.

## 9. Demo app: five pairs

Each has a buggy version and a fixed version with the same behaviour otherwise.

| Case | Rule | Fix used |
| --- | --- | --- |
| Coupon | Used at most once | One conditional `UPDATE` |
| Wallet | Balance never below 0 | Conditional `UPDATE` |
| Event seats | Never more than N sold | Row lock |
| One-time code | Accepted once | `DELETE ... RETURNING` |
| Invite | Creates one account | Unique rule |

## 10. Hosted sandbox

**Tables**

- `runs`: id, case name, status (`queued`, `running`, `done`, `failed`), attempts, lease_until, result, created_at, finished_at
- `bursts`: run_id, number, protocol, successes, value found, passed, arrival gap in ms

**Queue rules**

- A worker takes one job with `FOR UPDATE SKIP LOCKED`, then sets a lease.
- Only one run per demo case at a time. Enforce it in the database with a partial unique index, not only in code.
- If a worker dies, the lease expires and another worker retries. After 3 attempts the run is `failed`.
- Retried runs start clean. Never mix bursts from two attempts.

**API**

- `POST /runs` with a case name: starts a run. Rate limited.
- `GET /runs/{id}`: status and report
- `GET /health`, `GET /metrics`

## 11. MCP server

Runs locally over stdio. Tools:

- `run_test(spec)`: runs a spec and returns a short result and a report id
- `get_report(id)`: full evidence
- `suggest_tests(code_or_openapi)`: only if the optional feature is built

Demo to record: an agent writes a coupon endpoint, runs OnceOnly, sees FAIL, fixes it, and sees PASS.

## 12. CI/CD and monitoring

- On every pull request: lint, unit tests, integration tests with Postgres.
- **The tool tests itself:** CI runs every buggy case and requires FAIL, then every fixed case and requires PASS.
- On merge to main: build images, push to GitHub Container Registry, deploy, check `/health`, and go back to the previous image if it fails.
- Metrics: runs by result, run time, queue length, worker last seen.
- Logs: JSON, with the run id on every line.

## 13. Milestones

| Day | Build | Done when |
| --- | --- | --- |
| 1 | Shared setup for both projects (see the Project instructions) | A hello-world version of each app is live over HTTPS and redeploys on merge |
| 2 | Demo coupon pair and both timing engines | The buggy coupon fails and the fixed one never does |
| 3 | Spec, rules, runner, report, command line | `onceonly run` works from a clean install, with all three results tested |
| 4 | Other four pairs, sandbox API, queue, worker, page | Killing the worker mid-run still ends in a correct result |
| 5 | GitHub Action, MCP server, deploy. Then suggestions if time allows | A demo pull request goes red on the bug and green after the fix |

## 14. What to measure (Day 10)

| Measure | How | Compare with |
| --- | --- | --- |
| Arrival gap | Time between first and last request reaching the app; report the median and the worst 5% | Plain parallel requests, last-byte, single write |
| Bugs caught | Bursts that caught each of the five bugs, at least 200 bursts per method | The same three methods, plus k6 |
| False alarms | Same test on the fixed versions | Must be 0 |
| Recovery | Kill the worker 20 times mid-run | No lost or mixed results |

- Run it from a laptop to the cloud server over a real connection, not only on one machine.
- Save the raw results and the script in the repo.
- A throwaway check on one machine with artificial delay of up to 20 ms found: plain parallel 9 of 60 bursts, last-byte 28 of 60, single write 60 of 60. **These are not results to quote.** Without added delay, all three caught it every time.

## 15. Credit and licences

- Timing methods: PortSwigger research, <https://portswigger.net/research/smashing-the-state-machine>. Credit it in the README.
- **Do not copy code** from turbo-intruder (AGPL) or h2spacex (GPL).
- race-the-web, burstproof-api-checker and race-hunter are MIT. Credit anything reused in `NOTICE`.

## 16. Resume bullets (fill in only measured numbers)

- Built OnceOnly, a tool that catches double-spend bugs in web APIs by making requests arrive together; caught seeded bugs in **[X]%** of bursts against **[X]%** for plain parallel requests.
- Runs as a GitHub Action, a hosted sandbox on AWS with CI/CD and monitoring, and an MCP server that lets coding agents test the endpoints they write.
- Designed a Postgres job queue that recovered from **[X]** of **[X]** forced worker crashes with no lost or mixed results.

## 17. I must be able to explain

1. How do requests arrive together over a network?
2. Why does holding back one byte work?
3. Why is a PASS not proof?
4. What is the bug in the buggy coupon, line by line, and why does the fix work?
5. Why check the data instead of comparing responses?
6. Why Postgres for the queue and not Redis?
7. What happens if a worker dies halfway?
8. Why is this not a hacking tool?
9. What does MCP add that the command line doesn't?
10. What would break first with 100 times more users?

**Write by hand, without AI:** the HTTP/1.1 last-byte function, and the buggy and fixed coupon endpoints.
