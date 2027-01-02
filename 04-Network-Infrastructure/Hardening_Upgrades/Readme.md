# SKYNET Core Rack & Network Upgrade

> Replacing a flat consumer network with a segmented, firewall-routed core built around a 12U rack, a 16-port core switch, four VLANs, and a dedicated AI server.

**Status:** Designed, build scheduled for spring 2027 (after HVAC and energy hardening)
**Checkpoint:** January 1, 2027 (12U cabinet, Pro Max 16 PoE core switch, port plan; every host on an access port)
**Scope of this phase:** Core rack only. Access points, cameras, and remote cabinets follow in a later end-device phase.

---

## Table of contents

1. [Why this upgrade](#why-this-upgrade)
2. [Before and after](#before-and-after)
3. [Architecture](#architecture)
4. [Core rack](#core-rack)
5. [Bill of materials](#bill-of-materials)
6. [VLAN design](#vlan-design)
7. [Port and trunk design](#port-and-trunk-design) (port plan, spare ports, trunks, FortiGate rules and the access matrix)
8. [LACP port channel](#lacp-port-channel)
9. [Device roles](#device-roles)
10. [SKYNET-CORE virtual machines](#skynet-core-virtual-machines)
11. [Layer 0 safety design](#layer-0-safety-design)
12. [Security hardening](#security-hardening)
13. [Backup and recovery](#backup-and-recovery)
14. [Migration plan](#migration-plan)
15. [Interim state](#interim-state)
16. [Future phases](#future-phases)
17. [Remote site](#remote-site)
18. [Design decisions](#design-decisions)
19. [Open items](#open-items)

---

## Why this upgrade

The current network is flat. The ASUS router cannot tag VLANs (802.1Q), so servers holding sensitive data share one network with cloud-connected IoT devices, cameras, and guests. A compromised smart plug could reach the server.

This upgrade:

- **Segments the network** into four VLANs behind a FortiGate firewall with default-deny rules between them
- **Retires end-of-life gear.** The Catalyst 3650 reached end of support on Oct 31, 2026, and the 2960-C is older still
- **Offloads AI work** from SKYNET-CORE to a Mac Studio, so the Linux server can focus on automations
- **Moves storage off the server:** a UniFi UNVR for cameras and a UGREEN NAS for media and backups, instead of drives hanging off SKYNET-CORE
- **Keeps life-safety automations local**, so they never depend on the firewall

---

![SKYNET core rack front elevation](../Screenshots/core-rack-12U.svg)

---
## Before and after

| Area | Before | After |
| --- | --- | --- |
| Routing and firewall | ASUS consumer router | FortiGate 60F, router on a stick over an LACP port channel |
| Network model | Single flat consumer LAN | Two-tier collapsed core |
| Segmentation | One flat network | Four VLANs, default-deny between them |
| Core switching | Catalyst 3650 (end of support) | UniFi Pro Max 16 PoE (16 ports + 2 × 10G SFP+) |
| AI compute | Shared with automations on SKYNET-CORE | Mac Studio M4 Max, 36 GB |
| Storage | Drives attached to the server | UniFi UNVR for cameras (10G fiber) + UGREEN DXP2800 NAS for media and backups (2.5G, later) |
| Firewall logging | None | FortiAnalyzer VM |
| Management | Cisco, ASUS, and Eufy managed separately | One UniFi controller plus FortiGate |
| Power | Whole-home Powerwall 3 backup | Unchanged (no rack UPS needed) |

---

## Architecture

### Network model

This is a **two-tier collapsed-core network** with routing between VLANs on a FortiGate in a **router-on-a-stick** configuration, connected to the core switch by an **LACP port channel**.

| Tier | Enterprise role | In this build |
| --- | --- | --- |
| Core + distribution (collapsed) | Backbone, routing between VLANs, policy | FortiGate 60F (routing and policy) + Pro Max 16 PoE (core switching) |
| Access | Where end devices connect | Pro Max 16 PoE remote cabinets (later phase) and the core switch's edge ports |

A full three-tier design (separate core, distribution and access layers) pays off at multi-building scale. At home scale, collapsing core and distribution is the standard pattern. Routing stays on the firewall rather than the L3 switch on purpose: every packet between VLANs is checked against firewall policy. Speed is traded for security.

### Topology

```mermaid
flowchart TD
    ISP[Internet] --> FG[FortiGate 60F router on a stick]
    FG -.->|IPsec tunnel| RS[Remote site FortiGate 60F]
    FG ==>|LACP 2x1G trunk VLANs 10 20 30 40| SW[UniFi Pro Max 16 PoE core switch]
    SW -->|2.5G access VLAN 10 later| NAS[UGREEN NAS]
    SW -->|2.5G access VLAN 10| MAC[Mac Studio AI server]
    SW -->|Access VLAN 10| HOST
    SW -->|Access VLAN 20| HA[HA Green Home Assistant]
    SW -->|Access VLAN 20| ATV[Apple TV Home hub]
    SW -->|Access VLAN 20| AP[ASUS AP mode interim WiFi]
    SW -.->|10G fiber access VLAN 40 later phase| NVR[UNVR runs UniFi Protect]

    subgraph SKY [SKYNET-CORE]
        HOST[Host automations and Jarvis]
        UVM[UniFi OS Server VM runs UniFi Network]
        FAZ[FortiAnalyzer VM]
        WIN[Windows VM]
    end

    UVM -.->|manages| SW
    FG -.->|logs| FAZ
    HA -.->|Protect events via FortiGate rule| NVR
```

### Traffic flow

```mermaid
flowchart LR
    subgraph V10 [VLAN 10 Base]
        CORE10[SKYNET-CORE]
        MAC10[Mac Studio]
        NAS10[UGREEN NAS]
        USERS[Phones and laptops]
    end
    subgraph V20 [VLAN 20 IoT]
        HA20[HA Green]
        ATV20[Apple TV and HomePod]
        IOT[Kasa Shelly Tuya Tesla Powerwall]
    end
    subgraph V40 [VLAN 40 Cameras]
        CAMS[UNVR and cameras]
    end
    subgraph V30 [VLAN 30 Guest]
        GUEST[Visitors]
    end
    FG{{FortiGate rules}}
    CORE10 -->|dashboards, Jarvis| FG
    USERS -->|HA app, AirPlay, viewing| FG
    FG --> HA20
    FG --> ATV20
    HA20 -->|Protect events| FG
    FG --> CAMS
    HA20 -->|same VLAN, no firewall| IOT
    HA20 --- ATV20
```

- **Every host sits on one VLAN.** Nothing but the FortiGate connects networks, so every path between VLANs is a visible, logged firewall rule.
- **HA Green** lives on the IoT VLAN with the devices it controls, including the Layer 0 safety plugs and the Apple Home hubs. Those paths never touch the firewall.
- **SKYNET-CORE** reaches Home Assistant through the FortiGate for dashboards and Jarvis.
- **Cameras** have no internet path. HA Green gets camera events from UniFi Protect through one FortiGate rule, and the UNVR gets one narrow rule for its firmware updates.
- **Guest** reaches only the internet.

---

## Core rack

12U Tecmojo wall-mount cabinet (17.7 in. deep) with a roof fan and a glass door, anchored into studs. The glass door is on purpose: the Pro Max switch's Etherlighting shows each port's VLAN and link at a glance without opening the cabinet.

| U | Device | Notes |
| --- | --- | --- |
| U12 | 1U PDU | Already owned; powers the roof fan and every device |
| U11 | FortiGate 60F | Rackmount.IT RM-FR-T10 kit, ports to the front; lands on the patch panel |
| U10 | 48-port keystone patch panel | Between the firewall and the switch; 1 ft runs with no crossing cables, and room to grow |
| U9 | UniFi Pro Max 16 PoE | Core switch in its 1U rack-mount kit; fanless; 210 W external power adapter on the shelf |
| U8 | UniFi UNVR | Directly under the switch, no gap; UniFi Protect on VLAN 40, 10G fiber uplink (end-device phase) |
| U7–U3 | Shelf zone, tray in U3 | Mac Studio with HA Green on top, UGREEN DXP2800 NAS (later), SKYNET-CORE standing vertical |
| U2–U1 | Burner shelf | Two slim external Blu-ray burners side by side, trays facing the door; USB to SKYNET-CORE for the disc ripping and burning pipeline, each on its own power |

**Why this order:** power on top; the patch panel between the firewall and the switch so both land on it with short runs; the UNVR tight under the switch for a short fiber jumper; heavy and warm gear on the shelf low in the cabinet; and the two Blu-ray burners on their own shelf at the bottom, side by side, so each tray opens straight toward the door without lifting anything.

**Cabinet depth:** 17.7 in. fits the deepest rack device with about 3 in. left for cabling.

---

## Bill of materials

| Status | Items |
| --- | --- |
| **Buy** | 12U Tecmojo wall cabinet + roof fan, second rack shelf for the Blu-ray burners, UniFi Pro Max 16 PoE + Pro Max 16 rack-mount kit, Rackmount.IT RM-FR-T10 kit for the FortiGate, vertical stand for the HP mini, Mac Studio (M4 Max, 36 GB, refurbished), 1 ft slim patch cables, FortiCare contract |
| **Already owned** | Two external Blu-ray burners, FortiGate 60F, 1U PDU, rack shelf, 48-port patch panel and keystones, 10G and 1G SFP modules, LC-LC fiber cable, 2 TB of M.2 for the NAS, SKYNET-CORE (HP mini, 32 GB), HA Green |
| **Retire** | Catalyst 3650, ASUS router role, old USB backup drive (after NAS backups are running) |
| **Later phase** | UniFi access points, UniFi UNVR, cameras, 2 × Pro Max 16 PoE for the remote cabinets, UGREEN DXP2800 NAS (probably not this year) |

---

## VLAN design

| VLAN | Name | Members | Internet |
| --- | --- | --- | --- |
| 10 | Base | SKYNET-CORE, Mac Studio, UGREEN NAS, phones, laptops, switches, APs | Yes |
| 20 | IoT | HA Green, smart plugs, sensors, mini-split controllers, EV, battery | Yes, limited |
| 30 | Guest | Visitor devices | Yes, isolated |
| 40 | Cameras | UNVR, Protect cameras | **No** (one FortiGate rule for UNVR updates) |

Routing between VLANs happens on the FortiGate as a **router on a stick**: one trunk to the core switch, one subinterface per VLAN. Every allowed path between VLANs is an explicit rule. Everything else is denied.

**Trunk rule:** only links to other network gear are trunks (the FortiGate, the remote cabinets and the access points). Every host, servers included, sits on an access port on exactly one VLAN.

---

## Port and trunk design

### Core switch: UniFi Pro Max 16 PoE

| Port group | Count | Speed | PoE |
| --- | --- | --- | --- |
| Ports 1–12 | 12 | 1G | PoE+ (30 W) |
| Ports 13–16 | 4 | 2.5G | PoE++ (60 W) |
| SFP+ 1–2 | 2 | 10G / 1G | — |

180 W of PoE in total. Nothing in the core rack needs PoE, so the whole budget is held for the end-device phase.

### Port plan

| Port | Speed | Device | Mode | When |
| --- | --- | --- | --- | --- |
| 1 | 1G | FortiGate LACP member A | Aggregate trunk: 10, 20, 30, 40 | Phase 1 |
| 2 | 1G | FortiGate LACP member B | Aggregate trunk: 10, 20, 30, 40 | Phase 1 |
| 3 | 1G | SKYNET-CORE | Access: VLAN 10 | Phase 1 |
| 4 | 1G | HA Green | Access: VLAN 20 | Phase 1 |
| 5 | 1G | ASUS in access-point mode (interim Wi-Fi) | Access: VLAN 20 | Phase 1, freed when UniFi APs arrive |
| 6 | 1G | Master bedroom wall jack: Apple TV (Apple Home hub) | Access: VLAN 20 | Phase 1 |
| 7–12 | 1G | **Spare** | — | — |
| 13 | 2.5G | Mac Studio | Access: VLAN 10 | Phase 1 |
| 14 | 2.5G | UGREEN DXP2800 NAS | Access: VLAN 10 | Later (probably not this year) |
| 15 | 2.5G | Remote cabinet A uplink (Pro Max 16 PoE) | Trunk: 10, 20, 30, 40 | End-device phase |
| 16 | 2.5G | Remote cabinet B uplink (Pro Max 16 PoE) | Trunk: 10, 20, 30, 40 | End-device phase |
| SFP+ 1 | 10G fiber | UniFi UNVR | Access: VLAN 40 | End-device phase |
| SFP+ 2 | 10G | **Spare** | — | — |

### Left over

| When | Free ports |
| --- | --- |
| **Day one (Phase 1)** | Ports 7–12 (six 1G PoE+), ports 14–16 (three 2.5G PoE++), SFP+ 1 and 2 (two 10G). **11 free** |
| **Fully built out** (NAS, UNVR and both remote cabinets connected) | Ports 7–12 (six 1G PoE+) and SFP+ 2 (one 10G). **7 free** |
| **After the ASUS is retired** | Port 5 frees up as well: **8 free** |

**Why the ports are laid out this way**

- **The LACP pair sits on 1G ports 1 and 2.** The FortiGate 60F's ports are 1G, so putting its members on 2.5G ports would waste them. LACP members must run at the same speed, and two adjacent 1G ports keep the pair together and easy to trace.
- **The 2.5G ports go to devices that can use them:** the Mac Studio, the NAS and the two remote cabinet uplinks. Their PoE++ is not needed in the core, but the remote cabinets could later be swapped for PoE-powered switches.
- **Fiber for the UNVR.** The SFP modules and LC-LC cable are already owned, and fiber keeps the camera VLAN on its own physical path at 10G.
- **Hosts are access ports.** SKYNET-CORE and HA Green each get one VLAN; only the FortiGate pair and the remote cabinet uplinks carry several.
- **Spares are grouped.** Ports 7–12 are one contiguous block of PoE+ ports, so a future AP, camera or lab device can be added without re-patching anything.
- **Why 16 ports and not 24:** the core has six wired devices (seven ports) on day one and ten devices (eleven ports) at full build-out. Sixteen ports cover that with a block of spares, the same two 10G SFP+ ports, four 2.5G ports, and no fan. The remote cabinets take the end devices, not the core.

### Why hosts are on access ports

An earlier draft gave SKYNET-CORE and HA Green trunk ports with legs into other VLANs, so their traffic could skip the firewall. This design drops that: **only network links are trunks, and everything between VLANs goes through the FortiGate.**

- **Fewer ways around the firewall.** A host with legs in several VLANs can bridge them if it is misconfigured or compromised. A host on one VLAN cannot.
- **Every path is a rule.** Dashboards, camera events and Apple Home traffic between VLANs are explicit FortiGate rules, logged to FortiAnalyzer, instead of invisible layer 2 paths.
- **No dependence on Home Assistant OS VLAN support.** Home Assistant OS handles tagged VLANs only from its command line, and multi-VLAN setups on it are known to be fragile. A plain access port avoids that entirely.
- **Safety stays local anyway.** HA Green and the Layer 0 plugs share VLAN 20, so heater and freeze commands never cross the firewall.
- **The cost is small.** Dashboard polling and camera events are light traffic for the 2 × 1G LACP link. If the FortiGate reboots, SKYNET-CORE's dashboards lose Home Assistant for a minute or two; Home Assistant, Layer 0, Apple Home and the alarm keep running.

### All trunk ports

| Trunk port | Native (untagged) | Tagged VLANs | Purpose |
| --- | --- | --- | --- |
| FortiGate LACP port channel (ports 1–2, 2 × 1G) | None | 10, 20, 30, 40 | Router on a stick: routes all traffic between VLANs and to the internet |
| Remote cabinet uplinks (ports 15–16, later) | None | 10, 20, 30, 40 | Extend every VLAN to the access switches |
| UniFi APs (later, on the remote cabinets) | 10 | 20, 30 | Management on 10; Wi-Fi networks for IoT and Guest |

Every other port, every server included, is an access port on a single VLAN.

### FortiGate rules between VLANs

Each rule names its sources, destinations and services. Everything not listed is denied. Exact addresses and ports live in the private policy set.

| # | From | To | For | When |
| --- | --- | --- | --- | --- |
| 1 | SKYNET-CORE, Mac Studio, admin devices (10) | HA Green (20) | Home Assistant API and dashboards; Jarvis reading HA data | Phase 1 |
| 2 | HA Green (20) | SKYNET-CORE (10) | Only the SKYNET services HA embeds or pulls (finance and media dashboards) | Phase 1 |
| 3 | Phones and laptops (10) | HA Green (20) | Home Assistant app and dashboards | End-device phase (phones move to VLAN 10 Wi-Fi) |
| 4 | Phones and laptops (10) | Apple TV (20) | AirPlay and Apple TV control | End-device phase |
| 5 | VLAN 10 ↔ VLAN 20 | Bonjour (mDNS) only | Multicast forwarding policy so VLAN 10 devices can discover the Apple TV and Home hubs; never to Guest or Cameras | End-device phase, proven with a packet capture |
| 6 | HA Green (20) | UNVR (40) | UniFi Protect events into Home Assistant (presence, motion, alarm) | End-device phase |
| 7 | Phones and laptops (10) | UNVR (40) | Camera viewing | End-device phase |
| 8 | UNVR (40) | Ubiquiti update servers | Firmware updates only | End-device phase |
| 9 | Remote site tunnel | SKYNET-CORE (10) | Named services only | With the IPsec tunnel |

Until the UniFi access points arrive, every Wi-Fi phone lands on VLAN 20 through the ASUS, next to HA Green and the Apple TV, so rules 3–5 aren't needed yet.

### Access matrix

**Direct** = same VLAN, switched inside the core switch, no firewall hop. **Via FortiGate** = routed by the router on a stick over the LACP port channel and checked against a rule above. **Blocked** = default deny.

| From ↓ / To → | VLAN 10 Base | VLAN 20 IoT | VLAN 30 Guest | VLAN 40 Cameras | Internet |
| --- | --- | --- | --- | --- | --- |
| **SKYNET-CORE** | Direct | HA Green only, via FortiGate (rule 1) | Blocked | Blocked | Via FortiGate |
| **HA Green** | SKYNET-CORE services only, via FortiGate (rule 2) | Direct | Blocked | UNVR only, via FortiGate (rule 6) | Via FortiGate |
| **Apple TV / HomePod (20)** | Replies only | Direct | Blocked | Blocked | Via FortiGate |
| **Mac Studio** | Direct | HA Green only, via FortiGate (rule 1) | Blocked | Blocked | Via FortiGate |
| **UGREEN NAS** | Direct | Blocked | Blocked | Blocked | Via FortiGate (updates) |
| **Phones / laptops (10)** | Direct | HA Green and Apple TV, via FortiGate (rules 3–5) | Blocked | UNVR only, via FortiGate (rule 7) | Via FortiGate |
| **IoT devices (20)** | Replies only | Direct | Blocked | Blocked | Via FortiGate |
| **Cameras + UNVR (40)** | Replies only | Replies only (to HA Green) | Blocked | Direct | **Blocked** (UNVR firmware updates only) |
| **Guest (30)** | Blocked | Blocked | Isolated | Blocked | Via FortiGate |
| **Remote site laptop** | Via tunnel, SKYNET-CORE named services only | Blocked | Blocked | Blocked | Its own site |

**Reading the matrix**

- The only "Direct" paths are inside a VLAN. Anything that crosses VLANs goes through the router on a stick over the LACP port channel, where a numbered rule decides it.
- "Replies only" means devices there cannot start a connection into that VLAN, but answer connections started from it. The FortiGate allows return traffic automatically.
- The life-safety path, HA Green to the Layer 0 plugs, is Direct on VLAN 20 and never depends on the firewall.

**Rules for every host**

- One access port, one VLAN, one default gateway
- IP forwarding **off**
- A host firewall on top of the FortiGate rules

---

## LACP port channel

The firewall-to-core link is an IEEE 802.3ad (LACP) aggregate of two 1G ports.

**Why**

- **Redundancy:** a cable, port, or transceiver failure on one member leaves the trunk up on the other. Routing between VLANs never drops to zero.
- **Headroom:** about 2 Gbps of aggregate capacity for routing between VLANs and internet traffic.
- **Capstone value:** demonstrates link aggregation across vendors (Fortinet and Ubiquiti).
- **Port cost:** on the Pro Max 16 PoE the pair uses two of the twelve 1G ports (1 and 2), leaving the 2.5G ports for multi-gig devices.

**What it does not do:** a single connection still tops out at 1 Gbps. LACP balances by flow, not by packet. Bulk transfers such as Mac Studio to the NAS stay inside VLAN 10 at 2.5G and never use this link.

**Compatibility**

| Side | Support |
| --- | --- |
| FortiGate 60F | LACP supported since FortiOS 6.2.4 (802.3ad aggregate interface) |
| UniFi Pro Max 16 PoE | LACP (802.3ad) port aggregation |

### Configuration design

| Setting | FortiGate | UniFi switch |
| --- | --- | --- |
| Members | Two LAN ports, removed from the default internal hardware switch | Ports 1 and 2 (1G) |
| Mode | 802.3ad aggregate, LACP **active** | Port aggregation (LACP) |
| Link speed | 1G per member | 1G per member |
| VLANs | Subinterfaces 10, 20, 30, 40 built **on the aggregate** | Aggregate profile tagged 10, 20, 30, 40 |
| Native VLAN | None used for user traffic | Matches the FortiGate side |
| Admin access | VLAN 10 subinterface only | Managed on VLAN 10 |

### Setup procedure

Do this during the Phase 1 install, before any production traffic moves. Keep a console cable or a laptop on a spare FortiGate port, because the uplink drops while the aggregate forms.

1. **Free the member ports on the FortiGate.** The 60F groups its LAN ports into one hardware switch interface by default, and a port can't join an aggregate while it is in that switch. Remove the two chosen ports from it.
2. **Create the aggregate on the FortiGate.** Make a new interface of type 802.3ad Aggregate with the two ports as members, and set LACP mode to active. Active mode makes the FortiGate start the negotiation instead of waiting for the switch.
3. **Build the VLAN subinterfaces on the aggregate.** Create VLANs 10, 20, 30 and 40 as subinterfaces of the aggregate, not of a physical port. This is the router-on-a-stick part: one logical link carrying every VLAN.
4. **Create the aggregate on the UniFi switch.** In the UniFi controller, select ports 1 and 2 and enable port aggregation. Apply a trunk profile carrying VLANs 10, 20, 30 and 40.
5. **Cable both members,** then confirm the bundle is up. The FortiGate's aggregate diagnostic should show both members negotiated, and the controller should show both ports as aggregated.
6. **Test failover.** Unplug one member cable and confirm traffic continues on the other. Plug it back in and confirm it rejoins the bundle.
7. **Record it.** Export the FortiGate config and UniFi backup, and keep them with SKYNET-CORE's recovery archive.

**Troubleshooting**

- Bundle won't form: check that both sides are LACP (UniFi does not do static LAG) and that the FortiGate side is active.
- One member stays down: check that both members negotiated the same speed and duplex.
- VLANs missing: the subinterfaces must sit on the aggregate, and the UniFi aggregate must carry the same tagged VLANs.

---

## Device roles

| Device | Role |
| --- | --- |
| **FortiGate 60F** | Firewall, routing between VLANs over the LACP port channel, IPsec hub for the remote site |
| **Pro Max 16 PoE** | Core switching; PoE held for the end-device phase |
| **SKYNET-CORE** (HP mini, Ubuntu) | Automations, Jarvis, dashboards, VM host |
| **HA Green** | Home Assistant: HVAC, energy, Layer 0 safety, camera events from UniFi Protect |
| **Mac Studio** | Local AI models and AI review pipelines |
| **Apple TV** | Apple Home hub and streaming, on VLAN 20 with HA Green and the HomePod |
| **UniFi UNVR** | UniFi Protect: cameras and recordings on VLAN 40 (end-device phase) |
| **UGREEN DXP2800 NAS** | Jellyfin media library and backups (later) |

The Mac Studio sits on a plain VLAN 10 access port (port 13, 2.5G). It reaches VLAN 10 devices directly and Home Assistant through rule 1. Anything else has to pass the firewall.

---

## SKYNET-CORE virtual machines

SKYNET-CORE is the most critical box in the design. It hosts the VMs plus the automations, and each VM attaches only to the VLAN bridges it needs.

| Workload | Network | RAM (approx.) | Role and notes |
| --- | --- | --- | --- |
| UniFi OS Server VM | VLAN 10 | 2–4 GB | Runs **UniFi Network**: adopts and manages the core switch, remote switches and APs. The network keeps forwarding if this VM is offline; only management and stats pause. |
| FortiAnalyzer VM | VLAN 10 | ~8 GB | Collects logs from both FortiGates. Free trial license: 3 devices, 1 GB/day of logs. |
| Windows VM | VLAN 10 only | 4–8 GB | Never bridged to IoT or Cameras. |
| Host: automations, Jarvis | VLAN 10 | Remainder | Jarvis automations and dashboards; reaches Home Assistant through FortiGate rule 1. Host firewall on top of the FortiGate rules. |

**RAM:** 32 GB installed, with no upgrade planned. Moving the medium and large AI models to the Mac Studio frees the room the VMs need.

### Two UniFi consoles, two jobs

UniFi Protect cannot be self-hosted, so the UniFi stack is split across two consoles:

| Console | Where | Runs | Manages |
| --- | --- | --- | --- |
| UniFi OS Server | VM on SKYNET-CORE, VLAN 10 | UniFi Network | Switches and access points |
| UniFi UNVR (later phase) | Rack U8, VLAN 40 | UniFi Protect | Cameras and recordings |

- Both consoles can sign in to the same UI account, so they show up together in UniFi Site Manager.
- The UNVR has no general internet path (one FortiGate rule allows its firmware updates), so Protect is viewed locally from VLAN 10 through one FortiGate rule (UNVR only), and HA Green receives camera events through another. Remote viewing through Ubiquiti's cloud is off by design.
- Until the UNVR arrives, only the UniFi OS Server VM exists.

---

## Layer 0 safety design

Layer 0 is the life-safety tier of the home automation system: heaters that protect a pet and freeze protection for exposed plumbing.

- **Local by design:** HA Green sits on the IoT VLAN, the same VLAN as the safety smart plugs. Safety commands stay inside the switch and never pass through the firewall, so a firewall reboot or firmware update cannot interrupt them.
- **Radio sensors:** Z-Wave sensors are unaffected by any network change.
- **Command verification and safety logging** (from the HVAC hardening project) double as migration tests during the cutover.
- **Hardware last resort:** a standalone plug-in thermostat in line with the freeze-protection heater, independent of all software.

---

## Security hardening

### FortiGate

- [ ] FortiCare active (firmware and support); mature patch releases, not the newest
- [ ] No admin access on WAN; admin restricted to trusted hosts on VLAN 10
- [ ] Two-factor login for admin
- [ ] SSL-VPN disabled; IPsec only
- [ ] Default-deny between VLANs, explicit allow rules only
- [ ] IPS, antivirus, and web filtering off (no FortiGuard subscription; avoids running on stale signatures)
- [ ] Scheduled config backup off the firewall

### UniFi

- [ ] Managed on VLAN 10; two-factor on the UI account
- [ ] Unused switch ports moved to an unused VLAN; loop protection on

### Servers

- [ ] **SKYNET-CORE:** automatic security updates, host firewall, SSH only from VLAN 10 admin devices, IP forwarding off
- [ ] **Mac Studio:** disk encryption and firewall on; the local AI API has no login, so no rule may ever open IoT or Guest into VLAN 10
- [ ] **UGREEN NAS:** scheduled snapshots, backup account that cannot delete snapshots

### HA Green

- [ ] Automatic backups plus an off-site copy
- [ ] Tested restore path (spare unit or standby VM); Z-Wave stays on its USB stick so it moves with a restore
- [ ] Recorder trimmed to limit flash wear
- [ ] SKYNET-CORE monitors an HA heartbeat and alerts outside HA

### Physical

- [ ] Cabinet locked, anchored into studs, roof fan powered from the PDU
- [ ] Unused switch ports (7–12, SFP+ 2) disabled or parked on an unused VLAN until assigned

---

## Backup and recovery

| What | Where | How |
| --- | --- | --- |
| SKYNET-CORE recovery archive (apps, configs, scripts) | On-server SSD + offline SSD | Encrypted and verified; monthly on the server, offline copy every other month |
| Off-site copy | Caleb's NAS (and his backups on mine) | Planned once the NAS is in |
| Media library | UGREEN NAS | Re-creatable from the discs |
| Home Assistant | GitHub + built-in backups | Config in Git; built-in automatic backups |
| FortiGate configs (both sites) | With the recovery archive | Scheduled export |
| UniFi controller | With the recovery archive | Built-in backups |

### Failure scenarios

| If this fails | Impact | Recovery |
| --- | --- | --- |
| SKYNET-CORE | Dashboards, Jarvis and VMs stop; network, Home Assistant and camera events keep running | Restore from the recovery archive |
| HA Green | Automations stop; Z-Wave radios unaffected | Restore backup to spare or standby VM; hardware thermostat covers freeze protection |
| Core switch | Most of the network stops | Replace and restore config; the port plan above is the re-cabling map |
| FortiGate | Internet and routing between VLANs stop; SKYNET-CORE dashboards lose HA until it is back. Layer 0, Apple Home and HA automations unaffected | Restore config |
| One port-channel member | None; trunk continues on the other link at 1G | Replace the cable or port; it rejoins the bundle |
| ISP | Internet down; local control continues | Optional future 5G backup WAN |

---

## Migration plan

Scheduled for a mild-weather window in spring 2027, after the HVAC and energy software work is complete. Each step leaves a working network.

1. **Prep SKYNET-CORE.** Bring up the UniFi OS Server and FortiAnalyzer VMs so the switch has a controller to adopt into.
2. **Install the rack.** Cabinet, PDU, FortiGate, patch panel and core switch. Build the LACP port channel on ports 1–2 and the VLAN subinterfaces on it, test member failover, then adopt the switch (see [LACP port channel](#lacp-port-channel)).
3. **Cut over routing.** The FortiGate becomes the router, with rules 1–2 in place. The ASUS switches to access-point mode on a VLAN 20 access port. Set DHCP reservations so Home Assistant integrations keep their addresses.
4. **Migrate wired devices.** Move devices off the 3650 one at a time onto the ports in the [port plan](#port-plan), running the Layer 0 command checks after each move.
5. **Add the Mac Studio** on port 13. Move the medium and large AI models and AI review pipelines off SKYNET-CORE.
6. **Add the UGREEN NAS** on port 14 when it arrives. Move Jellyfin's library to it and point the backups at it.
7. **Retire.** Keep the old ASUS and 3650 configs as a rollback until every device is verified, then retire the 3650 and the ASUS's router role.

---

## Interim state

Until UniFi access points arrive in the end-device phase:

- The ASUS provides Wi-Fi in access-point mode on VLAN 20. It cannot tag VLANs, so all Wi-Fi clients land on IoT.
- Phones and laptops on Wi-Fi share VLAN 20 with IoT devices.
- No guest Wi-Fi yet. VLAN 30 exists but has nothing broadcasting it.
- **Wired devices are fully segmented from day one.**

---

## Future phases

**End devices**

- UniFi access points with one SSID per VLAN (Base, IoT, Guest); phones move to VLAN 10, with FortiGate rules 3–5 (HA app, AirPlay, Bonjour forwarding) added and tested the same day
- UniFi UNVR (SFP+ 1) and UniFi Protect cameras on VLAN 40, replacing Eufy; camera events flow to HA Green through rule 6
- Two remote cabinets (Pro Max 16 PoE), uplinked over 2.5G copper on core ports 15 and 16

**Possible later improvements**

- 5G/LTE backup internet on the FortiGate's second WAN
- A camera recorder with drive redundancy

---

## Remote site

A second FortiGate 60F protects a remote site. It is managed from the home site.

| Part | Role |
| --- | --- |
| ISP gateway | IP passthrough mode (keeps VoIP working), Wi-Fi off |
| FortiGate 60F | Firewall; IPsec tunnel to the home site (home is the hub) |
| FortiGate LAN ports | 1G ports for the server, CloudKey and NAS; one 1G uplink to the 2960-C |
| Cisco 2960-C | PoE for 3 UniFi cameras and 2 UniFi APs; Gi0/2 uplink to the FortiGate; Gi0/1 to a 5-port gigabit switch |
| 5-port gigabit switch | Caleb's existing wired devices, with two free 1G ports |
| Linux laptop | Local server; connects to SKYNET-CORE for specific services only |
| CloudKey Gen2+ | Local UniFi Protect recording |

- No support contract on this unit. It relies on automatic patch upgrades, with firmware kept matched to the home unit before configs are synced.
- No WAN admin access and no SSL-VPN; managed only through the tunnel.
- The tunnel lands in its own firewall zone at home, allowing only specific services.

---

## Design decisions

| Decision | Reason |
| --- | --- |
| FortiGate 60F over 60E | The 60E reached end of support on Dec 29, 2026 |
| UniFi OS Server + UNVR over CloudKey | OS Server runs Network on existing hardware; Protect requires a UniFi console |
| Retire the 3650 instead of keeping it as an access layer | End of support, separate management, 1G only, power and noise |
| Core-switch uplinks instead of connecting remotes to the firewall | 60F ports are 1G; keeps traffic between cabinets on the switch |
| Two-tier collapsed core | Standard for a single site; a separate distribution layer adds cost with no benefit at this scale |
| Router on a stick | One logical trunk carries all VLANs; routing between them stays on the firewall |
| Only network links are trunks; every host on an access port | Fewest ways around the firewall; every cross-VLAN path is a logged rule; no reliance on Home Assistant OS VLAN support |
| Routing on the firewall, not the L3 switch | Every packet between VLANs is checked against policy; security over speed |
| LACP port channel (2 × 1G) to the core | Link redundancy plus headroom; both vendors support 802.3ad LACP |
| SKYNET-CORE on VLAN 10 only | Lives with home devices and the Mac Studio; reaches Home Assistant through one FortiGate rule |
| HA Green on VLAN 20 only | Life-safety traffic never depends on the firewall; everything else reaches it through FortiGate rules |
| Apple TV on VLAN 20 | Apple Home discovery (Bonjour) stays inside one VLAN; the hub sits with HA Green, the HomePod and the accessories |
| Camera events from UNVR straight to HA Green | Removes SKYNET-CORE from the camera path; one FortiGate rule instead of a relay |
| Four VLANs, cameras isolated | Cameras have no internet; only two FortiGate rules reach them |
| FortiCare only (no FortiGuard bundle) | Firmware and support are what matter; IPS and web filtering are not used |
| FortiAnalyzer on the free VM trial | Covers both FortiGates within its 3-device, 1 GB/day limits |
| No rack UPS | Whole-home Powerwall backup |
| 12U instead of 10U | Room for the UNVR directly under the switch, a full shelf zone, and a 2U shelf for the two Blu-ray burners |
| Pro Max 16 PoE instead of Pro Max 24 PoE | Eleven ports used at full build-out; the switch's 18 ports leave 7 spare, keep both 10G SFP+ ports and four 2.5G ports, and run fanless |
| LACP on 1G ports 1–2 | The FortiGate is 1G; the 2.5G ports stay free for multi-gig devices |
| Glass cabinet door | Etherlighting shows port VLAN and link status without opening the cabinet |

---

## Open items

- [ ] Final budget
- [ ] Measure cabinet location and confirm device depths
- [ ] Decide what the six spare 1G ports (7–12) are held for
- [ ] Write the FortiGate firewall policy set (rules 1–9)
- [ ] Build and packet-capture test the Bonjour forwarding policy (rule 5)
- [ ] List the services the remote site needs on SKYNET-CORE
- [ ] Map end devices to remote cabinets (end-device phase)
