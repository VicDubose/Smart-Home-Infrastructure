# Caleb Edge Node Architecture

```mermaid
flowchart LR
  subgraph TX[Texas Edge Site]
    EDGE[Caleb Edge Node]
    JF[Jellyfin]
    HA[Home Assistant]
    API[Node API]
    LE[Local Events]
    ST[50 GiB Staging]
    SSD[Edge Media SSD]
    EDGE --> JF
    EDGE --> HA
    EDGE --> API
    EDGE --> LE
    EDGE --> ST
    EDGE --> SSD
  end

  EDGE <-->|OpenVPN| ROUTER[Alabama ASUS VPN]
  ROUTER <--> CORE[Jarvis/Core · SKYNET-CORE]
  ST -->|raw media| CORE
  CORE -->|validated media / reverse sync| SSD
```
