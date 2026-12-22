# 09 — Services and Timers

This section maps the custom systemd control plane. Sanitized production unit definitions are included for reconstruction. Legacy disabled VPN timers are separated so they are not accidentally restored as current scheduling policy.

## At a glance

```mermaid
flowchart TB
    subgraph T ["Timers"]
        TG["edge-guard · every 5 min"]
        TH["edge-health · daily"]
        TM["edge-maintenance · 1st + 15th"]
        TF["staging-flush · hourly"]
        TLE["local-events · Sun/Wed + daily"]
    end
    subgraph S ["Persistent services"]
        API["caleb-node-api"]
        DASH["local-events-dashboard"]
        PULL["caleb-edge-pull"]
    end
    TG -->|"cancels unsafe sync"| PULL
    TM -->|"refresh discovery, then start"| PULL
    TF --> STG["Staging cleanup"]
    TLE --> DASH
    LEG["Legacy Friday VPN timers"]:::off
    classDef off fill:#eee,stroke:#999,stroke-dasharray: 4 3,color:#777
```

Legacy Friday VPN start/stop timers stay **disabled** and are kept only for reference.

## In this folder

| Document | Covers |
| --- | --- |
| [Service inventory](./Service-Inventory.md) | Every custom unit and its expected state |
| [Timer inventory](./Timer-Inventory.md) | Schedules and legacy timers |
| [systemd](./systemd/) · [scripts](./scripts/) | Sanitized unit files and scripts |
