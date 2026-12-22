# Caleb Edge Node — Server Overhaul Plan

> Moving Caleb's Edge node from a laptop on the ISP router with an OpenVPN client to a racked, firewall-routed site with its own phone system, NAS, and camera recorder.

**Applies to:** HP EliteBook 840 G7 (Linux Mint 22.3), Tyler/Lindale, Texas
**Authority model (unchanged):** Jarvis/Core in Alabama is the long-term library and processing authority. Caleb ingests, caches, plays, monitors, and temporarily stores.

## Rack layout

![Caleb Edge rack: 6U UniFi Toolless Mini Rack, outside equipment, and phone path](/04-Network-Infrastructure/Edge-Node/Hardening/screenshots/caleb-edge-rack.svg)

---

## What changes at a glance

| Area | Before | After |
| --- | --- | --- |
| Internet edge | ISP all-in-one gateway | ISP gateway in passthrough → FortiGate 60F |
| Link to Alabama | OpenVPN client on the laptop (`tun0`) to the ASUS router | FortiGate-to-FortiGate IPsec site-to-site tunnel |
| Laptop network | Wi-Fi / direct to ISP router | Wired through the dock to a dedicated 1G FortiGate port |
| Site switching | ISP gateway ports | FortiGate 1G ports for the server, CloudKey and NAS; Cisco 2960-C for PoE devices; TP-Link 5-port gigabit switch for wired devices |
| Media storage | Laptop SSD + `CALEB_EDGE_MEDIA` SSD | UGREEN DXP2800 NAS holds the library; SSDs become cache/staging |
| Cameras | None / Eufy-era | UniFi Protect on a CloudKey Gen2+, archives to the NAS |
| Phone | ISP handset only | ISP line → HT813 FXO → FreePBX on the laptop → HT813 FXS → cordless base |
| Power | Laptop battery | Wall → off-peak battery power station → APC UPS beside the rack → rack; laptop battery; generator for long outages |

---

## 1. Network and tunnel

The OpenVPN client goes away. The FortiGates build the tunnel, so the laptop reaches Jarvis like any other LAN device and needs no VPN software.

1. **Give the two sites non-overlapping subnets.** An IPsec tunnel cannot route between two sites using the same range. Keep Alabama's base network (VLAN 10) on its current range so Jarvis keeps its address and nothing that hard-codes it breaks. Give Caleb's site its own range that doesn't overlap.
2. **Build the site-to-site tunnel** between the two FortiGates. The tunnel lands in its own firewall zone in Alabama that allows only the named services Caleb needs on SKYNET-CORE (Open WebUI, Jellyfin, the ingest/sync endpoint, SSH for support).
3. **Wire the laptop through the dock** to its dedicated FortiGate device port and give it a DHCP reservation. Keep Wi-Fi as a disabled fallback, not the primary link.
4. **Remove OpenVPN from the laptop** only after the tunnel is proven: disable the OpenVPN service, then revoke the old client profile on the Alabama side.
5. **Update everything that assumed `tun0`:** `caleb-edge-pull.service`, the HA VPN sensor, and any script that checks the tunnel by interface name. Check reachability of SKYNET-CORE (Jarvis) instead of the interface.

### Site port layout: balancing three switches

The site has three switching layers, and each device goes where its traffic fits best:

- **FortiGate 60F built-in switch:** five 1G ports switched in hardware. The heaviest devices plug in here.
- **Cisco 2960-C:** two 1G ports (Gi0/1, Gi0/2) plus PoE access ports. It powers the cameras and APs.
- **TP-Link 5-port gigabit switch (unmanaged):** Caleb's existing switch. It keeps his wired devices at 1G and has two free 1G ports.

```mermaid
flowchart TB
    ISP["ISP gateway<br/>passthrough · phone stays here"] --> WAN["FortiGate WAN"]
    subgraph FG ["FortiGate 60F · hardware switch · 1G"]
        P1["internal1"]
        P2["internal2"]
        P3["internal3"]
        P4["internal4"]
        P5["internal5 · spare, shut"]
    end
    WAN --- FG
    P2 --> SRV["Caleb server"]
    P3 --> CK["CloudKey Gen2+<br/>USB-C power"]
    P4 --> NAS["NAS · media library"]
    P1 ==>|"1G uplink"| G2
    subgraph SW ["Cisco 2960-C"]
        G2["Gi0/2"]
        G1["Gi0/1"]
        FE["PoE access ports"]
    end
    FE -->|"PoE"| CAM["3 UniFi cameras"]
    FE -->|"PoE"| AP["2 UniFi APs"]
    FE --> HT["HT813 phone gateway"]
    G1 ==>|"1G"| TP["TP-Link 5-port gigabit switch"]
    TP --> EX["2 existing wired devices"]
    TP --> FREE["2 free 1G ports<br/>non-PoE devices"]
```

**FortiGate 60F**

| Port | Connects to | Why |
| --- | --- | --- |
| internal1 | 2960-C Gi0/2 | 1G uplink for everything behind the 2960-C |
| internal2 | Caleb server | Jellyfin, Home Assistant and the IPsec path to Jarvis |
| internal3 | CloudKey Gen2+ | Camera recording lands on the FortiGate's 1G fabric, not a 2960-C access port. Powered by its USB-C adapter: the 60F has no PoE |
| internal4 | NAS | Server ↔ NAS library reads never leave the FortiGate |
| internal5 | — | Spare 1G port, removed from the LAN and shut down until needed |

**Cisco 2960-C**

| Port | Connects to |
| --- | --- |
| Gi0/2 | Uplink to FortiGate internal1 |
| Gi0/1 | TP-Link 5-port gigabit switch |
| PoE access ports | 3 UniFi cameras, 2 UniFi APs |
| Access port | Grandstream HT813 (own power adapter) |
| Remaining PoE ports | Any new device that needs PoE |

**TP-Link 5-port gigabit switch**

| Ports | Connects to |
| --- | --- |
| 1 | Uplink from 2960-C Gi0/1 |
| 2 | Caleb's existing wired devices |
| 2 | Free: two additional 1G connections for devices that don't need PoE |

**How the traffic balances**

| Traffic | Path | Speed |
| --- | --- | --- |
| Server ↔ NAS (Jellyfin library) | Inside the FortiGate switch | 1G, never touches the 2960-C |
| Cameras → CloudKey | 2960-C → Gi0/2 uplink → FortiGate | 1G uplink, light load |
| TP-Link devices → server / internet | Gi0/1 → Gi0/2 → FortiGate | 1G end to end |
| TP-Link devices ↔ each other | Stays on the TP-Link | 1G, no uplink used |
| Wi-Fi clients | AP → 2960-C access port → uplink | Limited by the 2960-C access port speed |

The Gi0/2 uplink is the one shared link: camera recording, Wi-Fi and the TP-Link devices all cross it. If Wi-Fi ever needs more than the access ports give, an AP can move to FortiGate internal5 with a PoE injector.

The FortiGate configuration for this layout is in [Firewall Protections — configs](../../Firewall-Security/configs/).

## 2. Laptop host

| Setting | Why |
| --- | --- |
| **Battery charge limit (~80%)** in the HP BIOS (Battery Health Manager, if offered) | A battery held at 100% in a warm rack swells over time. A cap keeps the built-in UPS healthy for years. |
| **Auto power-on when AC returns**, if the BIOS offers it | After a long outage drains the battery, the server comes back without anyone pressing the button. |
| **Lid closed = keep running** (`HandleLidSwitch=ignore` in `/etc/systemd/logind.conf`) | The laptop lives closed on a shelf. |
| **Vents clear** of the dock and shelf lip | It sits directly under the switch shelf, with little room for airflow. |
| **Automatic security updates** (`unattended-upgrades`) | It's an always-on, remotely reachable node. |

**RAM:** 24 GB (16 + 8). The mismatched sticks are fine; the shared part runs in dual-channel and the extra 8 GB in single-channel.

## 3. Services on the laptop

| Service | Runs as | Notes |
| --- | --- | --- |
| Home Assistant | Docker | Weather, cameras, network and UPS monitoring (section 5) |
| Jellyfin | Docker | Library on the NAS; turn on Intel Quick Sync hardware transcoding |
| FreePBX / Asterisk | Docker or native | Phone system (section 6) |
| `caleb-edge-pull` | systemd | Reverse-sync worker; repoint to the tunnel path |
| Local Events | Dashboard + Sun/Wed maintenance | No change |
| Node API (Rust/Axum) | systemd | No change |
| SSH + XRDP | systemd | Reachable only from the Caleb LAN and the Alabama tunnel zone |

## 4. Storage

1. **Mount the NAS share on the laptop** through `/etc/fstab` with the `x-systemd.automount` option, so it mounts on demand and errors out if the NAS isn't reachable.
2. **Lock the empty mount folder first** (`sudo chattr +i /srv/media/nas`). If the NAS is ever offline, writes fail instead of quietly filling the laptop's SSD.
3. **Library layout:** Jellyfin's library lives on the NAS. The laptop SSD and `CALEB_EDGE_MEDIA` become cache and staging (`/srv/staging`).
4. **Keep the storage-full rule:** if Caleb's storage is full, the pipeline still sends the rip to Jarvis, Jarvis finalizes it into the Alabama library, and Caleb can sync it back later. A full Edge cache must never stop a valid ingest.
5. **Back up the laptop's configs** (Docker compose files, HA config, FreePBX backup, systemd units) to the NAS *and* to Jarvis.

## 5. Home Assistant

| Job | How |
| --- | --- |
| Severe weather (Tyler/Lindale) | National Weather Service integration + an NWS alerts integration; alert on watches and warnings |
| Cameras | UniFi Protect integration pointed at the CloudKey Gen2+ (local user, not the cloud account) |
| Internet / tunnel health | Ping sensors to the FortiGate, a public address, and SKYNET-CORE (Jarvis) through the tunnel |
| UPS | Plug the APC's USB into the dock, run NUT on the laptop, add HA's Network UPS Tools integration; shut down cleanly on low battery |
| Key devices | Ping/uptime sensors for the 2960-C, CloudKey, HT813, NAS, both APs and all three cameras |
| Phone health | Alert if FreePBX stops responding (see the 911 note below) |

## 6. Phone system

```text
ISP TEL → HT813 FXO → (SIP over the 2960-C) → FreePBX on the laptop → HT813 FXS → cordless phone base
```

1. Register the HT813's FXO port as a trunk and its FXS port as an extension in FreePBX.
2. Keep SIP (5060 UDP) and the RTP media range LAN-only. Never forward them on the FortiGate.
3. **911 must work when FreePBX is down.** Every call goes through the laptop. The HT813's lifeline relay only bypasses the PBX when the HT813 itself loses power. Set a fallback so the FXS port can use the FXO line directly when the PBX isn't reachable, or keep a basic corded phone that plugs into the gateway's TEL port. Verify emergency calling after setup.
4. **Put the ISP gateway on battery power.** It carries both the internet and the phone line, but it sits behind the TV, not in the APC-protected rack.

## 7. Power and off-peak battery

```text
Wall outlet → smart plug (HA schedule) → LiFePO4 power station → APC UPS (beside rack) → 1U power strip → rack
```

1. **The power station charges off-peak and carries the rack on-peak.** Caleb's HA turns the smart plug off at the start of the peak-rate window and back on when it ends. While the plug is off, the rack runs from the battery. While it's on, the station passes wall power through and recharges.
2. **The APC stays as the instant switch.** It covers any brief gap when the station changes between wall and battery power, so the station's own UPS speed doesn't matter.
3. **Set the APC's input sensitivity to low** (if its model allows) so it accepts the station's inverter power instead of switching to its own battery. The station must have a pure sine wave inverter.
4. **Size:** the rack draws roughly 150–200 W (estimate; measure it with the station's display). A ~1 kWh LiFePO4 station covers about 4–5 hours of peak time, or adds that much outage runtime ahead of the APC.
5. **Monitor both batteries in HA:** the APC through NUT (section 5) and the station through its app integration or the smart plug's power reading.

## 8. Cameras

- The UniFi cameras are powered by the 2960-C's PoE ports and recorded by the CloudKey Gen2+ on its SSD. The CloudKey sits on its own FortiGate port.
- **Long-term archives on the NAS:** confirm Caleb's Protect version can archive to a network share. If not, a scheduled script on the laptop exports clips to the NAS.

## 9. Access rules

- Caleb keeps a **standard user** in Open WebUI with lightweight models only. After the Alabama AI move, the small models stay on SKYNET-CORE (`phi3:mini`, `llama3.2:3b`). If `deepseek-coder:latest` is dropped there, take it off his allowed list.
- No router admin, no unrestricted sudo on Alabama servers, no financial Jarvis modules, no money movement or admin workflows.
- Revoke and regenerate credentials if the laptop is lost or replaced.

## 10. Order of work

1. Racking and cabling: power strip, FortiGate, patch panel, Cisco 2960-C, shelves.
2. FortiGate: WAN behind the ISP gateway, Caleb subnet, IPsec tunnel to Alabama, tunnel zone rules.
3. Move the laptop to wired through the dock; prove Jarvis is reachable through the tunnel.
4. Retire OpenVPN; update `caleb-edge-pull` and HA sensors.
5. NAS: create shares, mount with the safety lock, move the Jellyfin library.
6. CloudKey and cameras; Protect integration in HA.
7. HT813 + FreePBX; test inbound, outbound, and the 911 fallback.
8. Power station + smart plug schedule; UPS monitoring with NUT; test a clean shutdown.
9. Battery charge limit, auto power-on, lid behavior.
10. Update the docs and freeze production again.

## Still to confirm

- CPU model (decides Jellyfin transcoding capability)
- Whether the HP BIOS offers a charge limit and auto power-on
- Caleb's site subnet and the Alabama VLAN 10 range
- Protect version on the CloudKey and whether NAS archiving is supported
- The 2960-C model's PoE budget covers the five powered devices (`show power inline`)
