# Host System

This directory documents the **host system layer** of the SKYNET infrastructure server (`skynetcam-ser`).

The host is the foundation of the whole environment. It keeps every service running, divides CPU, memory and storage between workloads, and makes sure virtual machines, containers and local AI coexist without interfering with each other.

Unlike a traditional desktop, the host is a **dedicated infrastructure node** built for stability, uptime and controlled resource sharing.

> Part of the [RDP / VM / JARVIS infrastructure](../README.md) · see the [master README](../../README.md) for the full system.

---

## Table of Contents

1. [How It Works](#how-it-works)
2. [Role of the Host System](#role-of-the-host-system)
3. [Hardware Platform](#hardware-platform)
4. [Host Operating System](#host-operating-system)
5. [Infrastructure Management (Cockpit)](#infrastructure-management-cockpit)
6. [Container Runtime](#container-runtime)
7. [Resource Allocation Strategy](#resource-allocation-strategy)
8. [CPU, AI and Thermal Governance](#cpu-ai-and-thermal-governance)
9. [Storage Coordination](#storage-coordination)
10. [Scheduled Services (systemd)](#scheduled-services-systemd)
11. [Operational Behavior](#operational-behavior)
12. [Health Checks](#health-checks)
13. [Backup and Recovery](#backup-and-recovery)
14. [Security Model](#security-model)
15. [Server Hardening](#server-hardening)
16. [Stability Design](#stability-design)

---

## How It Works

The host runs four kinds of work side by side and keeps each one in its lane:

| Workload | Runs as | Example | Host's job |
|---|---|---|---|
| **Always-on services** | Docker containers | Jellyfin, Eufy bridge, Open WebUI, Actual Budget | Keep them up, restart them on failure |
| **Full operating systems** | KVM virtual machines | Windows 11 admin VM, EVE-NG lab | Give them fixed CPU, memory and disk |
| **Scheduled jobs** | systemd timers | Gusto agent, JARVIS reviews, Local Events, Alabama Power import | Run them on time, log results |
| **Local AI** | Ollama, behind the JARVIS harness | Weekly HA review, finance, event enrichment | Cap CPU and heat so AI never starves the VMs |

```mermaid
flowchart TB
    subgraph HW["Hardware · Ryzen 4C/8T · ~32 GB · 2 × 512 GB SSD + 1 TB HDD"]
        direction TB
        subgraph OS["Ubuntu Server (headless)"]
            direction LR
            SD["systemd<br/>services + timers"]
            DK["Docker runtime"]
            KV["KVM / libvirt"]
            OL["Ollama<br/>(localhost)"]
            CK["Cockpit"]
        end
    end

    DK --> C1["Jellyfin · eufy_ws · Open WebUI ·<br/>Actual Budget · WatchState ·<br/>Gusto agent · ARM (on demand)"]
    KV --> V1["Windows 11 Pro VM<br/>10 GB · 2 vCPU"]
    KV --> V2["EVE-NG VM<br/>14 GB · 4 vCPU<br/>(only while running)"]
    SD --> J1["JARVIS harness<br/>window gate · thermal ladder ·<br/>core split · router"]
    J1 --> OL
    SD --> T1["Timers: Gusto · JARVIS ·<br/>Local Events · backups · health"]
    CK -.->|"monitors"| KV
    CK -.->|"monitors"| DK
```

---

## Role of the Host System

The host is the **control and execution layer** beneath all higher-level services. It is responsible for:

- managing CPU and memory allocation across workloads  
- keeping system, VM, application and media data on separate storage  
- running the Docker runtime for persistent services  
- supporting KVM-based virtualization  
- governing local AI so it can't overheat the machine or crowd out the VMs  
- running scheduled jobs through systemd  
- providing monitoring and management interfaces  
- making sure every service recovers automatically after a restart  

This lets the system work as a **24/7 infrastructure platform** rather than a user-operated machine.

---

## Hardware Platform

| Resource | Specification |
|---|---|
| Form factor | Mini desktop server |
| CPU | AMD Ryzen, 4 cores / 8 threads, all allocated to Ubuntu |
| Memory | ~32 GB RAM |
| Storage | 2 × 512 GB SSD + 1 TB HDD |
| Network | Wired to the Cisco Catalyst 3650 on a trunk carrying VLAN 10 (home) and VLAN 50 (EVE-NG lab). SKYNET works in both networks but never routes between them |

---

## Host Operating System

### Ubuntu Server

The host runs **Ubuntu Server 24.04** in a headless configuration. This provides:

- low-overhead operation  
- direct access to Linux-native virtualization (KVM)  
- native Docker support  
- systemd for services, timers, and encrypted credentials  
- a stable long-term runtime for automation services  

No desktop environment is installed, so all resources go to infrastructure workloads.

---

## Infrastructure Management (Cockpit)

<p align="center">
  <img src="../Screenshots/IMG_1350.png" width="600"/>
</p>

**Cockpit** is the primary web management interface for the host. The screenshot shows:

- active virtual machines running on the host  
- system-level visibility into infrastructure workloads  
- centralized control of VM lifecycle and system resources  

Cockpit provides:

- real-time CPU and memory monitoring  
- storage and disk management  
- VM control through libvirt  
- service visibility across the host  

It removes the need for a separate hypervisor dashboard. Cockpit is reachable **only over the VPN**. Day-to-day terminal work happens over SSH through **MobaXterm**.

---

## Container Runtime

<p align="center">
  <img src="../Screenshots/IMG_1354.png" width="600"/>
</p>

Docker containers run directly on the host and provide persistent support services.

| Container | Purpose | Lifecycle |
|---|---|---|
| Jellyfin | Media server | Always on |
| eufy_ws | Eufy security bridge to Home Assistant (presence + cameras) | Always on |
| Open WebUI | Chat front end for local models (read-only JARVIS tools) | Always on |
| Actual Budget | Financial ledger | Always on |
| WatchState | Media watch-state sync | Always on |
| Gusto agent | Shift time-clock automation | Always on |
| ARM | Automatic disc ripping for the media pipeline | **On demand** (normally stopped) |
| Alabama Power importer | Daily usage import into HA long-term statistics | **Scheduled job** (starts, runs, exits) |

The host is responsible for:

- keeping containers up and honoring restart policies  
- managing container resource usage  
- isolating container workloads from virtual machines  

Containers are a deployment boundary, **not a security boundary**: published ports and bind mounts are reviewed like any other host service.

---

## Resource Allocation Strategy

The host is deliberately balanced so several workload types can run at once.

### Memory (~32 GB)

| Workload | Allocation | Notes |
|---|---|---|
| Windows 11 VM | ~10 GB | Admin workstation |
| EVE-NG VM | ~14 GB | **Only while running**; the lab has priority over AI campaigns |
| Host + Docker + local AI | ~8 GB | Grows to ~22 GB whenever EVE-NG is off |

```mermaid
pie showData
    title Memory allocation with EVE-NG running (GB)
    "Windows 11 VM" : 10
    "EVE-NG VM" : 14
    "Host + Docker + AI" : 8
```

### CPU (8 threads)

| Workload | Allocation |
|---|---|
| Windows 11 VM | 2 vCPU |
| EVE-NG VM | 4 vCPU |
| Host + Docker | Remaining threads |
| Local AI | Governed by the AI harness (below) |

This prioritizes lab performance for EVE-NG, responsiveness of the Windows admin environment, and consistent performance for always-on services.

---

## CPU, AI and Thermal Governance

Local AI is the heaviest and hottest workload on this machine. In testing, an 8B model with a large prompt pushed the CPU to **about 94–95 °C** and used nearly all threads. The host therefore treats AI as a **governed** workload, never a free-for-all.

| Control | What it does |
|---|---|
| **Small prompts** | Python compresses evidence first; models only see short briefs |
| **CPU ceiling** (`ollama-ceiling`) | Normal AI limit is 4 threads (400%), with a temporary boost to 6 or 8 for a deliberate large job, then back to normal automatically |
| **Window gate** | Heavy AI campaigns run only in maintenance windows: Wed 00:00–06:00, Fri 00:00–04:00, Sun 00:00–06:00 |
| **Core split** | During a campaign the Windows VM is pinned to CPUs 0–3 and AI to CPUs 4–7, then restored (`virsh vcpupin` + systemd `AllowedCPUs`) |
| **Thermal ladder** | CPU temperature (k10temp) is watched during inference; jobs slow down or stop before the CPU stays near its limit |
| **Guards** | A failing model is retired for the window; crashes are capped at 3 strikes per job |
| **Lab priority** | When EVE-NG is running, AI campaigns yield |

```mermaid
flowchart LR
    subgraph NORMAL["Normal operation"]
        direction TB
        N1["Windows VM · 2 vCPU"]
        N2["Host + Docker"]
        N3["AI capped at 4 threads"]
    end
    subgraph CAMPAIGN["AI maintenance window"]
        direction TB
        C1["CPUs 0–3<br/>Windows VM + emulator threads"]
        C2["CPUs 4–7<br/>AI (Ollama)"]
        C3["Thermal ladder<br/>watches k10temp"]
    end
    NORMAL -->|"window opens<br/>(ExecStartPre: pin cores)"| CAMPAIGN
    CAMPAIGN -->|"window closes<br/>(ExecStopPost: restore)"| NORMAL
```

---

## Storage Coordination

The host uses separate storage tiers so that one workload's disk activity can't slow down another.

| Device | Mount | Holds |
|---|---|---|
| **Primary SSD** | `/` | Ubuntu OS, Docker runtime, system configuration |
| **Secondary SSD** (NVMe in a USB enclosure) | `/mnt/appdata` | VM disk images (Windows ≈ 150 GB, EVE-NG ≈ 170 GB), application data, the JARVIS workspace, and the encrypted **recovery archive** |
| **1 TB HDD** | `/mnt/media` | Jellyfin media library and other re-creatable data. No backups live here |
| **Offline SSD** (not attached) | — | Second copy of the recovery archive, stored away from the network cabinet |

```mermaid
flowchart LR
    subgraph SSD1["Primary SSD · /"]
        OSD["Ubuntu OS"]
        DKR["Docker runtime"]
        CFG["System config"]
    end
    subgraph SSD2["Secondary SSD · /mnt/appdata"]
        VM["VM disk images"]
        APP["App data"]
        JW["JARVIS workspace"]
        BK["Recovery archive<br/>(encrypted)"]
    end
    subgraph HDD["1 TB HDD · /mnt/media"]
        MED["Jellyfin library"]
    end
    OFF["Offline SSD<br/>(stored away from the rack)"]
    APP -->|"monthly encrypted archive"| BK
    BK -.->|"copied every other month"| OFF
```

This separation means:

- VM disk I/O does not impact system services  
- media streaming does not affect automation workloads  
- a second copy of the recovery backup is kept **offline**, off the server entirely  
- performance stays predictable across all layers  

`skynet-check` watches the free space on `/`, `/mnt/appdata`, and `/mnt/media`.

---

## Scheduled Services (systemd)

Recurring work runs as **systemd services and timers**, not ad-hoc cron jobs, so every run is logged in the journal and its result can be checked.

| Area | Examples |
|---|---|
| Gusto | Shift lifecycle and dispatcher timers; the agent container |
| JARVIS | HA history pull and weekly review, HVAC audits, AI window gate, thermal control |
| Local Events | Event discovery and Home Assistant board refresh |
| Finance | Source collectors and reconciliation (with reauthentication via encrypted systemd credentials) |
| Media / ARM | Disc-watch autostart and supervisor |
| Host | Backup age check, health checks, package updates |

`jarvis-status` lists the next scheduled runs and every shortcut command on the host.

---

## Operational Behavior

At boot the server brings itself fully online without manual steps:

```mermaid
sequenceDiagram
    autonumber
    participant HW as Hardware
    participant OS as Ubuntu / systemd
    participant D as Docker
    participant K as KVM / libvirt
    participant J as JARVIS timers
    participant A as Admin (VPN)

    HW->>OS: Boot, mount / · /mnt/appdata · /mnt/media
    OS->>D: Start Docker, containers with restart policies come up
    OS->>K: libvirt starts, VMs available (autostart as configured)
    OS->>J: Timers armed (Gusto, JARVIS, Local Events, backups)
    A->>OS: skynet-check / jarvis-status
    OS-->>A: OK · WARN · FAIL summary
```

1. Host boots and mounts all three drives.
2. Docker services start automatically.
3. Virtual machines become available.
4. systemd timers are armed for scheduled work.
5. Cockpit and the health-check commands provide visibility.
6. Infrastructure services stay continuously available.

---

## Health Checks

Three commands give a fast view of the whole host:

| Command | What it shows |
|---|---|
| **`skynet-check`** | One-screen OK / WARN / FAIL summary: load, memory, disks, CPU temperature, failed systemd units, Gusto status, Docker containers, VMs, backup age, pending updates. `-v` adds detail; `--full` also runs the full legacy report. Exit codes 0 / 1 / 2 make it scriptable. |
| **`jarvis-status`** | Runs `skynet-check`, shows upcoming JARVIS timers, and lists every shortcut command grouped by area |
| **`node-status`** | The original detailed system report, including primary and secondary backup status |

Expected exceptions are handled explicitly, not ignored. For example, ARM is expected to be stopped between discs, and a retired test unit is excluded from failure counts.

---

## Backup and Recovery

`skynet-backup` builds the recovery archive: application data, configs, Compose files, scripts and the JARVIS workspace, packed and encrypted with **GPG (AES-256)** and paired with a **SHA-256** checksum. Video files are left out because the discs can be ripped again, which cut the JARVIS workspace in the archive from **114 GB to 2.3 GB**.

| Copy | Where | Refresh | Why |
|---|---|---|---|
| **On-server** | App-data SSD | Monthly | Fast restore of a single file or service |
| **Offline** | Separate SSD, unplugged and stored away from the network cabinet | Every other month | Survives a failed server, ransomware or a cabinet fire |
| **Off-site** (planned) | Caleb's NAS, with Caleb's backups kept on mine in return | After the NAS upgrade | Survives losing the whole house |

- A new archive replaces the old one only after it passes its checksum and a **full test decrypt**, so a good copy always exists.
- **Verified, not assumed:** the first scripted archive (Dec 7, 2026: 4.2 GB, 96,896 files) passed the checksum, the full decrypt and a restore test in which a system file pulled from the archive matched the live copy. The first offline copy was made on Dec 25, 2026.
- Backups moved **off the media HDD** on Dec 7 after it reported 872 reallocated sectors; that disk now holds only re-creatable media.
- `skynet-check` and `node-status` report the backup's age and warn when it is overdue.
- Home Assistant's configuration is backed up separately to GitHub.

---

## Security Model

- **VPN-only access.** Nothing is port-forwarded to the internet. Remote access is by ASUS OpenVPN (admin laptop and Caleb's edge node) or ASUS Instant Guard (phone and tablet).
- **Host firewall.** ufw plus `DOCKER-USER` rules (live since Dec 6, 2026) allow each service only from named sources. See [Server Hardening](#server-hardening).
- **Local AI stays local.** Ollama listens on localhost only; the JARVIS AI router in front of it is firewalled to the host, its containers, Home Assistant and the admin devices.
- **Secrets stay out of the repo.** Service credentials are kept in protected environment files or **systemd encrypted credentials**, never in Git.
- **Lab isolation.** The EVE-NG VM sits on VLAN 50; being attached to both VLANs doesn't mean the host routes between them.
- **Containers and VMs are not automatic security boundaries.** Bridges, published ports and guest NICs are verified individually.

---

## Server Hardening

In December 2026 SKYNET went through the same process as the HVAC and energy pipelines: **audit first, log what is objectively wrong, agree each fix, then change one thing at a time and re-check.**

```mermaid
flowchart LR
    A["Read-only audit<br/>Dec 5 + Dec 6"] --> R["Findings register<br/>severity · evidence · fix"]
    R --> B["Fresh, verified backup<br/>before any change"]
    B --> F["Network exposure<br/>firewall · bindings"]
    F --> AC["Access<br/>accounts · sudo · secrets"]
    AC --> U["Updates + cleanup"]
    U --> V["Re-run the audit<br/>mark Verified"]
```

**Rules for every change:** a tested backup exists first; firewall changes apply with a **5-minute automatic rollback** unless confirmed, so a bad rule can't lock me out; each finding moves **Open → Agreed → Fixed → Verified**; and anything I decide not to fix is recorded as an accepted risk with the reason.

### Results

| | Count |
|---|---|
| Findings from the two audits | **25** (5 high · 8 medium · 12 low) |
| Fixed or verified | **21** |
| In progress | **1** (Caleb's edge-node SSH access) |
| Accepted risks, with a documented reason | **3** |
| High-severity findings closed | **4 of 5** |

```mermaid
pie showData
    title SKYNET hardening findings (Jan 1, 2027)
    "Fixed" : 15
    "Verified, no change needed" : 6
    "In progress" : 1
    "Accepted risk" : 3
```

### What changed

| Area | Found | Done | Status |
|---|---|---|---|
| **Backups** (high) | Newest archive was from Aug 24, 2026, made by hand, with nothing scheduling it, on a disk showing wear | `skynet-backup` script; archive verified and restore-tested Dec 7; offline copy Dec 25 | ✅ Fixed |
| **Host firewall** (high) | None. Every service was reachable from anything on the LAN, over IPv4 and IPv6 | ufw + `DOCKER-USER` default-deny with per-service source lists, managed by one script with preview, rollback and confirm | ✅ Fixed Dec 6 |
| **Eufy bridge** (high) | The container had no login and was published to the whole network | Firewalled to Home Assistant Green and the admin devices, without touching the container (it is the oldest, most connected pipeline) | ✅ Fixed Dec 6 |
| **Media disk health** (high) | The 1 TB HDD had **872 reallocated sectors** | Count watched: unchanged Dec 5 → Dec 7, nothing pending; backups moved off it; it keeps only media that can be re-ripped | ✅ Fixed |
| **Caleb's edge node** (high) | Two of its SSH keys logged in to an account with admin rights | Agreed: log what each key really runs, then move them to a non-admin account limited to file drops in fixed folders and the AI service. The edge can drop files and pull media, but not change the server | 🟡 In progress |
| **Lab isolation** (medium) | Docker needs IP forwarding on, so SKYNET could route lab traffic into the home LAN | `DOCKER-USER` drops forwarded traffic between the lab and home bridges in both directions | ✅ Fixed |
| **Services listening everywhere** (medium) | The AI router, the Local Events dashboard and Cockpit answered on every interface | AI router firewalled (not rebound, so Open WebUI keeps working); dashboard bound to the home address; Cockpit limited to admin devices and the VPN | ✅ Fixed |
| **Windows admin VM** (medium) | Bridged VM, so the host firewall never sees it; its RDP rules allowed any address | RDP limited to the home network and the two VPN pools in Windows Defender Firewall | ✅ Verified Dec 8 |
| **App-data SSD** (medium) | USB enclosure hid its health data | Read through the enclosure: healthy, 0 % wear, 100 % spare | ✅ Verified |
| **SSH options, fail2ban** (medium) | Defaults left more open than needed | Not changed by choice: the firewall already limits SSH to named admin devices and a rate-limited VPN rule | Accepted risk |
| **Cleanup** (low) | 3.9 GB of journal logs, a dead sudo rule, a stray Ollama listen line, unused root-equivalent group membership, loose config permissions, idle Wi-Fi and modem services, 103 pending updates | Journal capped at **1 GB**, dead rule removed, line removed, group dropped, files set to owner-only, services disabled, updates installed | ✅ Fixed |
| **Media drive permissions** (low) | NTFS mount shows every file as writable by all | Left as is: the ripping container writes as a different user | Accepted risk |

> The full register, with the exact rules, addresses and commands, is kept privately. The firewall design is documented in [Host Firewalls](../../04-Network-Infrastructure/Firewall-Security/02-Host-Firewalls.md).

### Still to do

- Finish the Caleb edge-node key restriction (the last open high finding).
- Move Caleb's link from OpenVPN to FortiGate IPsec with the rack upgrade.
- Plan the Ubuntu 26.04 LTS upgrade for after the rack upgrade, not during hardening.

---

## Stability Design

The host is designed to prevent common failure modes:

| Risk | How it is contained |
|---|---|
| Windows updates or reboots | Run inside the VM; infrastructure keeps running |
| Container crash | Restart policy brings it back; VMs unaffected |
| Lab experiments | Isolated VM on VLAN 50; production services untouched |
| AI overheating the CPU | Thread ceiling, window gate, core split, thermal ladder |
| Disk contention | Separate drives for system, VMs/app data, and media/backup |
| Data loss | Verified, encrypted recovery archive on the server plus an offline copy, and HA config in Git |
| Silent failures | `skynet-check` reports failed units, stopped containers, overdue backups |
| A bad firewall change | Applied with a 5-minute automatic rollback unless confirmed |

The result: automation keeps running, services recover automatically, and system behavior stays predictable.

---

## Why the Host Layer Matters

The host is what turns a collection of tools into a **cohesive infrastructure platform**. It ensures:

- continuous uptime for smart home support services  
- controlled interaction between containers, VMs and local AI  
- reliable execution of scheduled automation  
- centralized management and health checks for every component  
- a recoverable system, not just a running one  

Without this layer, the system would behave like a workstation.

With it, the system behaves like a **dedicated 24/7 infrastructure server**.
