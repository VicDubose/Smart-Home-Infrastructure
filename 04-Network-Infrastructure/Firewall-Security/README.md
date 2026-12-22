# 🛡️ Firewall Protections & Dissimilar Firewall Layers

> **Defense in depth across vendors.** Network policy on Fortinet FortiOS, host policy on Linux netfilter and macOS pf, and remote-access policy in Tailscale. A flaw or misconfiguration in one layer does not open the others.

**Scope:** the Alabama core site, Caleb's remote edge site (Lindale, TX), the hosts that run production services, and every remote-access path into them.
**Related:** [Core Rack & Network Upgrade](../Hardening_Upgrades/Readme.md) · [Caleb Edge Overhaul](../Edge-Node/Hardening/Readme.md) · [Network Master Architecture](../README.md)

---

## Table of contents

1. [Why dissimilar firewalls](#1-why-dissimilar-firewalls)
2. [The firewall layers](#2-the-firewall-layers)
3. [Trust zones](#3-trust-zones)
4. [Packet path through the layers](#4-packet-path-through-the-layers)
5. [Migration: from ASUS edge to FortiGate edge](#5-migration-from-asus-edge-to-fortigate-edge)
6. [FortiGate configuration set](#6-fortigate-configuration-set)
7. [Folder contents](#7-folder-contents)
8. [Publishing rules](#8-publishing-rules)

---

## 1. Why dissimilar firewalls

Stacking two firewalls of the **same** product only protects against configuration mistakes. If the product itself has a vulnerability, both layers fall together. Using **dissimilar** firewalls (different vendors, different code bases, different policy languages) means an attacker has to defeat several unrelated systems to reach anything important.

| Principle | How this build applies it |
| --- | --- |
| Vendor diversity | FortiOS (network) · Linux netfilter via ufw (hosts) · macOS pf (AI server) · Tailscale ACLs (remote phone access) |
| Default deny | Every layer starts closed; each allowed path is a named rule |
| Least privilege | Remote sites and devices reach **named services**, never whole networks |
| Independent failure | Life-safety automations (Layer 0) stay local and never depend on a firewall being up |
| Logged decisions | FortiGate traffic and deny logs go to FortiAnalyzer on SKYNET-CORE |

---

## 2. The firewall layers

```mermaid
flowchart TB
    subgraph L1 ["Layer 1 · Network perimeter + segmentation — Fortinet FortiOS"]
        FGH["Home FortiGate 60F<br/>router on a stick · 4 VLANs · default deny"]
        FGC["Caleb FortiGate 60F<br/>site firewall · tunnel spoke"]
    end
    subgraph L2 ["Layer 2 · Site-to-site — IPsec (IKEv2)"]
        TUN["Encrypted tunnel<br/>lands in its own zone · named services only"]
    end
    subgraph L3 ["Layer 3 · Host firewalls — different vendors"]
        UFW["SKYNET-CORE<br/>ufw + DOCKER-USER (Linux netfilter)"]
        EDGEFW["Caleb edge server<br/>Linux host firewall"]
        PF["Mac Studio<br/>macOS pf + application firewall"]
    end
    subgraph L4 ["Layer 4 · Remote-device access — Tailscale"]
        TS["Caleb's phone<br/>ACL: HA, events board, Jellyfin only"]
    end

    FGH <==> TUN <==> FGC
    FGH --> UFW
    FGH --> PF
    FGC --> EDGEFW
    TS -.-> EDGEFW
```

| Layer | Technology | Protects | Status |
| --- | --- | --- | --- |
| 1 · Perimeter + segmentation (home) | FortiGate 60F, FortiOS | Internet edge, routing between VLANs 10/20/30/40 | Configuration built — see [configs](./configs/) |
| 1 · Perimeter (Caleb) | FortiGate 60F, FortiOS | Caleb's site behind an ISP gateway in passthrough | Configuration built |
| 2 · Site-to-site | IPsec IKEv2, FortiGate to FortiGate | Traffic between the two sites | Configuration built; replaces the OpenVPN client |
| 3 · Host (SKYNET-CORE) | ufw + DOCKER-USER chain, managed by a single script | Every service on the core server, including Docker-published ports | **Live** since Dec 6, 2026 |
| 3 · Host (Caleb edge) | Linux host firewall | Edge server services | Planned with the edge overhaul |
| 3 · Host (Mac Studio) | macOS pf + application firewall | Local AI API (has no login of its own) | Planned with the rack upgrade |
| 4 · Remote device | Tailscale ACLs (Caleb's own tailnet) | Caleb's phone access to his server | Designed |

Details for each layer: [Host firewalls](./02-Host-Firewalls.md) · [Remote access & VPN](./03-Remote-Access-and-VPN.md) · [Policy matrix](./01-Policy-Matrix.md).

---

## 3. Trust zones

```mermaid
flowchart LR
    NET(("Internet"))

    subgraph HOME ["Alabama core site"]
        V10["VLAN 10 · Base<br/>SKYNET-CORE · Mac Studio · NAS · user devices"]
        V20["VLAN 20 · IoT<br/>HA Green · plugs · HVAC · EV · battery"]
        V30["VLAN 30 · Guest"]
        V40["VLAN 40 · Cameras<br/>no internet"]
        ZT["Tunnel zone<br/>Caleb traffic lands here"]
    end

    subgraph CALEB ["Caleb site"]
        CL["Caleb LAN<br/>edge server · cameras"]
    end

    NET --- V10
    NET --- V20
    NET --- V30
    V10 -->|"allowed"| V20
    V10 -->|"viewing only"| V40
    V20 -.->|"replies only"| V10
    V30 -.-x|"blocked"| V10
    V40 -.-x|"blocked"| NET
    CL ==>|"IPsec · named services"| ZT --> V10
```

| Zone | Trust | May start connections to |
| --- | --- | --- |
| VLAN 10 Base | Highest | IoT, camera recorder (viewing), internet, Caleb's server (admin hosts only) |
| VLAN 20 IoT | Low — cloud-connected devices | Internet only; answers VLAN 10 but never starts into it |
| VLAN 30 Guest | Untrusted | Internet only |
| VLAN 40 Cameras | Contained | Nothing outside its VLAN (one update rule for the recorder) |
| Tunnel zone | Partner site | Named services on SKYNET-CORE only |

---

## 4. Packet path through the layers

A request from Caleb's edge server to Open WebUI on SKYNET-CORE has to pass **four independent checks** from three different firewall implementations:

```mermaid
sequenceDiagram
    participant E as Caleb edge server
    participant C as Caleb FortiGate
    participant H as Home FortiGate
    participant U as SKYNET-CORE ufw
    participant S as Open WebUI

    E->>C: request
    C->>C: policy: edge server → tunnel, named service?
    C->>H: IPsec IKEv2 (encrypted)
    H->>H: phase 2 selectors match? tunnel-zone policy allows?
    H->>U: forwarded on VLAN 10
    U->>U: host rule: tunnel source allowed to this port?
    U->>S: delivered
    S-->>E: reply (stateful, same path back)
```

If any one layer is misconfigured, the next still blocks the traffic.

---

## 5. Migration: from ASUS edge to FortiGate edge

Today the ASUS ZenWiFi Pro ET12 is the residential firewall, NAT and VPN endpoint. The migration moves those duties to the FortiGate in stages. During the transition the two **dissimilar perimeters run in series**, so the network is never left with a single untested firewall.

```mermaid
flowchart LR
    subgraph S1 ["Stage 1 · Today"]
        A1["ISP bridge"] --> B1["ASUS ET12<br/>NAT · firewall · OpenVPN · Instant Guard"] --> C1["Flat LAN"]
    end
    subgraph S2 ["Stage 2 · Transition"]
        A2["ISP bridge"] --> B2["ASUS ET12<br/>outer perimeter"] --> F2["FortiGate 60F<br/>inner segmentation · VLANs"] --> C2["VLANs 10/20/30/40"]
    end
    subgraph S3 ["Stage 3 · Target"]
        A3["ISP bridge"] --> F3["FortiGate 60F<br/>edge · VLANs · IPsec hub"] --> C3["VLANs 10/20/30/40"]
        F3 --> B3["ASUS in AP mode<br/>Wi-Fi only"]
    end
    S1 --> S2 --> S3
```

| Stage | Perimeter | Remote access | Exit criteria |
| --- | --- | --- | --- |
| 1 · Today | ASUS | ASUS OpenVPN (Caleb's node) + Instant Guard (phone, tablet) | — |
| 2 · Transition | ASUS outside, FortiGate inside | Unchanged; ASUS VPNs still work through to VLAN 10 | Every policy in the [test plan](./04-Test-and-Cutover-Plan.md) passes |
| 3 · Target | FortiGate | FortiGate IPsec to Caleb; phone/tablet path replaced before ASUS VPN is retired | IPsec stable for one week; Caleb's pull service checks reachability, not `tun0` |

> **Open decision:** Instant Guard (phone and tablet) is an ASUS feature and goes away when the ASUS becomes an access point. A replacement for those two devices must be chosen before Stage 3 (see [Remote access](./03-Remote-Access-and-VPN.md#5-open-items)).

---

## 6. FortiGate configuration set

The FortiOS CLI for both units lives in [`configs/`](./configs/) as **templates**. Every address, port and secret is a `{{PLACEHOLDER}}` filled from a local `vars.env` that is never committed.

| File | Unit | What it does |
| --- | --- | --- |
| `home-60f/00-baseline.conf.tmpl` | Home | Hostname, admin lockdown, crypto, NTP/DNS, firmware, logging |
| `home-60f/10-lacp-vlans.conf.tmpl` | Home | LACP aggregate to the core switch, VLAN subinterfaces, DHCP |
| `home-60f/20-objects.conf.tmpl` | Home | Address objects, groups and custom services |
| `home-60f/30-policies.conf.tmpl` | Home | Inter-VLAN and internet policies from the access matrix |
| `home-60f/40-ipsec-hub.conf.tmpl` | Home | IKEv2 dial-up hub, tunnel zone, routes, tunnel policies |
| `caleb-60f/00-baseline.conf.tmpl` | Caleb | Same hardening baseline, auto-patch firmware |
| `caleb-60f/10-lan.conf.tmpl` | Caleb | WAN behind the passthrough gateway, LAN, DHCP |
| `caleb-60f/40-ipsec-spoke.conf.tmpl` | Caleb | IKEv2 spoke toward the home hub, routes, policies |
| `render.py` | — | Builds paste-ready CLI and refuses to run if any value is missing |

```mermaid
flowchart LR
    T["*.conf.tmpl<br/>(committed)"] --> R["render.py"]
    V["vars.env<br/>(local only, git-ignored)"] --> R
    R --> O["rendered/*.conf<br/>(local only)"]
    O --> FG["FortiGate CLI<br/>console paste, revert mode on"]
```

Usage is in [configs/README.md](./configs/README.md); the step-by-step test and cutover procedure is in [04-Test-and-Cutover-Plan.md](./04-Test-and-Cutover-Plan.md).

---

## 7. Folder contents

| File | Purpose |
| --- | --- |
| [01-Policy-Matrix.md](./01-Policy-Matrix.md) | Every allowed flow, which layer enforces it, and the FortiGate policy that implements it |
| [02-Host-Firewalls.md](./02-Host-Firewalls.md) | Host-level firewalls on SKYNET-CORE, the Caleb edge server and the Mac Studio |
| [03-Remote-Access-and-VPN.md](./03-Remote-Access-and-VPN.md) | IPsec site-to-site design, Tailscale for Caleb's phone, ASUS VPN retirement |
| [04-Test-and-Cutover-Plan.md](./04-Test-and-Cutover-Plan.md) | How each config pass is applied, verified and rolled back |
| [configs/](./configs/) | FortiOS CLI templates and the renderer |

---

## 8. Publishing rules

- No IP addresses, subnet values, service port numbers, credentials, pre-shared keys or serial numbers in this folder. They live only in `configs/vars.env` on the admin workstation.
- Rendered configs (`configs/rendered/`) and full FortiGate backups are never committed.
- Screenshots of the FortiGate GUI are redacted (addresses, serials, hostnames of external peers) before upload.
