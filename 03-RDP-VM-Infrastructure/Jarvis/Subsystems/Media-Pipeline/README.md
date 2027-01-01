# JARVIS Media Pipeline

> **Rules-first, AI-assisted physical-media ingestion and Jellyfin publishing for SKYNET / JARVIS**
> DVD · Blu-ray · CD · Caleb remote intake → guarded rip → encode → PASS-gated import → verified eject

<p align="left">
  <img alt="Status" src="https://img.shields.io/badge/status-first%20unattended%20disc%E2%86%92Jellyfin%20run%20proven-2ea44f">
  <img alt="Drives" src="https://img.shields.io/badge/optical%20drives-2%20healthy-2ea44f">
  <img alt="Rule" src="https://img.shields.io/badge/rule-NO%20PASS%20%3D%20NO%20MOVE-d73a49">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Ubuntu%2024.04%20LTS-E95420">
  <img alt="Jellyfin" src="https://img.shields.io/badge/Jellyfin-10.11.11%20%C2%B7%20VAAPI-7B3FE4">
  <img alt="Checkpoint" src="https://img.shields.io/badge/checkpoint-2027--01--01-1f6feb">
</p>

| | |
|---|---|
| **Documentation checkpoint** | January 1, 2027 (replaces the November 4, 2026 checkpoint) |
| **Host** | SKYNET (`skynetcam-ser`, 192.168.50.51) · Ubuntu 24.04 LTS · Ryzen 3 PRO 4350GE |
| **Repository location** | `03-RDP-VM-Infrastructure/Jarvis/Subsystems/Media-Pipeline/README.md` |
| **Runtime code** | `~/rdp-scripts/Jarvis/media/` · system helpers in `/usr/local/sbin/` |
| **Library (1 TB, Jellyfin only)** | `/mnt/media` · **Working storage (512 GB)** `/mnt/appdata` |
| **State in one line** | Both drives are back in service. One TV disc has gone from disc to Jellyfin on its own, and duplicate-skip, verified-eject and audio episode-ID safeguards are live. |

> [!IMPORTANT]
> **Sacred move rule: NO VALIDATION PASS = NO FINAL LIBRARY MOVE.** Nothing is deleted: files that prove to be bad go to a **hold** folder and can be restored. A language model cannot approve its own file changes, overwrite media, or bypass deterministic checks.

> [!NOTE]
> "Disk burning" is the project's historical name. The pipeline **reads, rips, validates and imports** physical media. It does not write to blank discs.

---

## Contents

1. [Dashboard tour](#1-dashboard-tour)
2. [What changed since November](#2-what-changed-since-november)
3. [Status and acceptance](#3-status-and-acceptance)
4. [End-to-end flow](#4-end-to-end-flow)
5. [Drives and routing](#5-drives-and-routing)
6. [Safeguards](#6-safeguards)
7. [Episode doctor: identifying episodes by audio](#7-episode-doctor-identifying-episodes-by-audio)
8. [Encode, validation and import](#8-encode-validation-and-import)
9. [Caleb's remote node](#9-calebs-remote-node)
10. [Storage, schedules and resource policy](#10-storage-schedules-and-resource-policy)
11. [Library repair log](#11-library-repair-log)
12. [Operator commands](#12-operator-commands)
13. [Outstanding work](#13-outstanding-work)
14. [Evidence and design rules](#14-evidence-and-design-rules)

---

## 1. Dashboard tour

The **JARVIS Command** dashboard in Home Assistant is fed by the SKYNET exporter (v1.6, feed 1.5). It refreshes every few seconds and shows only what the pipeline has actually recorded.

### Command overview
<p align="center">
  <img src="Screenshots/Screenshot%202026-12-30%20162559.png" alt="JARVIS Command overview: SKYNET health, disc pipeline, storage and Caleb edge node" width="950"/>
</p>
<p align="center"><em>The SKYNET gauges (CPU temperature, load, memory), the disc pipeline stages (Disc → Rip → Encode → Validate → Library), storage for all three drives with the 85 % import guard, held items, and Caleb's edge node.</em></p>

### Live media pipeline
<p align="center">
  <img src="Screenshots/Screenshot%202026-12-30%20162532.png" alt="Live media pipeline, where discs are waiting, validation results, intake lanes and Caleb incoming queue" width="950"/>
</p>
<p align="center"><em>The OpenVPN tunnel → receiving → JARVIS (local AI, advisory) → processing → PASS-only import gate → Jellyfin. Also shown: queue and review counts, the three intake lanes, and Caleb's incoming queue.</em></p>

### Schedule, alerts and timers
<p align="center">
  <img src="Screenshots/Screenshot%202026-12-30%20162619.png" alt="Connected devices and the 7-day schedule timeline" width="950"/>
</p>
<p align="center">
  <img src="Screenshots/Screenshot%202026-12-30%20162637.png" alt="Alerts, your timers and Jellyfin status" width="950"/>
</p>
<p align="center"><em>The 7-day timeline shows the SKYNET media window (top), Caleb's VPN, events AI and transfer slots (middle), and every timer (ticks), with a red line for now. Below it: open alerts, failed and next-up timers, and Jellyfin status (10.11.11, Radeon VAAPI transcoding).</em></p>

### Caleb's edge node
<p align="center">
  <img src="Screenshots/Screenshot%202026-12-30%20162657.png" alt="Caleb edge node and the SKYNET + Caleb week plan" width="950"/>
</p>
<p align="center"><em>Caleb's last VPN address, disc transfers, and the shared week plan: VPN openings, events AI and transfer slots, taken from Caleb's authoritative <code>vpn-slots.conf</code>.</em></p>

### The result: JARVIS Media Library
<p align="center">
  <img src="Screenshots/Screenshot%202026-12-30%20162414.png" alt="Jellyfin home: Anime, Collections, Movies, Music, Music Videos; Continue Watching and Next Up" width="950"/>
</p>
<p align="center"><em>Jellyfin home: Anime, Collections, Movies, Music and Music Videos. The Originals S1 E13, which arrived on Dec 30 by the fully automatic path, is already in Continue Watching.</em></p>

---

## 2. What changed since November

| Area | November 4, 2026 | January 1, 2027 |
|---|---|---|
| HP DVD/CD drive | Quarantined after USB stalls | **Back in service** as the DVD + CD drive; health check shows 0 USB resets |
| Blu-ray drive | Installed, identity not proven | **In service** for Blu-ray + DVD, region 1, stable alias `/dev/jarvis-bluray` |
| Ripper | ARM 2.24 + MakeMKV | **SKYNET's own MakeMKV 2.0.0**; ARM is kept for audio CDs only and is offline when idle |
| TV encode | Only inside the media window | **Any time the CPU is under 70 °C**, on 2 cores |
| Duplicate discs | Re-ripped | **Disc guard** skips a disc unless something is missing or damaged |
| Eject | Automatic | **Held in the drive until the library copy is verified** |
| Labels | `SEASON_1_DISC_3` only | Also handles **number words** (`SEASON_ONE_DISC_THREE`) and **Part/Vol** (`S2_PT1_D1`) |
| Episode identity | Runtime + hand-typed disc map | **Episode doctor**: audio fingerprints identify each title and write the map |
| Proof | No accepted unattended run | **The Originals S1 Disc 3 went disc → Jellyfin unattended (Dec 30)** |

---

## 3. Status and acceptance

| Component | State | Evidence / qualification |
|---|---|---|
| Blu-ray drive (MATSHITA BD-MLT UJ260F) | ✅ **Proven** | Ripped The Originals S1 Disc 3 end to end (Dec 30) |
| HP DVD drive (HLDS GUD0N) | ✅ **In service** | Ripped Danny Phantom S2 Part 1 (Dec 30). The only errors logged came from one damaged disc. |
| Autostart + rip runner | ✅ **Proven** | 5-minute timer, one transient unit per drive |
| TV encoder | ✅ **Proven** | `completed/tv/The Originals S01D03` |
| Handoff worker v2 (PASS gate) | ✅ **Proven** | PASS at 06:54; E13–E15 imported with nothing overwritten |
| Disc guard + verified eject | ✅ **Live** | Skipped a duplicate Boondocks disc and held discs until verified |
| Label router v1.4 / guard v1.3 | ✅ **Installed** (Dec 31) | Part/Vol labels are TV; Part 2 Disc 1 gets map key 11 |
| Episode doctor v1.0 | 🟡 **Live** (Dec 31) | **First automatic repair done:** The Originals S1 Disc 3 plan held 1 wrong copy and finished *complete* (Dec 31, 22:25). Danny Phantom found no audio anchors and is under investigation. |
| Movie lane | 🟡 Working, needs title confirmation | A new movie waits for its title before encoding |
| Audio CDs (ARM / abcde) | 🟡 Tools present | Music destination not decided yet |
| Caleb intake + receipts | 🟡 Partial | 8 Hogan's Heroes discs received; 4 sources need a decision |
| Two-way Caleb exchange | 🟡 Partly live | Raw rips reach SKYNET (8 Hogan's Heroes discs received). The return path, **Server Sync v10.11.66.3**, is Active on Caleb's Jellyfin. No return copy has been recorded yet, and uploads still wait for the events AI (see §9). |
| HA alerts to the phone | ⚪ Planned | The dashboard works; phone notifications are not wired yet |
| Blank-disc writing | ⛔ Out of scope | Not part of the ingest path |

**Accepted positive path (Dec 30, 2026):** The Originals Season 1 Disc 3

```
04:27 disc detected (Blu-ray) → guard: RIP → MakeMKV 5 titles → 05:28 ROUTED to the TV encoder
      → encode → handoff: copy · SHA-256 · full decode · validation → 06:54 PASS
      → S01E13 06:14 · S01E14 06:27 · S01E15 06:39 in /mnt/media → guard: VERIFIED → safe to eject
```

---

## 4. End-to-end flow

```mermaid
flowchart TD
    INS["Disc inserted"] --> AUTO["jarvis-arm-autostart<br/>(every 5 min)"]
    AUTO --> GUARD{"Disc guard<br/>seen before?"}
    GUARD -->|"healthy in library"| SKIP["SKIP · disc held<br/>until verified"]
    GUARD -->|"new / missing / damaged"| LABEL{"Label router<br/>TV or movie?"}
    LABEL -->|"TV"| MKV["MakeMKV → tv-raw"]
    LABEL -->|"Movie"| DVDB["dvdbackup → Movies raw<br/>(title confirmation)"]
    MKV --> DOC["Episode doctor<br/>audio ID · disc map · holds"]
    DOC --> ENC["TV encoder<br/>CPU under 70 °C · 2 cores"]
    ENC --> HW["Handoff worker v2<br/>SHA-256 · decode · validate"]
    HW --> GATE{"PASS and no<br/>collision?"}
    GATE -->|"PASS"| LIB["/mnt/media → Jellyfin"]
    GATE -->|"BLOCK / REVIEW"| HOLD["Evidence kept<br/>held files restored"]
    LIB --> VER{"Guard: every episode<br/>verified?"}
    VER -->|"yes"| EJECT["Eject"]
    VER -->|"no"| STAY["Disc stays in the drive"]
```

**Design intent:** insert a disc and walk away. The disc comes back out only once its episodes are verified in Jellyfin.

---

## 5. Drives and routing

| Drive | Device | Role | Notes |
|---|---|---|---|
| **MATSHITA BD-MLT UJ260F** | `/dev/jarvis-bluray` → `/dev/sr0` | Blu-ray + DVD | Slim drive with no tray motor: the disc must click onto the hub. Region 1. |
| **HP HLDS DVDRW GUD0N** | `/dev/jarvis-dvd` → `/dev/sr1` | DVD + CD | Cannot close its tray remotely |

Both drives sit behind Initio INIC-1618L USB-SATA bridges at 480 Mb/s. `jarvis-drives check` reports USB speed, tray state, MakeMKV state, kernel read errors and a 64 MB read test. It counts real read and USB errors only; probes of an empty tray are ignored.

**Routing rules**
- **TV lane:** the label parses to show, season and disc. MakeMKV rips every title to `tv-raw/<LABEL>_<time>/`, and the router writes `route.json`.
- **Movie lane:** `dvdbackup` mirrors the disc to `local-dvd-raw/Movies/`, and the title is confirmed before encoding.
- **Audio CDs:** ARM container (`AUTO_EJECT false`), kept for CDs only.
- A disc that reads in a DVD player but not in either drive stays in **RERIP**. A player conceals read errors; a ripper cannot.

---

## 6. Safeguards

| Safeguard | What it guarantees |
|---|---|
| **Disc guard** (`jarvis-disc-guard.py`) | A disc is not ripped twice. It is re-ripped only if the earlier rip or encode failed, the handoff blocked, or an episode is missing or damaged. TV discs are matched by label; movies and CDs by fingerprint. A one-time pass is available (`jarvis-drives retry`). |
| **Hold until verified** | No automatic eject until the guard reports **VERIFIED**. A manual eject needs `jarvis-drives release <drive>` and a typed `YES`. |
| **Label reader** | Handles `SEASON_1_DISC_3`, `S1_D3`, number words (`SEASON_ONE_DISC_THREE`) and Part/Vol labels (`S2_PT1_D1`). Part *p* Disc *d* gets map key (p−1)×10+d, so Part 1 and Part 2 can't collide. |
| **Import only what's missing** | The worker imports only the episodes missing from the library, and only as one unbroken run. It never overwrites an existing file. |
| **Hold, never delete** | Bad library files are copied to `/mnt/appdata/jarvis-hold/library-damaged/<date>/`, SHA-256 checked, then removed from the library. Evidence JSON and `NOTE.txt` are kept beside them. |
| **Check mode first** | Every installer runs read-only checks first, keeps old files in `~/Jarvis/retired/<name>-<time>/`, and ships an `undo.sh`. |

---

## 7. Episode doctor: identifying episodes by audio

The goal is that **discs are identified and library episodes repaired without manual input.**

```mermaid
flowchart LR
    T["Disc titles"] --> FP["Audio fingerprint<br/>5.5 kHz · 32-bit hash per ~93 ms"]
    L["Library season"] --> FP
    FP --> A{"2+ titles match<br/>library episodes<br/>and agree?"}
    A -->|"no / conflict"| R["REVIEW<br/>nothing touched"]
    A -->|"yes"| MAP["Write the disc map<br/>(old map kept)"]
    MAP --> V["Check each slot the disc covers"]
    V -->|"matches"| K["KEEP"]
    V -->|"proven wrong"| H["HOLD<br/>copy + SHA-256"]
    V -->|"can't prove"| LV["LEAVE"]
    H --> W["Worker imports the<br/>disc's episodes (PASS gate)"]
    W -->|"blocked / failed / 4 days"| RS["RESTORE held files"]
```

- **Anchors:** a disc title whose audio matches a library episode. Two or more anchors that agree fix where the disc starts.
- **Proven wrong:** a file is held only if it is unreadable, has the audio of another episode, is an identical copy filed under a different number, is a double-length file in a single-episode slot, or is a 2-part file that the disc has as separate titles.
- **Refill:** when the disc was already imported, the encodes are re-offered as `"<Show> SxxDyy (refill <time>)"` (hard links, no extra space) so the worker imports just the repaired episodes.
- **Backlog:** the `jarvis-episode-doctor.timer` (every 10 min) also moves movie-lane rips of TV discs into the TV lane, and checks once any TV rip from the last 30 days.
- **Tested scenarios (sandbox):** a season with 4 duplicate slots, a duplicated episode, titles out of order (goes to review), a new season (steps aside), import completing, and a blocked import (all held files restored byte-identical).

---

## 8. Encode, validation and import

| Stage | Component | Rule |
|---|---|---|
| Encode | `jarvis_tv_raw_encoder.py` (`jarvis-tv-encode` user timer) | Runs only when the CPU is under 70 °C, on 2 cores. Title count must match the disc map. Writes `.encode_complete` or `.encode_failed`. |
| Copy + integrity | `jarvis_arm_handoff_worker.py` v2 | Stable source, SHA-256 of every copy |
| Technical check | full FFmpeg decode · ffprobe | Catches truncation and decode errors |
| AI review | local Ollama model | **Advisory only.** It can flag a problem but can never create a PASS. |
| Final move | PASS gate | Canonical `Show - SxxEyy.mkv`, collision check, no overwrite |
| Outcomes | PASS · BLOCK · REVIEW · RERIP · DUPLICATE | Anything but PASS keeps the evidence and stays out of the library |

Disc maps live in `~/Jarvis/config/arm_handoff_profiles.json`, keyed `show|season|disc`. They are written by the episode doctor, or by hand with `jarvis-drives map`.

---

## 9. Caleb's remote node

**SKYNET is the authority; Caleb's laptop is an edge node.** Caleb rips his own discs, SKYNET does all the processing, and Caleb gets a finished copy back to keep locally.

### How the two-way exchange is supposed to work

1. **Caleb sends raw rips.** He rips movies and TV discs on his laptop and queues the raw rip (`VIDEO_TS` / `BDMV`) for SKYNET.
2. **SKYNET processes them.** Each rip is received, checked, named, encoded and validated, then imported through the same PASS gate as a local disc.
3. **Caleb gets a copy back.** The validated result is returned to his Jellyfin through the **Server Sync** plugin and `caleb-edge-pull`.
4. **Caleb keeps it locally.** The copy lives on his media SSD in full quality, so playback is instant and never depends on the VPN, SKYNET, or transcoding.
5. **It all happens inside his VPN windows.** While a window is open, traffic flows **both ways at once**: Caleb can keep dumping new rips up to SKYNET while finished copies download to him.
6. **It doesn't depend on the events planner.** The events AI is just another user of the same windows, and disc traffic doesn't have to wait for it to finish.

```mermaid
sequenceDiagram
    autonumber
    participant C as Caleb's laptop<br/>(edge · Jellyfin + Server Sync)
    participant V as VPN window<br/>(Tue · Thu · Sat)
    participant S as SKYNET<br/>(validate · encode · PASS gate)
    participant L as SKYNET library<br/>/mnt/media → Jellyfin
    Note over C,S: window opens by itself (Caleb can also open it by hand)
    C->>S: upload raw rips (VIDEO_TS / BDMV), resumable
    S-->>C: receipt: received / checked
    S->>S: name · encode · full decode · validate
    S->>L: PASS-only import
    par while the window stays open
        C->>S: keep uploading new rips
    and
        L-->>C: Server Sync: finished copies download to Caleb's media SSD
    end
    Note over C: stored locally in full quality for instant playback
    Note over C,S: transfers stop cleanly at the end of the window and resume next time
```

### Windows (from Caleb's `vpn-slots.conf`, the authoritative copy)

| | Tue | Thu | Sat |
|---|---|---|---|
| VPN open | 00:55–06:25 | 00:55–05:05 · 07:40–09:45 | 00:55–04:00 |
| Disc transfer | 01:05–06:25 | 07:45–09:45 | 01:00–04:00 |
| Events AI (runs on SKYNET) | 01:00–05:00 | 01:00–05:00 | — |

### What is live and what is still to do

| Piece | State |
|---|---|
| VPN opens and closes by itself for the windows; a session Caleb opened by hand is never closed automatically | ✅ Live |
| Raw rips from Caleb received on SKYNET (8 Hogan's Heroes discs, 49.1 GB) | ✅ Live |
| Receipts back to Caleb (timer every 10 min) | ✅ Installed |
| **Server Sync** plugin v10.11.66.3 on Caleb's Jellyfin (repository `JPKribs/jellyfin-plugin-serversync`) | ✅ Active |
| `caleb-edge-pull`: downloads Server Sync's queue from SKYNET with resume, a 150 GB free-space reserve, one series at a time | 🟡 Installed; no return copy recorded yet |
| Upload and return **at the same time** within a window | ⚪ To do: the current slot script runs them one after another (events → uploads → return copies) |
| Disc traffic **not waiting on the events AI** | ⚪ To do: uploads currently wait for `caleb-local-events-overnight` to finish |

### Rules
- Caleb's laptop must not read SKYNET's `/dash`; the firewall blocks it on purpose.
- Caleb keeps his raw rip until SKYNET's receipt says it was received intact.
- Medical or personal data discs stay local on Caleb's laptop: never Jellyfin, never synced.
- Caleb's own Home Assistant has one consolidated **Caleb Command Center** dashboard (Overview · Media · Week) that shows these windows and transfers.

### Jellyfin plugins (checked Jan 1, 2027)

| Server | Plugins (all **Active**, built for 10.11) | Repositories |
|---|---|---|
| **SKYNET** (10.11.11) | Fanart · TMDb Box Sets · Intro Skipper | Jellyfin Stable · Intro Skipper |
| **Caleb** | Server Sync · Playback Reporting · Artwork · AniDB · Intro Skipper · Bookshelf · Fanart · Webhook | Jellyfin Stable · Server Sync · Intro Skipper |

---

## 10. Storage, schedules and resource policy

| Drive | Mount | Size / use (Dec 30) | Role |
|---|---|---|---|
| **Library** | `/mnt/media` (sdb3, NTFS) | 914 GB · 33.8 % used · 604 GB free | Jellyfin media only. Imports stop at the 85 % guard. |
| **Workspace** | `/mnt/appdata` (sda1, ext4) | 468 GB · 45 % used | Raw rips, encodes, holds, Caleb incoming |
| **SKYNET OS** | `/` | 466 GB · 50.6 % used | System |

- **Priorities:** HVAC comes first. The Monday media window moves so it never overlaps the Mon 03:00 HVAC review.
- **Raw retention:** raw rips are purged 7 days after a verified import. Sole originals, quarantine, holds and unknown transfers are never purged.
- **AI models:** the local Ollama models are outside every cleanup and are never pruned.
- **Timers:** autostart every 5 min (system) · TV encode (user) · episode doctor every 10 min (user) · Caleb receipts every 10 min.

---

## 11. Library repair log

| Show | Finding | Evidence | Status |
|---|---|---|---|
| The Boondocks S1 | E13 unreadable (54 MB, no duration) | ffprobe | Moved to hold Dec 30. Needs **S1 Disc 2** (map E08–E13 on file). |
| The Boondocks S3 | E08 and E10 missing | Library listing | **S3 Disc 2** fills them (map E06–E10 on file) |
| The Boondocks S1 Disc 3 | Duplicate disc | Guard: E14–E15 healthy | Skipped, verified, ejected |
| The Originals S1 | E13–E15 replaced from Disc 3 | Handoff PASS | ✅ Done (Dec 30) |
| The Originals S1 | E12 and E17 were the same video | Identical length to the ms + identical frames | ✅ The episode doctor's backlog pass on the Disc 3 rip held the wrong copy and re-imported from the disc (plan complete, Dec 31 22:25) |
| The Originals S1 Disc 4 | Unreadable in both drives (plays in a DVD player) | MakeMKV state 0 | Needs a replacement disc. E16 is missing. |
| Danny Phantom S2 | E03–E06 are **4 identical copies** of *Reign Storm* (E04–E05) | Same size to the byte, same frame MD5 | The disc rip moved to the TV lane, but the doctor found no audio anchors, so nothing was held. Under investigation. |

---

## 12. Operator commands

```bash
jarvis-drives                 # drive, last rip, encode and handoff state
jarvis-drives check           # read-only health of both drives
jarvis-drives discs           # discs the guard knows and what happens on re-insert
jarvis-drives map "Show" <season> <disc> <first> <last> <min> <max>   # hand-typed disc map
jarvis-drives retry <drive>   # one-time pass for a disc the guard would skip
jarvis-drives release <drive> # eject before verification (asks for YES)
jarvis-doctor status          # episode-doctor plans: held, waiting, complete, restored
jarvis-doctor audit           # read-only: duplicate / unreadable / odd-length episodes
jarvis-doctor restore <plan>  # put a plan's held files back (only into empty slots)
```

Protected commands that are updated but never removed: `skynet-check`, `node-status`, `jarvis-status`, `Firewall-status`, `skynet-fw`, `jarvis-purge`, `jarvis-media`.

---

## 13. Outstanding work

| Priority | Item | Done when |
|---|---|---|
| **A** | Episode doctor on Danny Phantom S2 (no audio anchors on the first pass) | Plan confident, E03–E06 replaced, guard VERIFIED |
| **A** | Stale dashboard alert "HP DVD drive is authorized while hardware recovery is paused" | Alert rule updated for the drive being back in service |
| **B** | Replacement Originals S1 Disc 4 · Boondocks S1 Disc 2 and S3 Disc 2 | E16, E13, E08 and E10 in the library |
| **B** | Caleb's 4 failed sources (Hogan's Heroes S3) | Decided and re-queued or retired |
| **B** | SKYNET's Jellyfin Plugins page shows "An error occurred while loading plugins" (plugins themselves are Active) | The page lists installed and catalog plugins |
| **B** | First Server Sync return copy to Caleb | One item queued on Caleb, pulled in a transfer slot, and playing in his Jellyfin |
| **B** | Two-way windows: uploads and return copies run in parallel and don't wait on the events AI | Both directions in one window, with a receipt for each |
| **C** | Phone alerts from HA (`jarvis_drive_alerts.yaml`) | Alert received on the phone |
| **C** | Music CD destination · Blu-ray movie lane | One CD and one Blu-ray movie imported |
| **D** | Labels with no season in them · discs that store 2 episodes as one title | Identified by audio without review |
| **D** | Tiered local AI review (Phi-4 escalation) | Late-January 2027 topic |

---

## 14. Evidence and design rules

| Date | Established | Not established |
|---|---|---|
| Oct 26, 2026 | HP watcher hardened; USB quarantine recovered the host | A reliable HP drive |
| Dec 27–29, 2026 | SKYNET MakeMKV ripper, TV encoder, region-1 Blu-ray, JARVIS Command dashboard | An end-to-end run |
| **Dec 30, 2026** | **The Originals S1 Disc 3 went disc → Jellyfin unattended.** Disc guard, hold-until-verified, label fix and drive health checks installed. | Movie lane and CD lane end to end |
| Dec 31, 2026 | Episode doctor v1.0, label router v1.4 and disc guard v1.3 installed with check-mode pass | The doctor's first live repair |

### Permanent design rules
1. **No validation PASS, no final library move.**
2. **Hold, never delete.** Anything removed from the library can be restored.
3. **The 1 TB library holds Jellyfin media only;** all working files live on the 512 GB drive.
4. **AI advises; deterministic checks decide.**
5. **Don't eject until verified; don't rip a disc twice unless something is broken.**
6. **Acquire in parallel, validate one job at a time.**
7. **Check mode first, dated retired folders, an undo for every change.**
8. **Document what was proven,** and keep designed, installed and accepted visibly separate.

**Operating experience:** *Insert a disc. JARVIS handles the rest and hands it back when it's in Jellyfin.*
