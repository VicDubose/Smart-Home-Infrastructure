# 07 — Home Assistant

Caleb runs an independent Home Assistant container. Its production role today includes Media Command Center telemetry; its broader Edge-site mission includes Texas severe-weather, camera, router/VPN and site-health awareness.

## At a glance

```mermaid
flowchart LR
    subgraph NODE ["Caleb Edge node"]
        API["Node API (Rust/Axum)<br/>node · storage · VPN · Docker · Jellyfin · ingest"]
        HA["Home Assistant container<br/>(host network)"]
    end
    API -->|"polled every 30 s"| HA
    HA --> SENS["Template sensors"]
    SENS --> MCC["Caleb Media Command Center dashboard"]
    SENS --> AUTO["Automations"]
    HA -.->|"planned"| WX["Severe weather · cameras · router + VPN health · reachability to Alabama"]
```

## In this folder

| Document | Covers |
| --- | --- |
| [Container architecture](./Container-Architecture.md) | Image, network mode, config path |
| [Node telemetry](./Node-Telemetry.md) | Node API polling and sensors |
| [Caleb Media Command Center](./Caleb-Media-Command-Center.md) | Dashboard contents |
| [Remote-site monitoring](./Remote-Site-Monitoring.md) | Planned Texas site-awareness mission |
| [config-templates](./config-templates/) | Sanitized configuration templates |
