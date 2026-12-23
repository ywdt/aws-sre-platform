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
3. See the local verification below for Helm, Kind and smoke results.
4. Workflow YAML and GitOps shell parsed. CI, GHCR and sync pending.
5. Three dashboards generated, optional service JSON parsed. No live scrape evidence.
6. Generated rules and checked burn arithmetic. promtool unavailable.
7. Scripts parsed. No k6 run or measured throughput or recovery.
8. Incident arithmetic passed synthetic test. Webhook delivery pending.
9. Offline cost and missing-input refusal checked. Terraform missing. Account untouched.
10. Backup scripts parsed. Restore blocked at lab guard. No live RPO/RTO measurements.
11. README links, Bash and JS syntax, Python compilation, Go template rendering plus YAML parsing for both profiles, four offline unit tests passed. SQLite drill 0.735 ms. Git init denied by workspace. Network and missing runtimes block dependency, CI and live gates above.
Performance runner revised to target the in-cluster Service. Synthetic report rendering and updated syntax passed. No k6 run.

## Local verification on 2026-12-23

- Image checks on Kiri — `tickets:dev` (ID prefix `47bd070d5946`) passed pip check and the read-only, network-disabled API import. Trivy 0.77.0 found zero Critical findings and 53 High Debian package findings across 16 distinct IDs with no fix listed. The CI filter for fixable High and Critical findings passed.
- Live Kind checks — All three nodes were Ready. Both API replicas and the worker ran the scanned image. PostgreSQL was ready, both volumes bound, and the reservation smoke test confirmed a reservation after replaying the same key.
- First installation — Kind's standard storage class waits for a consumer. Helm waited on the archive claim until the CI archive job ran in a second shell during installation. The job completed.
- The lightweight profile skipped monitoring and tracing. Restore, PostgreSQL concurrency, load testing, hosted CI and AWS remain unverified.

## Archive volume follow-up

- Offline verification — Helm lint and rendering passed for the local storage check. The Job mounts the archive claim without database credentials. Helm waits for it to complete before returning from `make local-up`.
- Pending live verification — On a fresh Kind lab, confirm the claim binds without intervention before CI creates the separate archive dump Job. The earlier manual run does not validate this change.

## Alert verification follow-up

- Offline verification — `make test` passed four unit tests. `make test-rules` passed six synthetic groups with promtool 3.5.0, including repeated worker failures, missing targets, partial API outages and recovery. CI uses the same Make target.
- Pending live verification — Confirm service labels on scraped targets, controlled alert delivery and recovery in the designated Kind lab. No live alert or incident timing was measured here.

## Responder verification follow-up

- Offline verification — Eight tests passed with `make test`. Synthetic HTTP requests exercised both webhook routes, rejected malformed requests, checked label retention and verified delivery when a mocked pod lookup failed. The drill matcher rejected stale, unrelated and out-of-order notifications. Responder manifests rendered with optional tracing and logs enabled and disabled.
- Pending live verification — In the designated disposable lab, verify Alertmanager delivery, pod diagnostics and paired firing and resolved database pages. No fault was injected for these checks.
