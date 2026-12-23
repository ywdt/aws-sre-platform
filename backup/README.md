# Recovery procedure

Target RPO 24 hours after a successful daily dump, RTO 30 minutes for a lab database. These are goals. A lost node can lose both claims. No finite RPO applies without an independently retained copy.

Check kubectl -n tickets get jobs and logs after 02:15 UTC. Mount archives read-only in a temporary pod with the same PVC to export a scheduled dump and verify its SHA256. make backup instead streams a fresh custom archive to the operator host. make restore checks its hash, loads a disposable database, validates stock against confirmed reservations, records elapsed seconds and drops only that database. It does not replace live data. Protect host storage with disk encryption.

For actual recovery halt writers and reconciliation, preserve the damaged DB and inspect trusted dump provenance. Recreate infrastructure only after cost approval, reinstall the chart with fresh secrets and let migrations create the owner. Stop API and worker and suspend HPA. Restore into a fresh database owned by tickets with pg_restore --exit-on-error --single-transaction --no-owner --role=tickets as postgres. Validate inventory and check the last known reservation against the incident ledger. Change PGDATABASE in the connection template in Git, adapt migration target, reconcile and smoke test. Revert connection on failure. Record time to restored service and last recovered transaction separately.

Optional off-node storage uses an existing private versioned S3 bucket only after approval. Require Block Public Access, TLS-only policy, default SSE-S3, lifecycle expiry on current and noncurrent versions and abort incomplete uploads. Restrict operator to the lab prefix. Check storage, requests, versions and egress first. No EC2 S3 role permissions.
