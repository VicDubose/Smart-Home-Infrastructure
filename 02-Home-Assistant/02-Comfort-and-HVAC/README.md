# Comfort and HVAC Control System

This folder documents the climate-control layer of the Home Assistant system.

It governs a **4-zone Della mini-split installation** using Home Assistant as the automation engine and **Tuya** as the backend integration layer.

The HVAC system is not treated as four unrelated wall units.

It is managed as a **coordinated multi-zone climate platform** with:

- baseline comfort control  
- adaptive recovery  
- occupancy-gated permission  
- live target enforcement  
- cross-zone mode compliance  

---

## Physical HVAC Platform

The home uses a **Della quad-zone mini-split heat pump system** sized for a small residential footprint.

### Installed System

- **Outdoor unit:** 35K BTU multi-zone condenser  
- **Indoor heads:** 4 total  
- **Head sizing:** 9K / 9K / 9K / 9K  
- **Efficiency rating:** **19 SEER2**  
- **Electrical service:** 208–230V  
- **Coverage class:** up to approximately **1600 sq ft**  

This system was selected for a home that is approximately **1300 sq ft**, which makes it a strong fit for:

- full-house zoned conditioning  
- improved room-by-room control  
- reduced runtime waste compared to oversized central cooling  
- better efficiency in partially occupied spaces  

### Why This System Was Chosen

This platform fit the goals of the house better than a traditional single-zone or central system because it provides:

- **true zone-level conditioning**  
- **heat pump efficiency**
- **high seasonal efficiency (19 SEER2)**  
- **room-by-room control without conditioning the entire house unnecessarily**  
- **smart integration support through Tuya / Wi-Fi connectivity**  

For a 1300 sq ft home, that matters.

Instead of pushing conditioned air across the entire house every time comfort is needed, the system can target only the spaces that actually require heating or cooling.
You get the feel of central air conditioning without the ductwork of a central system.

That reduces:

- unnecessary energy consumption  
- wasted runtime  
- comfort mismatch between rooms  
- over-conditioning of unused spaces  

---

## HVAC Command Center

The HVAC Command Center is the Home Assistant dashboard for whole-home comfort. It has three tabs: the live command center, **Overview + Questions** and **Agent Audit + Performance** (the last two are covered in [Jarvis HVAC Intelligence](#jarvis-hvac-intelligence-weekly-review)).

<p align="center">
  <img src="../Screenshots/Screenshot%202026-12-21%20195703.png" width="900" alt="HVAC Command Center"/>
</p>

| Area | What it shows |
| --- | --- |
| Header | Alabama Power mode with time left until the next window, house occupancy (Home / Away), and laundry-room / outside temperature for freeze protection |
| Summary tiles | Home average temperature, average target, and how many units are running |
| Zone cards | Living Room, Master Bedroom, Bedroom 2 and Den: current temperature, target, on/off state and Smart Recovery status; the den card shows TV activity and its idle-off timer |
| Power mode panel | Whether the current pricing window is changing HVAC policy |
| Room Temperatures (24h) | Every zone's temperature over the last day |
| Alabama Power Daily Usage | Daily kWh from the utility meter |

### Comfort settings and the 24-hour update

<p align="center">
  <img src="../Screenshots/Screenshot%202026-12-21%20211955.png" width="900" alt="Adaptive recovery settings and 24-hour HVAC update"/>
</p>

| Panel | What it shows |
| --- | --- |
| Adaptive Recovery Temperature Settings | Per-zone Day and Night targets for summer and shoulder months, the shared Winter Day / Winter Night targets (all zones, Nov–Mar), and weekday / weekend wake times |
| Last 24 hours | Actual operating time per zone and the combined runtime |
| Layer 0 Protection | Laundry-room and crawl-area temperatures, how many heaters are on, and each heater's state against its daily runtime cap |
| System Status | House, season, mode authority (including manual holds), emergency state, average target, active recoveries, and units running / available, with an overall health verdict |

---

## Installed Unit Examples

### Den Mini-Split

<p align="center">
  <img src="../Screenshots/IMG_8552.jpeg" width="700"/>
</p>

This image shows one of the installed Della indoor heads in the den.

The den is treated as an activity-driven zone rather than a full-time conditioned space, so this unit is used when the room is actively in use.

---

### Living Room Mini-Split

<p align="center">
  <img src="../Screenshots/IMG_7691.jpeg" width="700"/>
</p>

This image shows the living room indoor head.

The living room functions as the **baseline shared zone** and serves as the HVAC mode authority for the rest of the active zones.

---

## Zone Layout

- **Living Room / Common Area** → baseline shared zone  
- **Bedroom 1** → private sleeping zone  
- **Bedroom 2** → private sleeping zone  
- **Den** → activity-driven zone  

Each indoor head is exposed into Home Assistant through the **Tuya integration**.

### Integration View

<p align="center">
  <img src="../Screenshots/IMG_1557.png" width="450"/>
  <img src="../Screenshots/IMG_1511.png" width="450"/>
  <img src="../Screenshots/IMG_8578.png" width="150"/>
  <img src="../Screenshots/Screenshot 2026-04-02 055137.png" width="550"/>
</p>

This integration layer provides the control path between Home Assistant and the Della HVAC equipment.

Tuya is used as the backend device service, while Home Assistant retains control of the automation logic.

---

## Energy Efficiency Benefits

The efficiency value of this system comes from both the hardware and the automation strategy.

### Hardware Efficiency

The Della system provides:

- **19 SEER2 seasonal efficiency**
- **heat pump heating and cooling**
- **multi-zone distribution from a single outdoor system**
- **independent indoor heads for targeted runtime**

### Operational Efficiency

Home Assistant adds another layer of savings by deciding:

- which rooms are allowed to run  
- when recovery should begin  
- when a zone should remain off  
- how to prevent unnecessary overlap or mode conflicts  

This means the system saves energy in two ways:

1. **efficient HVAC hardware**
2. **smarter runtime control**

For this house, that is important because comfort demand is not uniform across all rooms.

The bedrooms, den, and living room all have different usage patterns, so the system is able to reduce waste by conditioning only the spaces that actually need it.

---

## Design Purpose

This folder exists to solve a real residential control problem:

- maintain comfort where needed  
- avoid conditioning unused rooms  
- keep all active zones in the correct operating mode  
- reduce unnecessary runtime  
- preserve predictable system behavior  

The result is a climate system that behaves like a coordinated control layer rather than a set of manually adjusted room units.

---

## Zone Roles

### Living Room — Baseline Zone and Mode Authority

The living room is the primary reference zone.

It serves two roles:

- baseline comfort for the main shared area  
- **mode authority** for the rest of the home  

When the living room is actively heating or cooling, other active zones are expected to match that mode.

This prevents conflicting behavior across heads and avoids problems caused by mixed heat/cool states.

---

### Bedrooms — Adaptive Recovery Zones

Bedroom 1 and Bedroom 2 are treated as **predictive comfort zones**.

They do not simply hold a fixed temperature all day.

Instead, they use:

- day vs night target temperatures  
- ramped transitions between day and night targets  
- learned heating and cooling rates  
- estimated minutes needed to reach target temperature  

This allows the system to begin conditioning **before comfort is needed**, rather than reacting after the room is already out of range.

The bedroom recovery system is also gated by stable occupancy state, so it does not continue conditioning when the house is away.

---

### Den — Activity-Driven Zone

The den is not scheduled like a bedroom and not treated like a baseline space.

It is activity-driven.

The zone turns on when the TV is intentionally started and remains active while the room is in use.

When activity ends:

- an idle timer begins  
- the zone remains on briefly in case activity resumes  
- the unit shuts down if the room stays inactive  

While active, the den follows the living room HVAC mode through the mode compliance watchdog (`hvac_mode_compliance_watchdog.yaml`), so it stays aligned with the rest of the system.

---

## Control hierarchy

```mermaid
flowchart TB
    SAFE["Layer 0 Safety<br/>overrides everything"] --> OCC
    OCC{"House occupied (stable)?"}
    OCC -->|"away"| OFF["Bedrooms + den forced off<br/>living room keeps baseline"]
    OCC -->|"home"| ZONES
    subgraph ZONES ["Zones"]
        LR["Living room<br/>baseline + mode authority"]
        B1["Bedroom 1<br/>adaptive recovery"]
        B2["Bedroom 2<br/>adaptive recovery"]
        DEN["Den<br/>TV-activity driven"]
    end
    LR -->|"mode watchdog: heat / cool"| B1 & B2 & DEN
    ZONES --> ENF["Live target enforcement<br/>corrects meaningful drift only"]
    ENF --> TUYA["Tuya integration"] --> DELLA["Della mini-split heads"]
    MAN["Manual OFF"] -.->|"always respected"| ZONES
```

---

## Occupancy Gating

HVAC runtime is not granted by temperature alone.

It is granted by **permission**.

That permission is supplied by the stable occupancy model defined elsewhere in the system.

This folder consumes:

- `binary_sensor.house_occupied_stable`

Behavior:

- when the house goes away, bedrooms and den are forced off  
- when the house returns, bedroom logic is allowed to resume  
- the living room is not blindly forced off by away logic because it functions as the baseline zone  

This makes occupancy a control boundary rather than a suggestion.

---

## Adaptive Recovery Logic

The bedroom and living room SmartRec logic uses predictive recovery rather than simple thermostatic hold behavior.

### Inputs Used

- current room temperature  
- current target temperature  
- time until next aim point  
- learned heat/cool rate  
- seasonal helper state  

### What It Does

For each zone, Home Assistant estimates:

- temperature delta from target  
- minutes needed to recover  
- when the zone should begin conditioning  

Once the estimated time needed becomes greater than or equal to the time remaining until the next target window, recovery begins.

### Learned Rate Model

Each zone tracks separate learned rates for:

- cooling  
- heating  

When a recovery cycle completes successfully, the observed performance is blended back into the stored rate.

This allows the system to gradually tune itself to the real behavior of each room.

---

## Day / Night Target Structure

The comfort layer uses **ramped target transitions** rather than abrupt temperature jumps.

### Shared Pattern

- **17:00–21:00** → ramp Day to Night  
- **05:00–09:00** → ramp Night to Day  

This avoids sudden target shifts and gives the system time to move rooms gradually toward the next comfort band.

### Seasonal Targets

Targets are set on the dashboard (see [Comfort settings](#comfort-settings-and-the-24-hour-update)):

| Season | Targets |
| --- | --- |
| **Winter (Nov–Mar)** | One shared set for every zone: Winter Day and Winter Night |
| **Summer and shoulder** | Each zone has its own Day and Night target |

Settings shown on Dec 21, 2026:

| Zone | Day (summer/shoulder) | Night (summer/shoulder) |
| --- | --- | --- |
| Living Room | 72°F | 66°F |
| Master Bedroom | 72°F | 64°F |
| Bedroom 2 | 72°F | 66°F |
| **All zones, winter** | **76°F** | **70°F** |

---

## Live Target Enforcement

Once a zone is active, Home Assistant continues to enforce the intended target temperature through a live correction loop.

### Behavior

- runs periodically  
- checks current setpoint vs desired target  
- only corrects when drift is meaningful  
- avoids unnecessary command spam  

If a unit exposes low/high target fields, both values are updated.

If it exposes only a single target value, that value is maintained directly.

This keeps active zones synchronized with the automation model even if the climate entity drifts.

---

## Mode Compliance Watchdog

A separate watchdog enforces mode consistency across active zones.

### Authority

- **Living Room** = mode authority  

### Mirrors

- Bedroom 1  
- Bedroom 2  
- Den  

### Behavior

- when living room changes to `heat` or `cool`, active zones are updated  
- if a zone turns on later, it is brought into compliance  
- a periodic sweep acts as a safety net for edge cases  

This keeps the active HVAC system behaving as a single coordinated platform.

---

## Master Behavior Rules

The HVAC master layer defines the high-level rules that all HVAC automations must respect.

### Implemented Rules

- bedrooms turn off on away  
- den turns off on away  
- living room is not forced off by away logic  
- recovery flags are cleared when units are manually turned off  
- SmartRec does not fight an explicit OFF state  

Manual control is preserved.

---

## Den Activity Logic

The den logic is intentionally simple and deterministic.

### Trigger Path

1. TV wake request  
2. TV comes online  
3. Den AC turns on  
4. Idle timer is canceled while TV remains active  
5. When TV goes off, idle timer begins  
6. If inactivity continues, den AC turns off  

This creates a room-specific climate policy tied directly to actual room use.

---

## Integration and Control Philosophy

The Della mini-split hardware is cloud-backed through Tuya, but the decision-making is local to Home Assistant.

That split matters.

### Tuya Provides

- device connectivity  
- HVAC entity exposure  
- command path to the units  

### Home Assistant Provides

- zoning policy  
- occupancy gating  
- predictive recovery  
- mode arbitration  
- temperature enforcement  
- whole-home HVAC behavior  

The climate system therefore remains **automation-driven**, not app-driven.

---

## Climate Entities

- `climate.air_conditioner` → Bedroom 2  
- `climate.air_conditioner_2` → Living Room  
- `climate.air_conditioner_3` → Bedroom 1 (Master Bedroom)  
- `climate.air_conditioner_4` → Den  

---
### Environmental Sensor Layer

Each HVAC zone is paired with a dedicated **Shelly Wave H&T temperature sensor** rather than relying only on the mini-split’s onboard reading.

These Shelly sensors act as the true room-level thermal reference for automation and recovery logic.

### Sensor-to-Zone Mapping

- **Living Room / Common Area** → Shelly Wave H&T sensor  
- **Bedroom 1** → Shelly Wave H&T sensor  
- **Bedroom 2** → Shelly Wave H&T sensor  
- **Laundry / utility freeze space** → separate Shelly Wave H&T safety sensor  

This matters because wall-mounted mini-split heads do not always represent the actual lived-in temperature of the room.

Using independent Shelly sensors improves:

- target accuracy  
- adaptive recovery timing  
- zone-specific decision making  
- consistency between comfort logic and real room conditions

---
## What This Folder Contains

Every YAML file here is a Home Assistant **package**: it holds its own helpers, template sensors and automations, and is loaded with `packages: !include_dir_named packages`. The files are kept in sync with the live configuration (last synced December 2026).

### Core comfort logic

| File | What it does |
|---|---|
| `smartrec_globals.yaml` | Shared SmartRec helpers: the day/night windows and the 17:00–21:00 and 05:00–09:00 ramps. |
| `smartrec_zone_living_room.yaml` | Living Room adaptive recovery, learned heat/cool rates, the outside-temperature proxy, and the **mode authority** (with a dwell timer and a manual-override hold). |
| `smartrec_zone_bedrooms.yaml` | Adaptive recovery for Bedroom 1 (Master) and Bedroom 2: ramped targets and learned rates. |
| `smartrec_live_target_enforcement_all.yaml` | The single writer of head setpoints. It keeps each active unit on its target and, in heat mode, adds the room-compensation offset (capped at 80°F). |
| `hvac_mode_compliance_watchdog.yaml` | Keeps the bedrooms and den in the same heat/cool mode as the living room. |
| `hvac_room_compensation.yaml` | Room-sensor compensation (heat only). See below. |

### Occupancy and room rules

| File | What it does |
|---|---|
| `hvac_master_behavior.yaml` | Bedrooms off when the house goes away; SmartRec stands down when a unit is turned off by hand. |
| `bedrooms_auto_on_when_home.yaml` | Turns the bedrooms back on at their ramped target when the house returns, in the living room's mode. |
| `den_simple_logic.yaml` | Den runs with the TV, has an idle timer, and turns off when the house goes away. |
| `living_room_autostart_when_cheap.yaml` | The living room may turn itself back on when power is in the CHEAP window (see 04-Energy-Optimization). |

### Equipment support

| File | What it does |
|---|---|
| `hvac_bed1_pump_heat_lockout.yaml` | Each condensate pump follows the head it drains: on while cooling or drying, off after 5 minutes of heat. |
| `den_plug_pump_xmas.yaml` | The den's pump plug: condensate pump from January to October, Christmas lights in November and December. |

### Monitoring

| File | What it does |
|---|---|
| `hvac_runtime_24h.yaml` | "Running" sensor per zone, units online, and rolling 24-hour runtime. |
| `hvac_runtime.yaml` | Readable "runtime today" sensors per zone and a whole-house total. |
| `hvac_command_center.yaml` | Dashboard helpers such as the whole-house average temperature. |
| `jarvis_hvac_intelligence.yaml` | Read-only status from the Jarvis weekly HVAC review server. |

**Emergency override:** during a freeze or heat emergency (`binary_sensor.l0_emergency_active`), the Safety Layer decides which units run (see `01-Safety-Layer`). The away-off rules, den logic, live target enforcement and room compensation stand down while an emergency is active.

---

## Room-Sensor Compensation (Heat)

The Della heads regulate on their own sensor near the ceiling. In winter that sensor reads **5–8°F warmer than the room**, and up to about 13°F at night. The head believes it has reached target and throttles down while the room stays cold.

Compensation corrects for this using the Shelly room sensors:

- It checks each zone every 20 minutes.
- It **only starts** when the room is **more than 3°F below** its target. It then raises the head setpoint by 1°F per step while the room is still more than 1°F below, and steps back down once the room is more than 1°F above.
- It never adds more than **+6°F**, and the head setpoint never goes above **80°F**.
- It resets to 0 when the unit is not heating, when SmartRec is disabled for the zone, or during an emergency.
- **The comfort targets themselves never change.** Only the number sent to the head does, so the dashboards show the real target.
- The den has no room sensor, so it is not compensated.

---

## Runtime Tracking

The Della heads are connected through **Tuya cloud**, which does not report whether a unit is actively heating or cooling (`hvac_action`). The "running" sensors therefore use `hvac_action` when it is available and otherwise count a unit as running while it is on in an operating mode. When the units move to local Tuya, the real action is used automatically with no code change.

Runtime feeds the dashboard and the weekly Jarvis HVAC review.

---

## Jarvis HVAC Intelligence (Weekly Review)

Every Monday at 03:00, Jarvis on the SKYNET server reviews the past week of HVAC behavior and publishes a report. Home Assistant shows it on the dashboard's last two tabs through `jarvis_hvac_intelligence.yaml`, **read-only**: the review never changes a setting.

**Python finds the problems; AI only words them.** Every finding comes from deterministic checks against measured data. A local model writes the plain-language summary, and if no model passes, the report ships in plain wording instead.

```mermaid
flowchart LR
    A["Live snapshot"] --> B["Comfort"] --> C["Recovery"] --> D["Protection<br/>(Layer 0)"] --> E["Config review"] --> F["Logic review"] --> G["AI summary<br/>wording only"] --> H["Published<br/>weekly report"]
    H --> HA["Home Assistant dashboard<br/>read-only"]
    H --> GH["Jarvis archive<br/>weekly_updates"]
```

### Overview + Questions

<p align="center">
  <img src="../Screenshots/Screenshot%202026-12-21%20212015.png" width="900" alt="Jarvis HVAC Intelligence overview"/>
</p>

| Panel | What it shows |
| --- | --- |
| Verdict | One-line health for the week, with counts of urgent, warning and info findings |
| Written by / Next review | Which local model wrote the summary, and when the next run is scheduled |
| Rooms this week | For each zone: average vs target, share of time within 2°F of target while running, hours run, smart recoveries reached, and room-compensation time |
| Needs a look | Findings from the deterministic checks, most urgent first |
| Heater protection (Layer 0) | Hours on and longest run for each heater, and any day over its cap |

The review earns its place by catching what the live system can't see in a single moment. For example, week 2026-W51 flagged a laundry-room heater that ran far longer in one burst than its plug's own auto-off should allow, meaning that backstop needs checking.

### Agent Audit + Performance

<p align="center">
  <img src="../Screenshots/Screenshot%202026-12-21%20212033.png" width="900" alt="Jarvis HVAC Intelligence agent audit"/>
</p>

| Panel | What it shows |
| --- | --- |
| Last run / Run time | The outcome and duration of the latest review |
| Checks | How many Python collectors completed |
| Models used | Which local model ran and how many calls it made |
| Zone Temperature History | Measured Shelly readings over 24 hours, 7 days or 30 days, with no synthetic samples (the den's unit reading is marked unverified) |
| Review Pipeline | Each stage of the run, its status and how long it took |

---

## Design Summary

This is not a generic thermostat setup.

It is a **multi-zone residential HVAC orchestration layer** built on top of a high-efficiency 4-zone Della mini-split heat pump system sized appropriately for a 1300 sq ft home.

The system is designed to be:

- predictive  
- occupancy-aware  
- manually overridable  
- mode-consistent  
- energy-conscious  
- operationally stable  

The result is a comfort system that actively manages when and how conditioning is allowed, rather than simply reacting after discomfort already exists.

---

## 🌤️ Shoulder Season Control Logic (Alabama Climate Model)

The HVAC system includes a dedicated control strategy for **shoulder months** (spring and fall), where outdoor conditions fluctuate between heating and cooling requirements within the same day.

This is particularly important in **Alabama**, where:

* mornings can require **heating**
* afternoons can require **cooling**
* daily temperature swings of **20–30°F** are common
* humidity adds additional comfort complexity

Traditional thermostats handle this poorly by either:

* locking into a single mode (heat or cool), or
* requiring manual switching

This system avoids that limitation through **dynamic mode selection**.

---

### 🌡️ Mode Decision Model

During shoulder months, the system does not rely on fixed seasonal states.

Instead, it determines HVAC mode using a combination of:

* indoor temperature (current comfort state)
* target temperature (desired state)
* an **outside temperature proxy**
* a deadband to prevent rapid switching

As implemented in the control logic , the system evaluates:

```text
If outside proxy < ~65°F → favor heating  
If outside proxy > ~72°F → favor cooling  
Otherwise → decide based on indoor delta to target
```

---

### 🌡️ Outside Temperature Proxy

Rather than relying on an external weather API, the system uses a **local sensor proxy** to approximate outdoor conditions.

This provides:

* faster response to real conditions
* independence from cloud services
* behavior aligned with the actual thermal environment of the home

The proxy acts as a **season override layer** during shoulder months.

---

### 🔁 Deadband Protection

To prevent rapid oscillation between heating and cooling, a **deadband threshold (~±0.8°F)** is applied.

Behavior:

* small temperature deviations → no mode change
* meaningful drift → system commits to heat or cool

This ensures:

* stable system behavior
* reduced equipment wear
* no “mode flapping” during borderline conditions

---

### 🧠 Mid-Cycle Authority Correction

If environmental conditions shift during operation:

* the system can **correct HVAC mode mid-cycle**
* zones already running will be updated to match the new mode authority

This is enforced through the **mode compliance watchdog layer** , ensuring:

* all active zones remain synchronized
* no mixed heating/cooling states occur

---

### 🎯 Why This Matters

Shoulder months are where most residential HVAC systems lose efficiency.

This design:

* eliminates manual mode switching
* adapts to real-time environmental changes
* maintains comfort without over-conditioning
* reduces unnecessary runtime

---

### ⚡ Summary

```text
During shoulder seasons, HVAC mode is dynamically selected using indoor conditions and a local outdoor proxy, allowing the system to transition between heating and cooling within the same day without manual intervention.
```
