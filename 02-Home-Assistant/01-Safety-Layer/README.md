# Layer 0 — Safety Protection System

The Safety Layer is the highest-priority system in the Home Assistant architecture. It protects the dog, the house and the plumbing, and nothing in any other layer can hold it back.

| | |
|---|---|
| **Status** | Rebuilt in the December 2026 hardening: shared burst engine and emergency cooling/heating cut over **Dec 9–10, 2026**, tuned through **Dec 19, 2026** |
| **Code** | [`l0_safety.yaml`](l0_safety.yaml) (heaters and dehumidifier) · [`l0_emergency.yaml`](l0_emergency.yaml) (emergency cooling and heating) · [`Water Leak -Set alert flag.yaml`](Water%20Leak%20-Set%20alert%20flag.yaml) |
| **Checkpoint** | January 1, 2027 |
| **Previous design** | Kept for reference in [`retired-2027-01-01/`](retired-2027-01-01/README.md) |

---

## Purpose

Prevent damage and unsafe conditions by enforcing rules that never negotiate. Layer 0 protects:

- the dog, who is home alone for much of the day
- critical infrastructure: the water heater and exposed pipes in the exterior laundry room
- the structure of the home, through early leak detection

---

## Core Principles

- **Always on, always first.** Layer 0 ignores energy cost, power mode, occupancy and schedules.
- **Local.** The heaters, plugs and sensors run over Kasa (LAN) and Z-Wave, so a cloud or internet outage doesn't stop them.
- **Bounded.** Every heater runs in bursts with a hard cap, and each plug has its own auto-off timer as a backstop, so a failure can't leave a heater on indefinitely.
- **Verified.** Every command is checked: did the plug change state, and is the heater actually drawing power?
- **Restart-safe.** Cycle state lives in helpers, not timers, so a restart or power cut never loses where a load is in its cycle.
- **Tested before live.** The whole layer can run in test mode, logging what it *would* do, before it touches a plug.

---

## What the December 2026 hardening changed

The original Layer 0 was three separate packages, each with its own timers and thresholds. The hardening audit found real gaps: a dog heater that could stay on if its sensor dropped out, a whole-home heater whose budget logic never ran, a freeze cycle that could stop for good in a multi-day freeze, and a dashboard "cool everything" button with no trigger and no way back to normal.

| Area | Before | After |
|---|---|---|
| **Structure** | Three packages (dog heater, laundry heater, WSP), each with its own timers and thresholds | **One shared burst engine** in `l0_safety.yaml`. Every load uses the same tested pattern, and every threshold lives in one `loads:` list |
| **Dog cooling** | A fan at 85 °F, which could never start itself (digital fan) | Fan scrapped. **Emergency cooling** runs every AC unit at 75 °F when the living area hits 91 °F |
| **Dog heating** | 2 h on / 1 h off with no maximum; a lost sensor could leave it on | 2 h bursts, **12 h cap per 24 h**, always off at the end of a burst; plug auto-off at 125 min |
| **Extreme cold** | Not implemented | **Emergency heating** runs every AC unit at 80 °F when the living area falls to 40 °F |
| **Laundry freeze protection** | 2 h on / 1 h rest, 8 h window, then a 10 h lockout; could stop for good during a long freeze | **2 h on / 2 h rest**, 6 h of heat in each 24 h window; a new window opens on its own if it is still cold |
| **WSP (whole-home assist heater)** | 2 h bursts; budget logic silently never ran (wrong entity ID) | **1 h bursts**, 6 h cap per 24 h; plug auto-off at 65 min |
| **Manual use** | Untracked | A hand turn-on becomes a bounded **1 h manual boost**, limited to 2 a day for the WSP |
| **After a power cut** | A plug could restore ON with no timer running | The engine **adopts** it as a burst and counts it against the cap |
| **Proof it worked** | None | Each command checked within 30 s, power draw checked after 1 min, alerts on failure, and a logbook entry for every action |
| **Testing** | Only by waiting for real cold | **Test mode**: runs on virtual plugs and logs what it would do |

---

## Layer 0 at a glance

```mermaid
flowchart TB
    subgraph IN["Sensors · Z-Wave"]
        CA["Living area Shelly H&T<br/>(middle of the home, over the dog area)"]
        LR["Laundry room Shelly H&T<br/>(temperature + humidity)"]
        LK["Leak sensor<br/>inside the wet wall"]
    end

    subgraph ENG["Shared burst engine · checks every minute"]
        WSP["WSP<br/>whole-home assist heater"]
        DOG["Dog heater"]
        LAU["Laundry freeze heater"]
        DEH["Laundry dehumidifier<br/>(staged)"]
    end

    subgraph EMG["Emergency cooling / heating"]
        EC["91 °F → all units cool at 75 °F"]
        EH["40 °F → all units heat at 80 °F"]
    end

    CA --> WSP
    CA --> DOG
    LR --> LAU
    LR --> DEH
    CA --> EC
    CA --> EH

    ENG --> SW["l0s_switch<br/>switch · verify state · verify watts"]
    SW --> PLUG["Kasa plugs<br/>own auto-off backstop"]
    EMG --> AC["All four Della heads"]
    LK --> FLAG["Leak flag"] --> AH["Apple Home<br/>critical alert"]

    SW --> LOG["Logbook + alerts"]
    EMG --> LOG
    LOG --> JAR["Jarvis weekly review"]
```

---

## Physical Sensor Layer

### Leak Detection — Wet Wall Placement

<p align="center">
  <img src="../Screenshots/IMG_1550.png" width="500"/>
</p>

A Z-Wave leak sensor sits **inside the wet wall beneath the bathtub**, so it catches a plumbing failure inside the wall, before water escapes and before it becomes visible damage.

### Temperature Sensors

<p align="center">
  <img src="../Screenshots/IMG_6423.jpeg" width="450"/>
  <img src="../Screenshots/IMG_7729.jpeg" width="450"/>
</p>

Shelly Wave H&T sensors are small Z-Wave sensors that report temperature and humidity. Two of them drive Layer 0:

- **Living area sensor:** the middle-of-home reading over the dog's area. It drives the WSP, the dog heater and both emergencies. It is the trusted anchor; the wall-mounted AC heads read several degrees high because warm air collects at the ceiling.
- **Laundry room sensor:** the exterior laundry room holds the water heater and most of the pipes. It drives freeze protection and the planned dehumidifier.

---

## The Shared Burst Engine

Every heater (and, once installed, the dehumidifier) runs the same pattern. The engine checks every load once a minute.

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Burst: past start threshold for start_delay<br/>(opens a 24 h window)
    Burst --> Rest: burst length reached
    Rest --> Burst: rest done and still needed
    Burst --> Idle: past stop threshold for stop_delay
    Rest --> Idle: past stop threshold for stop_delay
    Burst --> Capped: cap minutes used in this window
    Rest --> Capped: cap minutes used in this window
    Capped --> Idle: 24 h window expires
    Idle --> Burst: plug found ON (hand or power cut)<br/>adopted as a bounded burst
```

- **Bursts and rests:** the load runs for `burst_min`, then rests at least `rest_min`, then runs again only if it is still needed. It is always switched off at the end of a burst.
- **Window and cap:** the first burst opens a 24-hour window. Once `cap_min` minutes of running time are used, the load stays off until the window expires. If it is still cold then, a new window opens on its own, with no temperature crossing needed.
- **Start and stop delays:** a condition has to hold for several minutes before the engine acts, so one noisy reading can't switch a heater.
- **Sensor lost:** if the sensor reading is not a number, the engine starts nothing new. A running burst still ends on time.

### Loads

| Load | Sensor | Starts | Stops | Burst / rest | Cap per 24 h | Plug auto-off backstop |
|---|---|---|---|---|---|---|
| **WSP** (500 sq ft assist heater) | Living area | below 52 °F | above 62 °F | 1 h / 1 h | 6 h | 65 min |
| **Dog heater** | Living area | below 52 °F | above 59.5 °F | 2 h / 1 h | 12 h | 125 min |
| **Laundry freeze heater** | Laundry room | below 50.5 °F | above 60 °F | 2 h / 2 h | 6 h | 125 min |
| **Laundry dehumidifier** (staged, L0-24) | Laundry room humidity | above the set humidity | below the set humidity | 2 h / 1 h | 8 h | — |

The dehumidifier is already defined in the engine but disabled until its plug is installed; its humidity thresholds will be set then.

### Safeguards

| Safeguard | What it does | Why |
|---|---|---|
| **Plug auto-off backstop** (L0-38) | Each heater plug's own Kasa auto-off timer is held at its burst length + 5 min, and re-checked at every Home Assistant start | If Home Assistant hangs, loses the network or crashes mid-burst, the plug still turns itself off |
| **Command check** (L0-27) | After each command the plug must reach the new state within 30 s; when ON, the heater must draw at least 100 W after 1 min | Catches a plug that dropped off the network, a stuck relay, or a heater that tripped its own tip-over or overheat cutoff (plug on, 0 W) |
| **Event log** (L0-28) | Every burst start and stop, cap, window reset and failed command is written to the logbook; failures raise an alert | Shows what Layer 0 actually did, and gives the Jarvis review real evidence |
| **Manual control wins** | A plug switched off by hand mid-burst ends the burst, then rests before resuming | A person in the room can always stop a heater |
| **Manual boost** (Dec 19) | A hand turn-on is adopted as a full 1 h burst; the WSP boost ends early if the room reaches 70 °F | Lets someone warm the room on purpose without defeating the cap |
| **Daily boost limit** (Dec 19) | The WSP accepts 2 manual boosts a day; after that, a hand turn-on is switched straight back off and logged. Counters reset at midnight | Stops the heater being forced on over and over |
| **Power-cut adoption** | A Kasa plug restores its last state after an outage, before Home Assistant is back. The engine adopts any plug it finds ON as a bounded burst and counts it against the cap | A power blip can't leave a heater running with no timer |
| **Test mode** (L0-30) | `L0 Safety LIVE` off means the engine runs on virtual plugs and only logs what it would do | Every cycle, cap and reset can be proven without waiting for real cold |

---

## Emergency Cooling and Heating

The old dashboard button that put every unit in cool had no trigger, no target and no way back. It is now a real Layer 0 system in [`l0_emergency.yaml`](l0_emergency.yaml).

```mermaid
stateDiagram-v2
    [*] --> Normal
    Normal --> Cooling: living area ≥ 91 °F for 5 min<br/>or the dashboard button
    Normal --> Heating: living area ≤ 40 °F for 5 min<br/>or the dashboard button
    Cooling --> Normal: ≤ 82 °F for 10 min<br/>(after at least 15 min, 60 if started by hand)
    Heating --> Normal: ≥ 60 °F for 10 min<br/>(after at least 15 min, 60 if started by hand)
```

| | Emergency cooling (L0-25) | Emergency heating (L0-29) |
|---|---|---|
| **Starts** | Living area reaches **91 °F** | Living area falls to **40 °F** |
| **Action** | Every unit to **cool at 75 °F** | Every unit to **heat at 80 °F** |
| **Ends** | Back to **82 °F** | Back to **60 °F** |
| **Why this trip point** | Well above any normal summer reading, so it only fires if the AC has failed or been switched off | The dog heater already acts at 52 °F; 40 °F means that layer isn't keeping up |

- **Reduced mode:** when the house is away and power mode is STRICT (the expensive peak), only the living room and den run and the bedrooms stay off. The dog's area is still covered while the Powerwall isn't drained heating empty rooms.
- **No fighting:** during an emergency the comfort targets read 75 °F or 80 °F at the source, the mode authority reports cool or heat, and the away-off and den rules stand down. The rest of the system follows the emergency instead of undoing it.
- **Return to normal** (L0-32): each unit's mode and target are saved when the emergency starts and restored when it ends. Bedrooms go back off if the house is away.
- **Layer 0 heaters keep running** on their own bursts alongside emergency heating.

---

## Leak Detection

The leak sensor works as a simple, direct chain, and has proven reliable, so it was deliberately left as it is:

1. The wet-wall sensor goes from dry to wet.
2. Home Assistant turns on the leak flag and raises a notification.
3. The flag is exposed to Apple Home, which raises a **critical alarm**.
4. The flag is cleared by hand from the Home Assistant dashboard once the leak is dealt with.

---

## Layer 0 and the Power Windows

The home runs on Alabama Power's time-of-use rate, so Home Assistant splits every day into three power modes: **CHEAP** (21:00–04:45), **STRICT** (the peak: winter weekdays 05:00–09:00, summer weekdays 13:00–19:00) and **NORMAL** (everything else).

The big household loads that *can* wait are held back. The dryer and dishwasher stay held during STRICT and the **first half of the NORMAL stretch before CHEAP**, and open **halfway through it**:

| Day type | NORMAL stretch before CHEAP | Dryer and dishwasher open at |
|---|---|---|
| Winter peak weekday | 09:00 – 21:00 | **15:00** |
| Summer peak weekday | 19:00 – 21:00 | **20:00** |
| Other days | 04:45 – 21:00 | **12:52** |

Layer 0 is the opposite: **it never waits for a window.** A heater starts the moment the temperature calls for it, at 06:00 in the winter peak or at 15:00 on a summer afternoon.

```mermaid
flowchart LR
    NEED["Load wants to run"] --> L0{"Layer 0 load?"}
    L0 -->|"yes"| NOW["Runs now<br/>any power mode"]
    L0 -->|"no"| WIN{"Dryer / dishwasher<br/>window open?"}
    WIN -->|"STRICT or first half<br/>of NORMAL"| HOLD["Held<br/>(solar surplus or Run Now opens it)"]
    WIN -->|"second half of NORMAL<br/>or CHEAP"| RUN["Runs"]
```

**Why the halfway point works for appliances:**

- During STRICT and NORMAL the Powerwall is carrying the house. Holding the heavy loads through the first half of NORMAL keeps the battery from being drained by the dryer before the evening.
- Opening halfway through NORMAL, instead of waiting for CHEAP at 21:00, means laundry and dishes can still be done at a normal hour. The last stretch before CHEAP costs little more, and the Powerwall has the rest of the evening to cover it.
- Solar surplus, a nearly full Powerwall, or Run Now open the window early, and wet clothes are never left sitting for hours.

**Why Layer 0 can't work that way:**

- A heater that waits half a day for a cheaper window is a frozen pipe or a cold dog. The priority order is fixed: **dog safety > human comfort > energy efficiency > grid cost > battery preservation.**
- The cost is small and bounded anyway. Each heater has a hard cap per 24 hours, so the most Layer 0 can ever spend is known in advance.
- The only place Layer 0 looks at power mode is emergency **reduced mode**, and even then it only narrows *which rooms* are cooled or heated, never *whether* the dog's area is.

---

## How Layer 0 is verified

- **Test mode** proves each burst cycle, cap, window reset, emergency and manual override on virtual plugs before going live.
- **The logbook** records every action Layer 0 takes, and failed commands raise alerts.
- **The Jarvis weekly review** checks each heater's bursts and daily minutes against its cap. In week 2026-W51 it flagged a laundry-heater burst far longer than the plug's own auto-off allows, the kind of fault no single live reading shows. See [Jarvis HVAC Intelligence](../02-Comfort-and-HVAC/README.md#jarvis-hvac-intelligence-weekly-review).

---

## Device Dependencies

- Shelly Wave H&T sensors (Z-Wave)
- Z-Wave leak sensor
- Kasa EP25 smart plugs with energy monitoring (local LAN, firmware auto-update off, fixed addresses)
- Della mini-split heads (emergency cooling and heating)
- Apple Home (critical leak alert)

---

## Files in this folder

| File | What it is |
|---|---|
| [`l0_safety.yaml`](l0_safety.yaml) | Shared burst engine, loads list, verified plug switching, manual boost limits, plug auto-off enforcement |
| [`l0_emergency.yaml`](l0_emergency.yaml) | Emergency cooling and heating, reduced mode, return to normal |
| [`Water Leak -Set alert flag.yaml`](Water%20Leak%20-Set%20alert%20flag.yaml) | Leak sensor → leak flag → Apple Home alert |
| [`retired-2027-01-01/`](retired-2027-01-01/README.md) | The pre-hardening design: old README, dog fan, dog heater and laundry packages (retired from Home Assistant at the Dec 9, 2026 cutover) |

---

## Design Philosophy

This is not convenience automation. It is protection logic.

- Safety overrides efficiency, and protection overrides comfort.
- Every heater is bounded, every command is checked, and every action is logged.
- The system does not wait for problems, or for a cheaper rate. It prevents them.
