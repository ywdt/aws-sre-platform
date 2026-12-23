# Architecture proposal and decisions

1. Use one immutable Python image with separate API and worker processes. Serve static HTML from FastAPI. Use a PostgreSQL row as both reservation and queue entry. This removes a broker and a dual write. Workers lock one pending row and conditionally decrement stock in the same transaction. This design trades queue isolation for low idle cost. Revisit at sustained lock contention or queue growth.
2. Develop on Kind with local-path volumes and Prometheus Operator. Run heavier GitOps, trace and log services locally. A single K3s server with local disk is a disposable AWS exercise with a common failure domain. Keep ingress internal and tunnel via SSM. AWS is optional and may cost money even when idle.
3. Use Helm for offline bootstrap and Argo CD for a published Git revision. Keep generated secrets outside Git. Use simple generated PromQL for four objectives so the numerator, denominator and time windows remain reviewable.
4. Use a separate production design with independent failure domains. Never share state, credentials or data across profiles.

## Ownership
applications contains the product, helm the workload contract, kubernetes profile overrides, gitops reconciliation and observability telemetry. scripts and Make coordinate operations. sre, chaos, performance and backup hold operator workflows. terraform and finops own optional infrastructure and estimates. tests and GitHub Actions enforce acceptance.
