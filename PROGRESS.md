# Progress

## Works
- Hello-world server with `/` and `/health`, and three tests.
- Merging to `main` deploys to https://onceonly.16-4-100-245.sslip.io, a temporary address until we have our own domain.
- A broken version rolls back by itself. On 2027-01-01 we merged a version that crashed on start. The server went back to the previous commit, and the app was down for about 36 seconds.

## Next
- Finish Day 1: send metrics and logs to Grafana Cloud.
