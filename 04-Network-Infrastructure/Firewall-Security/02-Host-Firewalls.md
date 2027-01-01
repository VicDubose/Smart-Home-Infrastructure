# 02 — Host Firewalls

> The second, dissimilar layer. Network policy runs on FortiOS; host policy runs on Linux netfilter and macOS pf. Each server decides for itself what it accepts, even from traffic the FortiGate already allowed.

[← Firewall Protections](./README.md)

---

## Overview

```mermaid
flowchart TB
    FG["FortiGate policy<br/>(FortiOS)"] --> SC & CE & MS & HA

    subgraph SC ["SKYNET-CORE — live"]
        U1["ufw default deny inbound"]
        U2["DOCKER-USER chain<br/>covers container-published ports"]
        U3["No routing between<br/>lab and home bridges"]
    end
    subgraph CE ["Caleb edge server — planned"]
        C1["Linux host firewall<br/>default deny inbound"]
        C2["tailscale0: HA, events board, Jellyfin only"]
    end
    subgraph MS ["Mac Studio — planned"]
        M1["pf: AI API from VLAN 10 only"]
        M2["Application firewall + stealth mode"]
    end
    subgraph HA ["HA Green"]
        H1["No user-managed firewall on HAOS<br/>protected by VLAN placement"]
    end
```

| Host | Firewall | Status | Default | Notes |
| --- | --- | --- | --- | --- |
| SKYNET-CORE | ufw + DOCKER-USER (Linux netfilter) | **Live** since Dec 6, 2026 | Deny inbound | One management script owns all rules, so ufw and Docker never drift apart |
| Caleb edge server | Linux host firewall (ufw) | Planned with the edge overhaul | Deny inbound | Tailscale interface limited to three services |
| Mac Studio | macOS pf + application firewall | Planned with the rack upgrade | Deny inbound | Local AI API has no login: pf is its only gate besides the FortiGate |
| HA Green | — | — | — | Home Assistant OS has no supported user firewall; it is protected by living on VLAN 20 behind default-deny policy |

---

## SKYNET-CORE (live)

**Why DOCKER-USER matters:** Docker writes its own netfilter rules for published container ports, and those rules are evaluated **before** ufw. Without rules in the `DOCKER-USER` chain, a published container is reachable from anywhere the network allows, regardless of ufw. SKYNET-CORE filters container traffic in `DOCKER-USER` so the host policy applies to containers too.

```mermaid
flowchart LR
    IN["Inbound packet"] --> Q{"Destined to a<br/>Docker-published port?"}
    Q -->|"yes"| DU["DOCKER-USER chain<br/>allow listed sources only"]
    Q -->|"no"| UFW["ufw input rules<br/>allow listed sources only"]
    DU -->|"match"| C["Container"]
    UFW -->|"match"| H["Host service"]
    DU -->|"no match"| X["drop"]
    UFW -->|"no match"| X
```

| Source | Allowed to | Reason |
| --- | --- | --- |
| Admin workstation | SSH, management UIs | Administration |
| VLAN 10 household devices | Household services (Jellyfin, Open WebUI, dashboards) | Normal use |
| Caleb edge server (via tunnel) | Open WebUI, Jellyfin, ingest endpoint, SSH | Matches FortiGate policy 1100. Moving the edge's SSH keys to a non-admin, transfer-only account is agreed and in progress, so the edge can drop files but not change the server |
| Remote admin VPN clients | Named services only | Remote administration |
| Anything else | — | Denied and logged |

Additional host controls: SKYNET-CORE is trunked into the home network and the lab VLAN and must never route between them. IP forwarding has to stay on for Docker, so `DOCKER-USER` drops forwarded traffic between the lab bridge and the home bridge in both directions, and lab traffic into the Docker networks. SKYNET's own connections to both networks are unaffected.

## Caleb edge server (planned)

| Source | Allowed to |
| --- | --- |
| Caleb LAN | Home Assistant, events board, Jellyfin |
| `tailscale0` (Caleb's phone) | Home Assistant, events board, Jellyfin |
| Home admin workstation (tunnel) | SSH |
| Anything else | Denied |

## Mac Studio (planned)

| Control | Setting |
| --- | --- |
| Application firewall | On, stealth mode on |
| pf anchor | Local AI API accepted only from VLAN 10 sources (SKYNET-CORE first) |
| FileVault | On |
| Hard rule | No FortiGate policy may ever open IoT or Guest into VLAN 10 (policy 1010 plus pf enforce this twice) |
