# Home Assistant — Core Automation System

Home Assistant is the **local automation brain** of the Dolomite house. It decides what runs, when it runs, and why, using safety rules, occupancy, electricity prices, and battery state.

It is responsible for:

- safety enforcement  
- HVAC orchestration  
- presence-aware control  
- appliance and load management  
- battery-governed energy logic  
- backend coordination with Apple Home  

This system is designed as a **layered residential automation platform**, not a collection of unrelated smart devices.

> **Documentation checkpoint:** December 22, 2026. See the [master README](../README.md) for the full system, network, SKYNET server, and cost analysis.

---

## Table of Contents

1. [How It Works](#how-it-works)
2. [Role in the Overall Architecture](#role-in-the-overall-architecture)
3. [Platform and Device Strategy](#platform-and-device-strategy)
4. [System Visibility](#system-visibility)
5. [Dashboards](#dashboards)
6. [Layered Control Model](#layered-control-model)
7. [Climate Control](#climate-control)
8. [Presence Model](#presence-model)
9. [Entry Validation: Alfred DB1 Z-Wave Lock](#entry-validation-alfred-db1-z-wave-smart-lock)
10. [Energy Control](#energy-control)
11. [Appliance and Load Control](#appliance-and-load-control)
12. [Design Pattern: Logic Lives in Sensors](#design-pattern-logic-lives-in-sensors)
13. [Validation, Monitoring and Backup](#validation-monitoring-and-backup)
14. [Current System State](#current-system-state)
15. [Remaining Work](#remaining-work)

**Subsystem deep dives**

- [Comfort and HVAC](./02-Comfort-and-HVAC/README.md)
- [Presence and Occupancy](./03-Presence-and-Occupancy/README.md)
- [Energy Optimization](./04-Energy-Optimization/README.md)
- [Appliance and Load Control](./05-Appliance-and-Load-Control/README.md)
- [Security and Alarm](./06-Security-and-Alarm/README.md)

---

## How It Works

Every decision in the house runs through the same chain:

1. **Sensors report state.** Z-Wave temperature, leak and door sensors, Eufy presence, Kasa power plugs, the Della mini-splits, and Tesla Powerwall and Model 3 telemetry.
2. **Safety is checked first.** If a freeze, leak, or dog-temperature limit is hit, Layer 0 or Layer 1 acts immediately and nothing else can override it.
3. **Presence grants permission.** Home, away, or uncertain decides which comfort zones are allowed to run. When uncertain, the system assumes someone is home.
4. **The time engine sets the mode.** CHEAP, STRICT, or NORMAL, taken directly from Alabama Power's RTA time-of-use plan.
5. **Template sensors decide.** "Powerwall may carry home," "Tesla may charge," "dishwasher may start." Each decision is one sensor.
6. **Automations act.** They follow the sensor: permission on → device on, permission off → device off.
7. **Apple Home and the dashboards show the result.** People see and control the human-relevant devices in Apple Home; the [Home Assistant dashboards](#dashboards) show the full picture and why each decision was made.

```mermaid
flowchart LR
    SENS["Sensors & telemetry<br/>Z-Wave · Eufy · Kasa ·<br/>Della HVAC · Tesla"] --> SAFE{"Layer 0/1<br/>safety limit hit?"}
    SAFE -->|yes| ACT0["Safety action<br/>(always wins)"]
    SAFE -->|no| PRES["Presence<br/>home / away / uncertain"]
    PRES --> TIME["Time engine<br/>CHEAP · STRICT · NORMAL"]
    TIME --> TPL["Template sensors<br/>permission decisions"]
    TPL --> AUTO["Automations<br/>follow the sensor"]
    AUTO --> DEV["Devices<br/>HVAC · EV · appliances ·<br/>Powerwall mode"]
    AUTO --> AH["Apple Home<br/>status + alerts"]
    ACT0 --> DEV
```

---

## Role in the Overall Architecture

The house follows a **front-end / back-end split**:

| | Apple Home: front end | Home Assistant: back end |
|---|---|---|
| Purpose | People | Physics and cost |
| Handles | Polished UI and remote access (HomePod / Apple TV hubs), Siri voice control, notifications, simple scenes | Local-first automation engine, energy and cost control, HVAC and presence policy, device orchestration, system-wide decisions |
| What it sees | Only allowlisted, human-relevant entities | Everything, including telemetry and internal helpers |

**Apple Home handles people. Home Assistant handles physics and cost.**

Failure behavior:

- If **Apple Home** is unavailable, automation continues.
- If **Home Assistant** is unavailable, manual control remains.
- If the **SKYNET server** is unavailable, Home Assistant keeps running. Only the server-hosted add-ons pause: the Eufy bridge, the Alabama Power usage import, and JARVIS reviews.

```mermaid
flowchart TB
    USERS["Family"] --> AH["Apple Home<br/>Siri · notifications · scenes"]
    AH <--> HK["HomeKit Bridge<br/>(allowlist)"]
    HK <--> HA["Home Assistant Green<br/>back-end logic"]

    subgraph LOCAL["Local radios & LAN"]
        ZW["Z-Wave mesh<br/>sensors · leak · doors · lock"]
        MT["Matter devices"]
        WIFI["Wi-Fi integrations<br/>Kasa · Tuya (Della HVAC)"]
    end

    subgraph CLOUDAPI["Vendor APIs"]
        TESLA["Tesla<br/>Powerwall 3 · Model 3"]
    end

    subgraph SKY["SKYNET server"]
        EUFY["eufy_ws bridge"]
        APS["Alabama Power<br/>usage importer"]
        JV["JARVIS<br/>weekly review (read-only)"]
    end

    ZW --> HA
    MT --> HA
    WIFI <--> HA
    TESLA <--> HA
    EUFY --> HA
    APS -->|"daily usage →<br/>long-term statistics"| HA
    HA -.->|"history API"| JV
```

---

## Platform and Device Strategy

The system runs on a **Home Assistant Green** connected over **wired RJ45 Ethernet** for stability. It moves onto the IoT VLAN when the FortiGate segmentation goes live (see [Firewall Protections](../04-Network-Infrastructure/Firewall-Security/README.md)). A locally attached **Z-Wave controller** provides low-power mesh communication for infrastructure devices.

### Preferred protocols

The system prefers **Z-Wave** and **Matter** wherever possible. Wi-Fi devices are used only where a device has no better option, such as power-monitoring plugs or the mini-split controllers.

| Protocol | Role | Why | Used for |
|---|---|---|---|
| **Z-Wave** | Infrastructure + sensors | Low-power mesh, strong residential reliability, much longer battery life, fully local (no cloud) | Temperature sensors, leak sensors, door sensors, locks, environmental monitoring |
| **Matter** | Ecosystem + user-facing devices | Cross-platform (Apple / Google / HA), simple onboarding, future-proof standard | User-facing devices that should work in more than one ecosystem |
| **Wi-Fi (local where possible)** | Power monitoring + HVAC | Only option for these devices | Kasa power-monitoring plugs, Tuya-based Della mini-split control |
| **Server bridge** | Cameras + utility data | Keeps heavy or cloud-facing work off the HA Green | Eufy (via `eufy_ws`), Alabama Power usage import |

**Strategy:** Z-Wave for infrastructure, Matter for ecosystem devices, and Wi-Fi only where nothing better exists.

---

## System Visibility

### Integrations Overview

<p align="center">
  <img src="./Screenshots/IMG_1519.png" width="700"/>
</p>

This view shows the full integration layer of the system, including:

- Tesla Powerwall + energy telemetry  
- Eufy security system  
- Kasa smart plugs with power monitoring  
- Tuya HVAC integration  
- HomeKit bridge  
- Z-Wave network  
- system-level services  

This demonstrates a **multi-vendor, locally orchestrated smart home environment**.

---

### Z-Wave Device Network

<p align="center">
  <img src="./Screenshots/IMG_1521.png" width="700"/>
</p>

This visualization shows the Z-Wave mesh network centered on the Home Assistant Green.

It represents:

- distributed sensor placement  
- mesh communication paths  
- low-power infrastructure device topology  

This network forms the backbone of:

- safety monitoring  
- environmental sensing  
- presence support  
- automation triggers  

---

## Dashboards

Home Assistant has three working dashboards. Each one is documented with its subsystem, and they link to each other, so any decision can be traced from the house-wide view down to the room, the appliance or the weekly review.

<p align="center">
  <img src="./Screenshots/Screenshot%202026-12-21%20195703.png" width="290" alt="HVAC Command Center"/>
  <img src="./04-Energy-Optimization/docs/Screenshot%202026-12-17%20190544.png" width="290" alt="Energy Command"/>
  <img src="./Screenshots/Screenshot%202026-12-21%20212015.png" width="290" alt="Jarvis HVAC Intelligence"/>
</p>

| Dashboard | Answers | Main views | Documented in |
| --- | --- | --- | --- |
| **HVAC Command Center** | Is every room comfortable, and is the HVAC behaving? | Zone cards, power mode, house state, 24 h room temperatures, comfort settings, 24-hour runtime, Layer 0 heater protection, system health | [Comfort and HVAC](./02-Comfort-and-HVAC/README.md#hvac-command-center) |
| **Jarvis HVAC Intelligence** (two tabs of the HVAC dashboard) | What went wrong this week, and did the review itself run properly? | Weekly verdict, rooms this week, findings, heater protection; run audit, temperature history, review pipeline | [Comfort and HVAC](./02-Comfort-and-HVAC/README.md#jarvis-hvac-intelligence-weekly-review) |
| **Energy Command** | When is power cheap, what ran when, and what is the battery and car doing? | Power mode bar, device activity by power window, peak / demand tiles, Powerwall policy, car charging, Layer 3 switches | [Energy Optimization](./04-Energy-Optimization/README.md) |
| **Apple Home + iPad kiosk** | What can the household see and control? | Rooms, scenes, Siri, alerts, shared kitchen terminal | [Apple Home](../01-Apple-Home/README.md) |

```mermaid
flowchart TB
    HA["Home Assistant<br/>sensors · policy · automations"]
    SKY["SKYNET · Jarvis<br/>weekly HVAC review"]
    HA --> HVAC["HVAC Command Center"]
    HA --> EN["Energy Command"]
    SKY -->|"read-only report"| JV["Jarvis HVAC Intelligence<br/>Overview · Agent Audit"]
    HA -.->|"history"| SKY
    HVAC <-->|"tabs"| JV
    HVAC <-->|"link: Go to the energy dashboard"| EN
    HA -->|"HomeKit Bridge"| AH["Apple Home<br/>iPad kiosk · iPhones · HomePod"]
```

**How they tie together:**

- **One power mode everywhere.** The CHEAP / NORMAL / STRICT state from the time engine appears on every dashboard, so the HVAC view and the energy view always agree on why something is or isn't running.
- **The same devices, two angles.** The AC heads appear as comfort on the HVAC Command Center and as load on Energy Command's "device activity by power window" chart.
- **Live vs weekly.** The HVAC Command Center shows now; Jarvis HVAC Intelligence shows the week, using the same zones and Layer 0 heaters, and never changes a setting.
- **Back end vs front end.** The dashboards show everything; Apple Home shows only what the household needs.

---

## Layered Control Model

The system is built as **layers of priority**. A lower layer always overrides a higher one.

**Priority order:** 1. Dog safety → 2. Human comfort → 3. Energy efficiency → 4. Cost optimization → 5. Battery preservation

```mermaid
flowchart TB
    L0["🛑 Layer 0 · Safety Protection<br/>freeze · leaks · extreme cold · power recovery<br/><b>always active, never negotiates</b>"]
    L1["🐶 Layer 1 · Dog Baseline<br/>49–86 °F hard limits · living room eco band ~64–78 °F"]
    L2["🛏 Layer 2 · Human Comfort<br/>bedrooms adaptive recovery · den activity-driven · away = off"]
    L25["🪟 Layer 2.5 · Passive Control (Blinds)<br/>planned: sun and shade before HVAC"]
    L3["⚡ Layer 3 · Energy Optimization<br/>time engine · Powerwall · Tesla · solar overflow · load coordination"]
    L0 --> L1 --> L2 --> L25 --> L3
    L3 -.->|"can never override"| L1
    L3 -.->|"can never override"| L0
```

### Layer 0 — Safety Protection

Always active. Never negotiates. Independent of presence, power mode, solar, and battery.

- **One shared burst engine** for the WSP, dog heater and laundry freeze heater: bounded bursts, a hard cap per 24 h, and each plug's own auto-off as a backstop
- **Emergency cooling and heating:** every unit cools at 75 °F if the living area reaches 91 °F, or heats at 80 °F if it falls to 40 °F, then hands back to normal
- **Verified commands:** every plug change is checked for state and power draw, logged, and alerted on failure
- **Leak detection:** Z-Wave leak sensor in the wet wall → Apple Home critical alarm
- **Power-failure recovery:** a plug that restores ON after an outage is adopted as a bounded burst

✔ Test: turn on Layer 0 test mode and confirm each cycle, cap and emergency in the logbook without switching a plug. See [Safety Layer](01-Safety-Layer/README.md).

### Layer 1 — Dog Baseline Protection

Keeps the dogs safe regardless of cost.

- Safe range **49–86 °F**, enforced at all times
- Living room is the baseline zone, held in an eco band of about **64–78 °F**
- Devices: living room mini-split, dog heater plug, dog fan
- **STRICT mode never overrides dog safety**

### Layer 2 — Human Comfort

Zones are conditioned only when presence grants permission.

- **Bedroom 1 and Bedroom 2:** adaptive recovery (reach the target by the time it is needed, not all day)
- **Den:** activity-driven (TV on/off), mirrors the living room mode
- **Away:** bedrooms and den off
- Last-state restore allowed

✔ Test: set Away and confirm the zones shut down; turn the TV on and off and confirm the den responds.

### Layer 2.5 — Passive Control (Blinds) · *planned*

Use sunlight and shade to cut HVAC and lighting demand before any load turns on.

| Condition | Blinds |
|---|---|
| Sleep window, 5 PM – 6 AM | Closed (hard override) |
| Winter STRICT window, daytime | Open for passive heat and daylight |
| Summer STRICT window, daytime | Closed to block heat gain |

The blind motors run on batteries, so the logic keeps movement to a minimum.

### Layer 3 — Energy Optimization

Holiday-aware time engine, Powerwall reserve management, the Tesla charge guard and solar car ramp, appliance load shaving, and demand-charge monitoring. See [Energy Control](#energy-control), [Energy Optimization](./04-Energy-Optimization/README.md) and [Appliance and Load Control](./05-Appliance-and-Load-Control/README.md).

---

## Climate Control

The HVAC is a **4-zone Della mini-split** system. It is designed to be safe, predictable, energy-aware, manually overridable, and resilient.

| Zone | Role | Behavior |
|---|---|---|
| Living room | Baseline zone | Always holds the dog-safe band; sets the house mode |
| Bedroom 1 | Comfort | Adaptive recovery when occupied |
| Bedroom 2 | Comfort | Adaptive recovery when occupied |
| Den | Activity | Runs with TV activity; mirrors the living room mode (heat/cool) |

**Energy rules for HVAC**

- Pre-condition **before** a STRICT (peak) window instead of during it.
- Avoid auxiliary / resistive heat; heat pumps only.
- Prefer daytime heating and cooling while solar is producing.
- During outages: 1–2 AC zones in summer, mini-splits only (no space heaters) in winter.

---

## Presence Model

**Presence grants permission, not temperature.** It decides which zones may run; the zone logic decides how.

Sources are merged in priority order, with an **occupancy latch** so a single dropped signal doesn't turn the house off:

1. **Eufy Security** (cameras and home/away mode)
2. **Apple Home** (household member location)
3. **Home Assistant arbitration** (combines the signals and applies the latch)

**Fail-open rule:** if uncertain → **assume occupied**. Comfort is never cut because of a sensor glitch.

```mermaid
flowchart LR
    E["Eufy Security<br/>(priority 1)"] --> ARB
    A["Apple Home<br/>(priority 2)"] --> ARB
    ARB{"HA arbitration<br/>+ occupancy latch"}
    ARB -->|confirmed away| AWAY["Away<br/>bedrooms + den OFF<br/>living room holds dog band"]
    ARB -->|home| HOME["Home<br/>comfort zones permitted"]
    ARB -->|uncertain| HOME
```

---

## Entry Validation: Alfred DB1 Z-Wave Smart Lock

The front door uses an **Alfred DB1 Z-Wave smart lock** as an **entry validation and audit layer**, not just a lock.

> Entry is validated, attributed, and logged, not just detected.

### Core capabilities

- **User-attributed entry (PIN-based):** each unlock identifies who entered, giving per-user accountability.
- **Real-time alerts (Apple Home):** immediate notification when the door is unlocked.
- **System-level logging (Home Assistant):** records *how* the door was unlocked (keypad, Apple Home action, or manual) as the source-of-truth audit trail.
- **Multi-layer fallback access:** physical key backup and emergency battery charge capability.

### Why Z-Wave for the lock

The lock is critical infrastructure, not convenience automation. Z-Wave gives reliable local communication with no cloud dependency, low power use for long battery life, and performance independent of Wi-Fi congestion.

### Why the lock is *not* used for presence

The lock confirms **who entered and how**; it does not decide occupancy. Presence comes from Eufy and Apple Home. This keeps each device in one clear role: critical systems prioritize reliability and auditability, and automation supports awareness, not just convenience.

The lock does not arm or disarm the alarm either; presence does. See [Security and Alarm](./06-Security-and-Alarm/README.md).

---

## Energy Control

The house runs as a **battery-governed residential microgrid** on Alabama Power's **Rate RTA (Residential Time Advantage)** with the **EV Night Charging Discount** stacked on top. Live status is on the [Energy Command](#dashboards) dashboard.

> **Rollout (Dec 2026):** the time engine, car charge guard and demand monitoring are live. The Powerwall manager and solar car loop are built but switched off until the Powerwall 3 is commissioned and reporting live power. Load shaving goes live in January.

### Time engine

| Mode | Hours | RTA price (base) | What Home Assistant does |
|---|---|---|---|
| **CHEAP** | 9 PM → **4:45 AM** | Economy 10.6092¢, minus 1.7155¢ EV discount (9 PM – 5 AM) | EV charges; battery idles; deferred loads allowed |
| **STRICT** | Winter weekdays 5–9 AM · Summer weekdays 1–7 PM | Winter peak 12.6092¢ · Summer peak **25.6092¢** | Battery carries the house; big loads held; home EV charging held |
| **NORMAL** | All other hours | Economy 10.6092¢ | Solar first, battery second |

- **4:45 AM buffer:** CHEAP ends 15 minutes before the discount ends and before the 5 AM winter peak starts, so nothing spills into the expensive window.
- **RTA holidays have no peak:** New Year's Day, Independence Day, Labor Day, Thanksgiving and Christmas (a Sunday holiday moves to Monday).
- Fuel (ECR), NDR and taxes are added to every kWh; the root README models these at about 3¢/kWh.

### Powerwall governance

Home Assistant manages the Powerwall's backup reserve. First match wins:

| Situation | Reserve | Effect |
|---|---|---|
| **Storm** (HA's storm switch or Tesla's storm-active signal) | 100% | Battery held full for outages |
| **Fill day** (New Year's Day, Labor Day, Thanksgiving, Christmas) | 100% | Battery reset to full at economy rates |
| **CHEAP** | Held at its 9 PM charge | Battery idles; the grid carries the house |
| Otherwise | 20% | Battery carries the house |

It never buys peak power and never exports. Tesla's **Storm Watch** is only a feature setting; HA treats a storm as active only from its own switch or Tesla's storm-active signal.

```mermaid
flowchart TD
    S(["Every change + every 15 min"]) --> ST{"Storm active?"}
    ST -->|yes| A["Reserve 100%<br/>battery held full"]
    ST -->|no| FD{"Fill day?"}
    FD -->|yes| B["Reserve 100%<br/>refill at economy rates"]
    FD -->|no| CH{"CHEAP?"}
    CH -->|yes| C["Reserve = 9 PM charge<br/>battery idles, grid carries"]
    CH -->|no| D["Reserve 20%<br/>battery carries the house"]
```

### Tesla Model 3 as the energy sink

The Tesla app starts charging at 9 PM; Home Assistant guards it at home.

- **Emergency:** below 10%, charging is always allowed until 30%, even in peak or a storm.
- **Charge limit:** 80% daily, 60% on fill days, and +10% when solar is spilling.
- **Peak:** home charging is held during STRICT.

### Solar behavior (no-export strategy)

1. Solar powers the house.
2. Excess fills the Powerwall.
3. From **85%** battery, the car ramps **+5 A per percent**, stopping if it drains the battery by more than 2%.

Exports pay only about 3¢/kWh, so sending solar into the car is worth far more than selling it back.

### Demand charge

The month's highest 15-minute demand is billed at **$1.50/kW**. Home Assistant tracks it overall and per power window.

Full detail: [Energy Optimization](./04-Energy-Optimization/README.md).

---

## Appliance and Load Control

Appliances are treated as **managed electrical loads**, not passive devices.

**Core rule: never stack major loads during expensive windows.** Major loads are EV charging, dryer, dishwasher, washer, oven/cooktop, water heater, and HVAC spikes.

This rule matters twice on RTA. Peak energy is expensive, and the plan also charges **$1.50 per kW of the month's highest 15-minute demand**. A dryer running alongside EV charging can add about $7.50 to that month's bill.

| Tier | Loads | Rule |
|---|---|---|
| **Tier 0 · Always on** | Fridge, network, cameras, one mini-split, dog safety | Never shed |
| **Tier 1 · Solar only** | Washer, dishwasher, cooking, extra HVAC zones | Run while solar is producing |
| **Tier 2 · Off during peak** | EV charging, dryer, space heaters | Blocked in STRICT windows |

Layer 3 load-shaving rules (built and deployed with the master switch off; live in January once Smart Control is on for both Samsung units):

- Washer held only during peak; dryer and dishwasher held until halfway through the NORMAL stretch before CHEAP
- Every pause/resume is verified and retried, with an alert if it fails
- Wet-clothes limits: washer within 3 h, dryer within 60 min
- One big load at a time outside CHEAP; Run Now overrides one cycle
- Grid cap on demand: car amps first, then the dryer
- Freeze-heater coordination with Layer 0
- Kasa power-monitoring plugs confirm what is actually drawing power

```mermaid
flowchart LR
    REQ["Load wants to start<br/>(dishwasher, dryer, EV…)"] --> SAFE{"Layer 0 load?"}
    SAFE -->|yes| RUN["Run now"]
    SAFE -->|no| WIN{"STRICT window?"}
    WIN -->|"yes + Tier 2"| WAIT["Wait for NORMAL / CHEAP"]
    WIN -->|no| STACK{"Another major<br/>load running?"}
    STACK -->|yes| QUEUE["Queue until it finishes"]
    STACK -->|no| RUN
```

**Goal:** no uncontrolled energy spikes and no peak stacking.

Full detail: [Appliance and Load Control](./05-Appliance-and-Load-Control/README.md).

---

## Design Pattern: Logic Lives in Sensors

Every policy decision is a **template sensor or helper**, and automations stay simple:

```text
binary_sensor: "Tesla may charge"            → automation: charger follows it
binary_sensor: "Powerwall may carry home"    → automation: battery mode follows it
sensor:        "Power mode" (CHEAP/STRICT/NORMAL) → everything reads it
```

Why:

- **One place per rule.** Changing a time window means editing one sensor, not ten automations.
- **Testable.** Each sensor can be forced or simulated (time shift, fake battery %, fill day) and its effect observed.
- **Visible.** Apple Home and the dashboard can show *why* something is or isn't running.
- **Reviewable.** JARVIS can compare each sensor's history against the documented rule.

---

## Validation, Monitoring and Backup

### Runbook tests

| System | Test |
|---|---|
| Layer 0 safety | Simulate a temperature below 50 °F → freeze response |
| Presence | Set Away → bedrooms and den shut down |
| HVAC | TV on/off → den responds; den mirrors living room mode |
| Time engine | Time shift → CHEAP / STRICT / NORMAL transitions, 4:45 AM cutoff |
| Powerwall policy | Simulate battery % and a fill day → carry-home logic |
| Tesla permission | Start charging → trigger dishwasher → pause → solar full → resume |
| Solar sink | Simulate full battery (10 min stable) → Tesla allowed |
| Load shedding | Trigger two major loads → second one blocked |
| Blinds (when installed) | Force STRICT → verify open/close by season |

### Weekly health check

- Sensors alive (no long `unavailable` stretches)
- Kasa plugs reporting power
- Shelly and Z-Wave battery levels
- Tesla telemetry current

### Monitoring dashboard

Power mode · Battery % · Solar production · Home load · AC zones · Tesla state, split across the [HVAC Command Center and Energy Command](#dashboards) dashboards.

### JARVIS weekly review

Jarvis on the SKYNET server reviews the house every week and publishes a report to the [Jarvis HVAC Intelligence](#dashboards) tabs. It compares three things:

```text
This repo (should happen) → HA-Home-Server repo (is configured) → HA history (actually happened)
```

The findings come from deterministic Python checks; a local model only writes the plain-language summary. Typical findings are a zone that ran unusually often or stayed out of its comfort band, a Layer 0 heater exceeding its cap, a helper that stopped recording history, or EV charging that needs checking against its allowed windows. **JARVIS is read-only:** it never changes HA configuration, automations, or Tesla/Powerwall settings. Every change is a staged proposal that I review. The current HVAC review, its schedule and its pipeline are documented in [Comfort and HVAC](./02-Comfort-and-HVAC/README.md#jarvis-hvac-intelligence-weekly-review).

Note: an entity that exists but returns no history isn't necessarily broken. Helpers, timers, and entities with no state changes often return nothing.

### Configuration backup

The Home Assistant configuration is version-controlled in Git and backed up to GitHub. Changes are committed, so any automation can be compared or rolled back.

---

## Current System State

The Home Assistant layer is part of a fully built, production-level smart home platform.

| System | Status |
|---|---|
| 4-zone mini-split HVAC | ✅ Complete |
| Layer 0 safety architecture | ✅ Complete |
| Layer 1 dog comfort | ✅ Complete |
| Layer 2 human comfort | ✅ Complete |
| Presence system hardening | ✅ Complete |
| Apple Home bridge integration | ✅ Complete |
| Alabama Power usage import | ✅ Complete (runs on SKYNET) |
| Power monitoring deployment | ✅ Complete |
| Load-shaving system | 🔄 Built; goes live in January |
| Security and alarm (presence-armed) | ✅ Complete |
| HVAC Command Center + Energy Command dashboards | ✅ Complete |
| Jarvis weekly HVAC review | ✅ Complete (read-only) |
| Network infrastructure (wired RJ45) | ✅ Complete |
| VLAN segmentation (FortiGate) | 🔄 Configuration built, rollout staged |
| Layer 3 energy optimization | 🔄 Batch 1 live; Powerwall manager and solar car loop wait on Powerwall commissioning |
| Layer 2.5 blinds | 📋 Planned (hardware not yet installed) |

---

## Remaining Work

The system is no longer in the build phase. It is focused on deployment timing, tuning, hardware additions, and refinement.

### Current priorities

1. Powerwall 3 commissioning, then switch on the Powerwall manager and solar car loop
2. Load shaving go-live in January (Smart Control on both Samsung units)
3. Act on the weekly Jarvis HVAC findings (Layer 0 heater caps, comfort-band gaps)
4. Smart blinds installation (Layer 2.5)
5. Energy tuning after rollout, using JARVIS reviews and real Alabama Power bills

---

## Operational Philosophy

- Automation assists, never traps.
- Safety overrides cost.
- Presence grants permission.
- Dogs override efficiency.
- Solar replaces grid, not discipline.
- Manual control always exists.

---

## Final System Identity

**A server-backed, locally controlled, battery-governed residential automation platform** with:

- layered safety architecture  
- presence-driven control  
- energy-aware orchestration on a real time-of-use tariff  
- hardened infrastructure  
- staged, reviewed deployment
