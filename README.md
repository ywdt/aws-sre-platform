# aws-sre-platform

A ticket reservation service for practicing reliability engineering. Follow one request from a browser through a transactional PostgreSQL queue, measure its effect on an error budget, then test what happens when the database disappears.

**Offline checks** — Seventeen unit tests, six synthetic Prometheus rule groups, four canary query cases and a SQLite transaction recovery drill passed.

**Local deployment** — The three-node Kind lab passed the reservation smoke test and PostgreSQL archive check with `FULL=0`. That run required a manually started archive job during installation. `make local-up` now starts a short Job during Helm installation and upgrades to bind the archive volume and check access as the backup user. Fresh installation with this change still needs live verification. See [the ledger](TASKS.md) for scan results and remaining checks. No cloud deployment is needed to work locally.

## System design

```mermaid
flowchart LR
  B[Browser or k6] --> P[Loopback port forward]
  P --> A[FastAPI replicas]
  A --> D[(PostgreSQL PVC)]
  W[Worker] -->|lock pending and commit| D
  A & W --> O[OTel Collector] --> T[Tempo]
  M[Prometheus] -->|scrape| A & W & K[Node and cluster exporters]
  M --> R[Alertmanager] --> I[Incident receiver]
  G[Grafana] --> M & T & L[Loki]
  C[Alloy] --> L
  Git[GitHub] --> CD[Argo CD] --> H[Helm resources]
  H --> A & W
```

FastAPI serves HTML and JSON. POST /api/reservations/1 with an Idempotency-Key returns a reservation ID. Replaying the key returns the same ID. A different ticket returns 409. GET /api/status/ID returns pending, confirmed or sold_out. Workers use SKIP LOCKED and a conditional stock update. A crash before commit rolls both changes back. JSON logs include correlation and trace IDs. No real payments, personal data or user accounts. Keep this unauthenticated demo isolated.

| Competency | Inspect or demonstrate |
|---|---|
| Infrastructure and FinOps | [Terraform module](terraform/modules/node/main.tf), [cost review and teardown](docs/aws.md) |
| Kubernetes operations | [Helm templates](helm/tickets/templates), probes, HPA, PDB and rollout recovery |
| Delivery and security | [Actions](.github/workflows), GHCR, OIDC, Git reconciliation and restricted pods |
| Observability | [Dashboards](observability/grafana), traces, logs and recording rules |
| Reliability management | [SLIs](sre/slos/README.md), [release policy](sre/error-budget-policy/README.md), [runbooks](sre/runbooks/README.md) |
| Experiments and recovery | [Fault contracts](chaos/README.md), [k6](performance/k6/tickets.js), [restore drill](backup/README.md) |

[Design decisions](docs/design.md) explain the monorepo and operational trade-offs.

## Run locally

Use macOS or Linux with Bash, Make, Python 3.11+, OpenSSL, shasum, Docker with Linux containers, [Kind](https://github.com/kubernetes-sigs/kind/releases/tag/v0.29.0) v0.29.0, kubectl matching your cluster and [Helm](https://github.com/helm/helm/releases/tag/v3.18.4) 3.18.4. Allow internet access to public image and chart registries. Start with 4 CPUs and 10 GiB available to Docker for full mode. This is a sizing suggestion. The cluster uses one control plane and two workers. Remove one worker from kubernetes/local/kind.yaml before creation for a constrained laptop and skip drain.

```bash
make help
make test
make prerequisites
make local-up
make smoke-test
kubectl --context kind-sre-lab -n tickets port-forward svc/api 8080:8080
```

Open http://127.0.0.1:8080. Smoke reserves a real lab ticket. Use FULL=0 make local-up on a fresh lab for application, storage and Metrics Server only. Full mode uses [kube-prometheus-stack](https://github.com/prometheus-community/helm-charts/releases/tag/kube-prometheus-stack-75.15.1), [Argo CD](https://github.com/argoproj/argo-helm/releases/tag/argo-cd-8.2.5), Tempo and the collector. Set TRACE=0, GRAFANA=false, ARGO=0 or LOGS=1 independently before setup. Switches skip installation and do not prune previously installed services. RETENTION=2d is the default. Rebuild with make local-up before GitOps handoff. Verify the context before each operation. Use DELETE_LAB=sre-lab make local-down only to discard the entire lab including PVCs.

### Repeatable checks

| Command | Scope |
|---|---|
| `make test` | Standard-library tests with synthetic data and simulated rollout status |
| `make test-rules test-canary` | Pinned promtool container and the query rendered by Helm |
| `docker build -t tickets:dev applications` then `make test-integration` | Fresh in-memory PostgreSQL, concurrent submissions, reservation replay, worker completion and a read smoke run on isolated Docker loopback |
| `COMPARE=1 make test-integration` | Same checks plus two baseline runs and one load run. Results stay under `.artifacts/isolated/` |
| `make test-terraform` | Terraform 1.12.2 with backend disabled, source files only and no host AWS credentials. Requires registry access |
| `make verify-stack` | Guarded live checks for workload readiness, API and worker scrapes, rule health, a trace and three provisioned dashboards. Use the same TRACE, LOGS and GRAFANA settings as installation |
| `make restore-isolated` | Load the existing host backup into a network-disabled PostgreSQL container and verify inventory |
| `make archive-restore` | Read and verify the newest CronJob dump, check its age and restore into isolated PostgreSQL |

See [acceptance evidence](TASKS.md) for observed outcomes. The isolated integration suite uses the local image, so rebuild after application changes.

### Observe real traffic

```bash
kubectl -n monitoring get pods
kubectl -n monitoring get secret mon-grafana -o jsonpath='{.data.admin-password}' | openssl base64 -d -A
kubectl -n monitoring port-forward svc/mon-grafana 3000:80
```

Sign in locally as admin. Keep the generated password private. Run MODE=baseline make load-test in another terminal. In Grafana open Box Office / application for RPS, errors, latency and queue, infrastructure for throttling, memory and HPA, objectives for burn and remaining budget. Compare a response x-trace-id with Tempo Explore and the API and worker logs. Optional Loki uses Alloy to read ticket pod logs. Metrics and traces are disposable. Incident duration panels require importing incident.prom via the node exporter textfile collector. No sample dashboards are presented as measured screenshots.

| Rolling 30-day objective | Good events |
|---|---|
| HTTP availability 99.9% | eligible responses under 400 |
| P95 ≤ 300 ms | at least 95% in the 0.3 second bucket |
| P99 ≤ 1 s | at least 99% in the 1 second bucket |
| Processing 99.5% | committed decisions per claimed attempt |

The lab cannot certify 30-day compliance with two days of retention. Empty traffic is unknown. Freeze discretionary changes when a budget runs out. Regenerate with python3 observability/grafana/build.py and python3 observability/prometheus/build.py. Run `make test-rules` from the repository root to test synthetic series with the same Docker image as CI. Inspect target health before interpreting ratios.

### Rehearse an incident

1. Confirm smoke passes and backups are readable. Start kubectl -n monitoring logs -f deploy/responder.
2. In a disposable full lab only run ALLOW_CHAOS=sre-lab bash tests/alert. It scales the database to zero for 110 seconds and checks for a new critical database page followed by a resolution with the same alert start time. Allow up to three minutes after workload recovery for notification delivery. Other experiments use ALLOW_CHAOS=sre-lab FAULT=pod make chaos-test.
3. The drill writes an injection-relative summary to `.artifacts/chaos-database-*.json`. It measures page receipt, mitigation, successful smoke and resolved notification separately. Capture first customer impact and human acknowledgement manually. Preserve .artifacts and dashboard ranges. Check recovery with smoke, run the [incident calculator](sre/runbooks/README.md), and complete the [review](sre/postmortems/template.md). The lab receiver logs notifications without contacting anyone.
4. Run make backup then make restore. Inspect .artifacts/restore.log and retain archives outside the cluster. The isolated drill leaves the application database intact.

For an approved full rehearsal in a disposable `kind-sre-lab`, use `ALLOW_CHAOS=sre-lab make accept-lab`. Run before GitOps handoff with monitoring ready and a recent archive available. The sequence checks observability, verifies both backup sources, exercises smoke, reservations, baseline and load, then runs the database fault and verifies monitoring again. It consumes lab inventory, replaces the local backup, creates and removes temporary test resources and interrupts the database for 110 seconds. Keep previous backups separately. Each stage must pass before the next starts. Grant explicit approval before running disruptive or destructive operations.

### Performance and recovery evidence

The disposable in-cluster generator runs [k6](https://github.com/grafana/k6/releases/tag/v1.1.0). Use MODE=smoke, baseline, load, stress, spike or endurance with make load-test. `MODE=reservations make load-test` submits six distinct keys across two clients, repeats each request, expects 409 for a different ticket and polls through confirmation or sold out. The report separates completion latency from HTTP latency and excludes mixed traffic from the highest passing read rate. SECONDS_TEST sets endurance duration. Kind samples go to `.artifacts/k6/` and the comparison goes to `.artifacts/comparison.md`. Each Kind run also records HPA samples and a scaling summary. Set `REQUIRE_SCALE=1` to fail a run unless a requested increase is followed by the corresponding current replica count. The generator targets the API Service. Persistent connections can skew distribution. Check per-pod traffic and generator CPU before interpreting results. Compare repeat runs after warm-up, change one of CPU request, CPU limit, memory ceiling or replica count at a time and record node capacity, HPA and release. Lower CPU requests raise reported utilization at constant demand. More replicas consume memory. Either may affect scheduling and latency. Require repeated steady passes without growing backlog before quoting sustainable throughput. MEASURED_RPS with make aws-cost-estimate is meaningful only for comparable measured infrastructure and traffic. The isolated comparison in the ledger measures Docker loopback. Cluster capacity, savings and AWS performance remain unknown.

One offline PYTHONPATH=. python3 tests/recovery.py run measured **0.735 ms** from a synthetic SQLite transaction abort through reopen and verified retry. The test forced failure after decrement, verified rollback to 100 tickets, then verified 99 after one completion. This is a local SQL invariant check. The [ledger](TASKS.md) records an isolated PostgreSQL restore. Live crash recovery and service recovery remain unmeasured.

### Delivery

The verification workflow runs on pushes and pull requests. Release requires a successful push verification for the selected main commit. Inspect checks before manually dispatching it. It pushes an amd64 image and commits gitops/release.yaml. Grant narrowly scoped package and repository write access, permit the release commit and make the GHCR package public for anonymous pulls. Use an amd64 lab for that image. With the commit available, run REPO=https://github.com/OWNER/REPO bash gitops/sync against the full local cluster. Argo takes ownership of the rendered resources. Fetch the release commit locally and run `REVISION=<40-character-release-commit> make verify-gitops`. This compares the synced revision and workload images with the release manifest and waits for healthy status. Repeat with the revert commit after rollback. Stop manual Helm changes and disable reconciliation before chaos. Revert the release commit to roll back after checking schema compatibility. Require protected branches and review of workflow and chart changes.

For optional canary on a fresh local deployment install the [Rollouts controller](https://github.com/argoproj/argo-rollouts/releases/tag/v1.8.3) in argo-rollouts using its release install.yaml. Set canary to true in kubernetes/local/values.yaml before first deployment. Inspect kubectl -n tickets get rollout api -w during image change. The controller approximates 50% by replica count. Keep monitoring enabled and use at least two replicas. During subsequent updates keep eligible traffic flowing across connections, for example with `MODE=endurance SECONDS_TEST=300 make load-test`. After 90 seconds the analysis samples the candidate every 30 seconds. Three one-minute windows must each show at least 20 estimated requests and 99.9% availability. Missing samples or insufficient traffic fail the gate. Failed analysis aborts promotion and returns traffic to stable replicas. The desired Git revision still needs reverting. For a manual abort use `kubectl argo rollouts abort api -n tickets`. The invalid-image chaos scenario requires a Deployment.

### AWS and production

**Stay local unless explicitly approved.** The [AWS guide](docs/aws.md) covers eligibility, Terraform plan and apply, SSM installation, budget notifications, remote state and teardown. The AWS exercise uses one encrypted 12 GB root disk, K3s with Traefik, in-cluster PostgreSQL and short retention. Illustrative gross cost is $19.794 for 730 hours before credits and extras. It has no node redundancy. Node loss may destroy all data.

```mermaid
flowchart TB
  Users --> ALB[Public ALB across AZs]
  subgraph VPC
    ALB --> A[Private AZ A nodes] & B[Private AZ B nodes] & C[Private AZ C nodes]
    E[EKS managed node groups or Karpenter] --> A & B & C
    A & B & C --> DB[(RDS Multi-AZ)]
    S[Secrets Manager with workload identity] --> E
    E --> O[Redundant collectors and alert routers]
    O --> M[HA metrics logs traces and Grafana]
    DB --> V[Encrypted backups and PITR]
  end
```

This reference has no deployment target. Add topology spread, disruption budgets, redundant egress, private control-plane access, TLS, WAF, external probes and regular restore drills. Size capacity for one AZ unavailable and validate cost and failover before committing to production SLOs.

### Security and troubleshooting

- Application containers use non-root identities, read-only root filesystems and no API tokens. Database credentials are randomly generated per cluster. The migration init container uses admin access. Protect pod creation, exec, Secrets and local Docker access. Default Kind networking does not enforce policies. K3s enables DB ingress isolation. Metrics Server skips kubelet TLS verification only in Kind.
- For missing tools run make prerequisites. For Pending pods inspect kubectl describe pod, nodes and PVCs. For image errors confirm architecture and Docker context, then reload the image into Kind. If initialization fails inspect kubectl -n tickets logs deploy/api -c migrate and db-0 logs. Retain the original credentials with persisted volumes.
- For blank dashboards inspect ServiceMonitor selection, target labels, time range and datasource UID. Check kubectl top pods -n tickets after Metrics Server warms up. For port conflicts stop existing forwards. After interrupted chaos inspect node cordons, db replicas and image revisions before retrying.
- Dependencies include pinned direct versions. Transitive Python packages, action major tags and image tags can change. Review security advisories, lock digests and regenerate a provider lockfile on an online host before any shared deployment. Scan failures require investigation.
