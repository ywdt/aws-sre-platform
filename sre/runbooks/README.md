# Response guide

Critical pages go to the primary responder. Acknowledge within five minutes, escalate to secondary and incident commander if unanswered or data integrity is at risk. Assign communications and operations separately, freeze changes, update every 15 minutes. Warning tickets go to service owner within one business day. The lab webhook logs one JSON report per page or ticket. Each alert includes its status, start time and available namespace, service, severity and objective labels. Match firing and resolved entries by alert name, labels and start time. If the report contains diagnostic_error, check responder access to the tickets namespace and collect pod phases separately. No external paging integration. Watch kubectl -n monitoring logs -f deploy/responder. Verify context first. Capture kubectl -n tickets get events --sort-by=.lastTimestamp, pod descriptions, previous logs, release SHA and dashboard time range before mitigation. Redact identifiers before publishing.

| Signal | Diagnose | Mitigate and verify |
|---|---|---|
| Errors | Compare 429 and 503 logs by correlation, check DB readiness | Stop load or revert change, confirm healthy smoke and falling 5m burn |
| Latency | Compare P99, query histogram, CPU throttling, queue | Limit traffic, raise replicas within capacity, verify both bucket ratios |
| TelemetryMissing | Check the named service in Prometheus targets. The alert fires after one minute with no healthy scrape. | Check ServiceMonitor selectors, endpoints and pod readiness. Confirm at least one successful scrape per service. |
| QueueStalled | Check worker logs, database readiness and the last committed decision. Failed attempts and missing worker metrics can both trigger this warning. | Restore worker processing and confirm pending reservations reach a terminal state. If API scrapes fail, verify queue depth independently. |
| DB unavailable | Inspect db-0 events, PVC binding and pg_isready | Restore replica or mount, never delete claim, verify existing reservation |
| Crash loop | Inspect previous logs, exit code and config refs | Revert image or config, check stable restart counter for 10m |
| CPU or memory | Compare top pods with limits and OOM reason | Stop experiment, tune requests before scaling, check headroom |
| Disk | Check df inside db-0 and node pressure | Stop writes, preserve dump, prune disposable logs only, verify free bytes |
| Deployment | Check rollout status, image pulls and migration | Revert release in Git, wait for sync and test write. Without Argo use helm history and helm rollback tickets REV -n tickets |
| Budget | Verify denominator, scrape gaps, sustained burn | Apply freeze policy, prioritize dominant failure, review before release |

Use UTC epoch seconds with python3 sre/incident.py START DETECT ACK MITIGATE RECOVER FAILED ELIGIBLE30D. Detection starts at first impact. Acknowledgement starts at detection. Other times start at impact. Count failed eligible responses from counter increases in the incident interval. Keep external failures separate. Use `unknown` for an absent human acknowledgement. Omit ELIGIBLE30D when full-window volume is unavailable and omit both counts if failures are also unknown. Unknown fields become JSON null and absent phase timings are excluded from the metric file. The guarded drill uses injection time and webhook receipt as proxies. Keep these separate from measured user impact. incident.prom can be installed into a node exporter textfile directory if enabled.
