# 01 — Policy Matrix

> Every allowed flow in the system, which firewall layers enforce it, and the FortiGate policy that implements it. Anything not listed is denied.

[← Firewall Protections](./README.md)

---

## Home site (FortiGate router on a stick)

```mermaid
flowchart LR
    V10["VLAN 10<br/>Base"]
    V20["VLAN 20<br/>IoT"]
    V30["VLAN 30<br/>Guest"]
    V40["VLAN 40<br/>Cameras"]
    WAN(("Internet"))
    TZ["Tunnel zone<br/>Caleb"]

    V10 -->|"1020 accept"| V20
    V10 -->|"1030 recorder HTTPS"| V40
    V10 -->|"1040"| WAN
    V20 -->|"1050"| WAN
    V30 -->|"1060"| WAN
    V40 -->|"1070 recorder updates only"| WAN
    TZ -->|"1100 named services"| V10
    V10 -->|"1120 admin only"| TZ
```

| ID | Name | From | To | Services | Action | Also enforced by |
| --- | --- | --- | --- | --- | --- | --- |
| 1010 | deny-ai-nas-to-iot-cams | Mac Studio, NAS | IoT, Cameras | all | **deny** | Mac Studio pf |
| 1020 | base-to-iot | VLAN 10 | VLAN 20 | all | accept | — |
| 1030 | base-to-unvr-viewing | VLAN 10 | Camera recorder | HTTPS | accept | Recorder login |
| 1040 | base-to-internet | VLAN 10 | WAN | all | accept + NAT | Host firewalls (inbound) |
| 1050 | iot-to-internet | VLAN 20 | WAN | all (tighten later) | accept + NAT | — |
| 1060 | guest-to-internet | VLAN 30 | WAN | all | accept + NAT | AP client isolation |
| 1070 | unvr-updates | Camera recorder | WAN | HTTPS, NTP | accept + NAT | — |
| 1100 | caleb-server-to-core | Caleb edge server | SKYNET-CORE | Open WebUI, Jellyfin, ingest, SSH | accept | Caleb FortiGate 2020 · SKYNET ufw · SSH key restrictions |
| 1110 | caleb-fg-logs-to-faz | Caleb FortiGate | FortiAnalyzer | log upload | accept (when FAZ live) | — |
| 1120 | admin-to-caleb | Admin workstation | Caleb FortiGate + server | SSH, HTTPS, ping | accept | Caleb trusthost · edge host firewall |
| 0 | implicit deny | everything else | | | **deny + log** | |

## Flows that never touch the FortiGate

These stay inside the core switch over tagged trunk legs, so they keep working even if the firewall is down:

| Flow | Path | Why it bypasses the firewall |
| --- | --- | --- |
| SKYNET-CORE ↔ HA Green / IoT | VLAN 20 tagged leg on SKYNET-CORE | Dashboards, polling and presence relay |
| SKYNET-CORE ↔ cameras | VLAN 40 tagged leg | Camera presence relay to Home Assistant |
| Home devices ↔ HA Green | VLAN 10 tagged leg on HA Green | Apple Home discovery and control |
| HA Green ↔ Layer 0 safety plugs | Same VLAN (20) | Life safety must never depend on a firewall |

Trunked hosts run with **IP forwarding off** and their own host firewall, so a multi-homed host can never become a bridge around the FortiGate.

## Caleb site

| ID | Name | From | To | Services | Action |
| --- | --- | --- | --- | --- | --- |
| 2010 | lan-to-internet | Caleb LAN | WAN | all | accept + NAT |
| 2020 | edge-server-to-core | Edge server | SKYNET-CORE (tunnel) | Open WebUI, Jellyfin, ingest, SSH | accept |
| 2030 | home-admin-to-edge-server | Home admin workstation (tunnel) | Edge server | SSH, ping | accept |
| — | FortiGate management | Home admin workstation (tunnel) | Caleb FortiGate | HTTPS, SSH | trusthost on the tunnel interface |
