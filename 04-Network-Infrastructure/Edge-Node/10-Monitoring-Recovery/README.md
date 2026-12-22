# 10 — Monitoring and Recovery

Operational philosophy: fail closed when storage identity/mount state is uncertain, preserve useful logs, and only resume write workloads after filesystem and transport validation.

## At a glance

```mermaid
flowchart TD
    SYM["Playback fails everywhere"] --> S1["Stop pull · stop Jellyfin · stop automount"]
    S1 --> Q1{"SSD present by UUID?"}
    Q1 -->|"no"| HW["Fix USB / NVMe path first<br/>(reseat, check bridge)"] --> Q1
    Q1 -->|"yes"| FSCK["Offline ext4 check"]
    FSCK --> MNT["Mount by UUID · confirm read/write"]
    MNT --> READ["Read-test real files · check kernel log"]
    READ --> JF["Start Jellyfin · test playback"]
    JF --> PULL["Resume pull · watch for transport errors"]
    PULL --> Q2{"New resets or EXT4 aborts?"}
    Q2 -->|"yes"| UNSTABLE["Hardware path not stable"]
    Q2 -->|"no"| OK["Back to frozen production"]
```

| Check | Cadence | Action on failure |
| --- | --- | --- |
| Edge guard | Every 5 min | Cancel unsafe sync |
| Daily health | Daily | Record health, reachability, counts, free space |
| Maintenance | Twice monthly | Verify everything before starting a pull |

## In this folder

| Document | Covers |
| --- | --- |
| [Health checks](./Health-Checks.md) | Guard, daily health, maintenance |
| [node-status](./node-status.md) | One-command node summary |
| [Recovery runbook](./Recovery-Runbook.md) | Safe storage/Jellyfin recovery |
| [SSD incident 2026-09-06](./Crucial-SSD-Incident-2026-09-06.md) | Failure chain and recovery evidence |
