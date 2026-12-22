# 01 — Architecture

This section describes what Caleb is allowed to own, what Jarvis/Core remains authoritative for, and how the Texas Edge site participates in the wider home-lab platform.

Production is intentionally asymmetric: Caleb is useful even when partially disconnected or storage-limited, but Jarvis/Core remains the authority for durable media and higher-tier processing.

## At a glance

```mermaid
flowchart LR
    subgraph TX ["Texas · Caleb Edge (owns locally)"]
        JF["Jellyfin playback + cache"]
        ST["Raw-disc staging"]
        HA["Home Assistant · site awareness"]
        LE["Local Events board"]
        API["Node telemetry API"]
    end
    subgraph AL ["Alabama · Jarvis/Core (authority)"]
        VAL["Validation · naming · archive"]
        LIB["Authoritative media library"]
        AI["Higher-tier AI"]
    end
    ST -->|"raw handoff"| VAL --> LIB
    LIB -->|"reverse sync when capacity allows"| JF
    LE -.->|"temporary AI path"| AI
    HA -.->|"reachability"| VAL
```

| Caleb may | Caleb may not |
| --- | --- |
| Ingest, cache, play, monitor, temporarily store | Become the master copy, hold finance or control-plane roles, or keep raw discs permanently |

## In this folder

| Document | Covers |
| --- | --- |
| [Node role and boundaries](./Node-Role-and-Boundaries.md) | What Caleb owns, what Jarvis keeps, non-goals, the capacity rule |
| [Alabama ↔ Texas architecture](./Alabama-Texas-Architecture.md) | Inter-site design and split tunneling |
| [Current vs planned](./Current-vs-Planned.md) | Production baseline and backlog |
