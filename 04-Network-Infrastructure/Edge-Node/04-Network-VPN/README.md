# 04 — Network and VPN

The Edge node uses a Texas-local network for ordinary access and an OpenVPN tunnel for Alabama home-lab routes. Internal services are reached through VPN rather than public port exposure.

## At a glance

```mermaid
flowchart LR
    subgraph TXS ["Texas site"]
        LAN["Caleb LAN"] --- EDGE["Caleb Edge node"]
    end
    EDGE -->|"ordinary internet<br/>(split tunnel, stays local)"| NET(("Internet"))
    EDGE ==>|"OpenVPN client (tun0)"| ASUS["Alabama ASUS VPN server"]
    ASUS --> CORE["Jarvis/Core"]
    ADMIN["Remote admin"] -->|"SSH / XRDP"| EDGE
```

**Planned change:** the OpenVPN client is replaced by a FortiGate-to-FortiGate IPsec tunnel, so the node reaches Jarvis like any other LAN device. See [Firewall Protections — Remote access](../../Firewall-Security/03-Remote-Access-and-VPN.md).

## In this folder

| Document | Covers |
| --- | --- |
| [Network topology](./Network-Topology.md) | Endpoints and the route to Jarvis |
| [OpenVPN](./OpenVPN.md) | Tunnel roles, split tunneling, legacy timers |
| [Ports and routes](./Ports-and-Routes.md) | Application services on the node |
| [Remote access](./Remote-Access.md) | Administration paths and privilege limits |
