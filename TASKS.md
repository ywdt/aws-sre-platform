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

## Current acceptance status

| Area | Verified | Remaining evidence |
|---|---|---|
| Tooling and application | Unit and isolated PostgreSQL tests, Docker API and worker integration | Reproduction in hosted CI |
| Kubernetes | Existing lightweight lab, server dry run of updated chart | Unassisted first install with archive binding |
| Delivery | Workflow parsing, local image checks and chart rendering | Hosted checks, GHCR push, GitOps sync, live canary success and abort, rollback |
| Observability and SLOs | Synthetic rules, rollout PromQL, mocked observability checks | Full-stack scrape, dashboard, trace, log and alert readback |
| Experiments and response | Isolated k6 tests and synthetic incident summaries | Kind load and scaling, approved fault, paired pages, measured recovery and review |
| Cloud | Local Terraform formatting, provider initialization with backend disabled and validation | Account-specific review, separately approved deployment and teardown |
| Recovery | Host export from Kind, checksum, isolated PostgreSQL restore | Scheduled archive verification, service recovery, actual loss and recovery intervals |
| Portfolio | Reproduction commands and scoped measurements below | Independent clean-lab run and remaining live evidence |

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

## Implementation follow-up on 2026-12-23

### Offline and synthetic checks

- `make test` passed 17 tests. The new cases cover archive timestamps, missing incident measurements, workload classification, controller status, lab refusal, HPA decisions and simulated monitoring responses.
- `make test-rules test-canary` passed six rule groups and four cases using the rendered candidate query. Healthy, degraded, insufficient-volume and absent candidate series were tested.
- Helm lint passed for local, AWS and canary overrides. The pinned monitoring chart rendered with the expected Prometheus and Grafana service names. Canary rendering refused disabled monitoring.
- `make test-terraform` passed with Terraform 1.12.2 and AWS provider 6.10.0. No cloud account, backend, plan or deployment was used.

### Existing Kind lab

- The guarded context reported three Ready nodes, both claims bound, successful database, API and worker rollouts, and two events from the read-only catalog endpoint. One HPA observation showed two current and two desired replicas. No scaling event was demonstrated.
- Server-side dry run accepted all 13 lightweight resources, including the archive volume Job. No release upgrade or fresh bootstrap was performed. The previously created archive-check Job had completed. The CronJob had no scheduled run at observation time.
- A fresh private host export passed archive decoding and checksum verification. No database fault, cluster teardown, GitOps change or hosted release was performed.

### Isolated recovery

`make restore-isolated` loaded the host export into a fresh PostgreSQL 17.6 container without networking. Inventory and reservation state checks passed. The first measured run took 1 second at whole-second resolution including container initialization. This measures the small lab dump. It excludes application cutover, recovery point age and service recovery.

See the [first-install incident review](sre/postmortems/archive-binding.md) for the known storage dependency and its remaining acceptance condition.

### Isolated Docker integration and performance

`COMPARE=1 make test-integration` used the existing `tickets:dev` image, a fresh in-memory PostgreSQL 17.6 instance and k6 1.1.0 on shared container loopback with external networking disabled. Docker reported two CPUs and about 8 GB of memory. Eight concurrent clients submitted 204 requests with 102 distinct keys. Each replay returned the original ID. Workers confirmed 100, marked two sold out and left no pending rows. The HTTP suite used a separate fresh database.

| Profile | HTTP requests | Requests/s | HTTP p95 ms | HTTP p99 ms | HTTP failures |
|---|---:|---:|---:|---:|---:|
| Reservations | 35 | 20.24 | 25.10 | 28.45 | 0 |
| Read smoke | 216 | 8.63 | 25.37 | 29.99 | 0 |
| Baseline 1 | 1,764 | 23.52 | 26.52 | 33.13 | 0 |
| Baseline 2 | 1,759 | 23.44 | 26.63 | 32.53 | 0 |
| Load | 11,980 | 88.74 | 13.03 | 22.59 | 0 |

All six reservation flows passed submission, replay, expected cross-ticket conflict and terminal-state checks. Their end-to-end p95 was 590 ms. The read profiles used 1, 3 and 10 peak virtual users with 100 ms pauses. These closed-loop measurements include ramp periods. The single load run cannot establish saturation, sustained capacity or the effect of autoscaling.
