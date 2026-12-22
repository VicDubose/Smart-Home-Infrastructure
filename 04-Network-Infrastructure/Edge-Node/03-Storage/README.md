# 03 — Storage

Caleb has three distinct storage roles: operating-system storage, a small transient ARM/staging filesystem, and a larger Edge media cache. Keeping these roles separate is central to the design.

## At a glance

```mermaid
flowchart TB
    subgraph SYS ["Internal NVMe"]
        ROOT["System (ext4)"]
        IMG["50 GiB staging image<br/>(loop-backed ext4)"]
    end
    subgraph EXT ["External Edge media SSD (mounted by UUID)"]
        CACHE["Playable media cache<br/>150 GiB free-space reserve"]
    end
    DISC["Disc"] --> RAW["Raw_Rips"]
    IMG --- RAW --> TQ["Transfer_Queue"] -->|"to Jarvis"| CONF["Confirmed"]
    TQ --> FAIL["Failed"]
    CONF -->|"72 h"| DEL["Cleanup"]
    JAR["Jarvis library"] -->|"reverse sync"| CACHE
    CACHE -->|"reserve would be broken"| STOP["Stop · stays Jarvis-only"]
```

**Rules:** mount by UUID, never by `/dev/sdX` · never delete the only good copy to make room · Jarvis is the preservation tier.

## In this folder

| Document | Covers |
| --- | --- |
| [Storage layout](./Storage-Layout.md) | Devices, mounts, filesystems, the UUID rule |
| [ARM staging](./ARM-Staging.md) | Staging structure and hourly cleanup |
| [Media SSD](./Media-SSD.md) | Edge cache and the free-space reserve |
| [Storage policies](./Storage-Policies.md) | Cache and raw-retention policy |
