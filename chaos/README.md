# Lab contracts

Run one at a time with FULL=1, metrics ready, no Argo reconciliation, successful smoke and recent backup. Use ALLOW_CHAOS=sre-lab FAULT=database make chaos-test. Expect DatabaseUnavailable in Alertmanager and responder logs. Abort with Ctrl-C on node pressure, failed cleanup, unrelated impact or prolonged errors. Verify cleanup manually after process loss. Clock starts at injection, ends after smoke. Actual results for every case are pending. Retain .artifacts logs, Grafana intervals and incident notes.

| FAULT | Intervention and prediction | Cleanup |
|---|---|---|
| pod | Delete one API once, second serves | controller replaces |
| crash | SIGKILL one API, restart count rises | kubelet restart |
| drain | Cordon non-DB worker, evict API only up to 60s, PDB preserves one | uncordon after 15s |
| database | zero DB replicas 110s, readiness falls, alert fires | scale to one with original PVC |
| invalid | bogus API image for 30s, old pods serve | reset image |
| cpu | isolated 300m busy loop, throttling without API outage | delete after 20s |
| memory | isolated 70 MiB allocation under 96 MiB, no eviction | delete after 20s |
| latency | add HTTP proxy delay, elapsed exceeds 500ms without server regression | delete client after 20s |
| spike | 50 virtual users for 30s, observe scaling lag | k6 ramps down |

Pressure tests are bounded probes, not node exhaustion. Proxy sleep models delay only and does not impair packets.
