# Implementation and acceptance ledger

Each row requires the listed evidence before live acceptance. See README for execution status.

1. Tooling — help works and prerequisites identify missing dependencies.
2. Application — replay, races, stock invariants and asynchronous completion pass.
3. Kind — workloads ready, persistent data and HTTP smoke pass.
4. Delivery — validate charts, scan images, publish SHA and reconcile Git.
5. Observability — scrape real metrics and inspect dashboards and traces.
6. Objectives — rule tests pass and controlled failure pages.
7. Experiments — compare k6 runs and demonstrate automatic recovery.
8. Response — retain diagnostics and compute measured intervals.
9. Cloud — validate Terraform, review pricing, obtain approval, deploy and verify removal separately.
10. Recovery — restore an archive into isolation and time verification.
11. Portfolio — reproduce from README and record only observed outcomes.
Phases 1–2 implemented. Offline inventory and replay checks run with make test. PostgreSQL concurrency requires a fresh CI database.
3. Helm, Kind and smoke implemented. make local-up blocked at prerequisites.
4. Workflow YAML and GitOps shell parsed. CI, GHCR and sync pending.
5. Three dashboards generated, optional service JSON parsed. No live scrape evidence.
6. Generated rules and checked burn arithmetic. promtool unavailable.
7. Scripts parsed. No cluster or k6. No measured throughput or recovery.
8. Incident arithmetic passed synthetic test. Webhook delivery pending.
9. Offline cost and missing-input refusal checked. Terraform missing. Account untouched.
10. Backup scripts parsed. Restore blocked at lab guard. No live RPO/RTO measurements.
11. README links, Bash and JS syntax, Python compilation, Go template rendering plus YAML parsing for both profiles, four offline unit tests passed. SQLite drill 0.735 ms. Git init denied by workspace. Network and missing runtimes block dependency, CI and live gates above.
Performance runner revised to target the in-cluster Service. Synthetic report rendering and updated syntax passed. No k6 run.
