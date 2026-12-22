# Network Path

```mermaid
flowchart LR
  LAN[Caleb LAN
site DHCP address] --> EDGE[Caleb]
  EDGE -->|tun0| PEER[Alabama VPN peer]
  PEER --> CORE[Jarvis/Core
SKYNET-CORE]
```

The LAN address is not an invariant; the VPN/Core route is the meaningful inter-site path.
