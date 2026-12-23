# Kind archive volume blocked first installation

## Impact

On 2026-12-23 the first lightweight installation in the designated Kind lab could not complete its Helm wait without operator intervention. The reservation smoke test subsequently passed. There is no measured customer impact, alert timeline or error-budget calculation for this installation issue.

## Sequence and cause

1. Helm created the archives claim and the daily CronJob. Kind's storage class waits for a consuming pod before binding a volume.
2. Helm waited for the claim. CI was configured to create the first archive Job only after Helm returned.
3. An operator started the archive Job in a second shell. The claim bound and the Job completed.

A CronJob resource alone does not schedule an immediate pod. This ordering made installation depend on the next scheduled backup or manual intervention.

## Changes and verification

| Action | Evidence |
|---|---|
| Start a revision-specific consumer during local Helm installation and upgrades | The Job renders with the backup user and no database credentials. The Kind API accepted it in server dry run. |
| Wait for completion and verify binding before the CI dump | The workflow checks the claim before starting the archive Job. Hosted execution is pending. |
| Verify the dump independently of application storage | The host export passed isolated restoration. A dump from the archive claim still requires verification. |

Close this issue after a fresh lab completes the install and archive checks without manual intervention. The existing bound volume cannot reproduce first-consumer scheduling.
