# 12 — Reference Snapshot

This is a curated, GitHub-safe subset of the production snapshot collected on **2026-09-07** after the SSD/Jellyfin recovery.

It is **evidence**, not a promise that every captured file is directly executable restoration source. Credential-bearing lines were intentionally excluded during collection. The narrative documentation and private recovery checklist identify where authoritative private source/state is still required.

The reference set is useful for comparing a future replacement against the known-good production state.

## At a glance

```mermaid
flowchart LR
    SNAP["Production snapshot<br/>2026-09-07"] --> SYS["system"]
    SNAP --> STO["storage"]
    SNAP --> SD["systemd"]
    SNAP --> DK["docker"]
    SNAP --> JF["jellyfin"]
    SNAP --> HAS["home-assistant"]
    SNAP --> LE["local-events"]
    SNAP --> SW["software"]
    SNAP --> LOG["logs"]
    SNAP --> RB["rebuild"]
    SNAP -.->|"compare a replacement against"| NEW["Future replacement host"]
```
