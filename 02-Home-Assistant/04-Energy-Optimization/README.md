# Layer 3 — Energy Optimization

Layer 3 turns the house into a time-controlled residential microgrid on Alabama
Power's **Rate RTA** (Residential Time Advantage) with the EV Night Charging
discount. It decides **when** energy is bought, stored, used and deferred.
It can never override Layer 0 (safety) or Layer 1 (dog baseline).

> **Status (Dec 17, 2026):** Batch 1 is live: time engine with holidays, the
> car charge guard, and demand monitoring. Load shaving goes live in January.
> The Powerwall manager and the solar car loop are built but switched off
> until the Powerwall 3 is commissioned and reporting live power.

**Priority order:** dog safety → human comfort → energy efficiency → grid cost → battery preservation

![Energy Command Center dashboard](./docs/Screenshot%202026-12-17%20190544.png)

![Energy Command Center dashboard](./docs/Screenshot%202026-12-17%20190611.png)

---

## Hardware

| Item | Detail |
|---|---|
| Solar | ~5.98 kW DC, east/west split (treated as 6 kW) |
| Battery | Tesla Powerwall 3, 13.5 kWh usable (installed; not yet commissioned) |
| EV | Tesla Model 3 ("Shadow"), Wall Connector at 32 A |
| Home load | ~12–13 kWh/day |
| Integration | Teslemetry (Powerwall + car), all IDs mapped in one adapter file |

---

## How it works

1. **The time engine sets the mode:** CHEAP, NORMAL or STRICT, holiday-aware.
2. **Policy sensors decide:** "car may charge", "dryer may run", "Powerwall reserve target".
3. **Automations follow the sensor**, verify the device obeyed, retry once, and alert if it didn't.
4. **Monitoring records what happened:** peak kWh, 15-minute demand by window, off-grid hours.
5. **Alabama Power's own meter data validates it** (daily usage vs Powerwall).

Every feature has its own on/off switch, so each batch rolls out on its own.

---

## Time engine (`power_time_windows.yaml`)

| Mode | When | Used for |
|---|---|---|
| **CHEAP** | 9:00 PM – 4:45 AM, every day | EV charging (night discount), deferred loads |
| **STRICT** | Winter (Nov–Mar) weekdays 5–9 AM · Summer (Jun–Sep) weekdays 1–7 PM | Peak: battery carries, big loads held |
| **NORMAL** | Everything else | Solar first, battery second |

- **4:45 AM buffer:** CHEAP ends 15 minutes before the night discount and the winter peak.
- **Shoulder months** (Apr, May, Oct) have no peak.
- **RTA holidays have no peak:** New Year's Day, Independence Day, Labor Day,
  Thanksgiving and Christmas. A holiday on Sunday moves to Monday. HVAC and
  appliances see this too, because the rule lives in the time engine itself.
- **Day-before heads-up:** HA sends a notice the evening before any holiday.

---

## Demand charge

Rate RTA bills **$1.50 per kW** of the month's highest **15-minute demand**, measured
**in any hour**, not just peak. Layer 3:

- tracks a rolling 15-minute average of grid import
- keeps the month's highest value **separately for CHEAP, NORMAL and STRICT**, so it
  shows which window is setting the bill
- writes each new monthly high to the Logbook with the time, window and what was running
- shows the running dollar estimate on the dashboard
- enforces an optional **grid cap** (8 kW default): car amps drop first, then the dryer pauses

---

## Powerwall governance (`l3_02`, staged)

HA keeps control of the Powerwall through three settings: operation mode
(always Self-Powered), backup reserve, and grid charging. First match wins:

| Situation | Reserve | Grid charging | Effect |
|---|---|---|---|
| **Storm** (manual storm mode, or Tesla's storm-active signal) | 100% | On | Battery held full for outages |
| **Fill day** | 100% | On | Battery reset to full at economy rates |
| **CHEAP** | Charge at 9 PM (snapshot) | Off | Battery idles; house runs on the cheapest grid power |
| **Otherwise** | 20% | Off | **Battery carries the house** |

- **Storm Watch** in the Tesla app is a feature *setting*, not a storm. HA only
  treats a storm as active from its own storm switch or Tesla's storm-active signal.
- **Peak guard:** grid charging stays off, so the Powerwall never buys peak power.
  Solar charging is always allowed.
- **No export:** "Allow export" stays at *Never*. Excess solar goes to the car.
- Settings changed in the Tesla app are put back within 15 minutes.

**Fill days:** New Year's Day, Labor Day, Thanksgiving, Christmas (Sunday → Monday).
All have no peak, so refilling the battery from the grid costs economy rates.

```mermaid
flowchart TD
    S(["Every change + every 15 min"]) --> ST{"Storm active?"}
    ST -->|yes| A["Reserve 100% · grid charging on"]
    ST -->|no| F{"Fill day?"}
    F -->|yes| A
    F -->|no| C{"CHEAP?"}
    C -->|yes| H["Reserve = 9 PM charge<br/>battery idles, grid carries"]
    C -->|no| B["Reserve 20%<br/>battery carries the house"]
```

---

## Tesla Model 3 (`l3_03`, live)

The Tesla app's **Scheduled Charging (9 PM at Home)** starts the night charge.
HA is the **guard**: it only acts while the car is at home, so public charging
is never touched.

| Situation | Home charging |
|---|---|
| **Emergency** (below 10%, until 30%) | Always allowed, even in peak or a storm |
| Storm active | Held |
| STRICT (peak) | Held, unless the solar loop is running it |
| CHEAP | Allowed |
| NORMAL | Only from solar |

- **Emergency latch:** stored, so a restart can't reset the 10 → 30% band. An
  unknown battery reading (car asleep) is never treated as 0%.
- **Verified:** every start/stop is checked and retried once. A start that should
  have happened is retried by HA 10 minutes after charging becomes allowed.
  Everything is re-checked every 15 minutes.

**Charge limit rules**

| When | Limit |
|---|---|
| Normal days | **80%** |
| Fill day, at home | **60%** for that day, back to 80% after |
| Solar is spilling (Powerwall 95–100%, car within 6% of its limit) | **+10%** once |
| Car leaves home | Back to 80% once. A limit raised by hand after that is kept |

---

## Solar car loop (`l3_04`, staged)

The car follows the Powerwall's charge, not a power calculation:

| Powerwall | Car |
|---|---|
| Below 85% | Off |
| 85% | 5 A |
| Each +1% | +5 A (at most 5 A per minute) |
| 91–100% | 32 A (Wall Connector max) |

- **Drain guard:** if the car pulls the Powerwall more than **2%** below its high
  point (or the house starts buying grid power), the car stops. It restarts once
  the Powerwall recovers, capped 5 A lower for the rest of the day. It resets at sunrise.
- Never interrupts the emergency charge.
- Releases at sunset, when the car is unplugged or full, or below 85%.

```mermaid
flowchart LR
    SUN["Solar"] --> HOME["House"]
    HOME --> PW["Powerwall fills first"]
    PW -->|"≥ 85%"| CAR["Car ramps +5 A per %"]
    CAR -->|"drains PW > 2%"| STOP["Car stops · restarts lower"]
```

---

## Monitoring and validation (`l3_06`)

| Measure | How |
|---|---|
| kWh bought in peak / off-peak | Daily and monthly meters switched by the time engine |
| 15-minute demand | Time-weighted rolling average of grid import |
| Monthly max demand | Overall + per window, kept through restarts |
| Off-grid hours today | Time with grid import below 50 W |
| Peak import alert | Buying > 0.5 kW for 10 min during STRICT |

**Utility vs Powerwall:** the Alabama Power importer on SKYNET writes daily usage
into HA long-term statistics. The dashboard plots it **side by side with the
Powerwall's daily grid import**, so drift between the meter and the gateway shows up.

```text
Powerwall → HA policy → devices
      ↓
Alabama Power meter → side-by-side check → tuning
```

---

## Dashboards

- **Energy** (YAML, `dashboards/l3_energy.yaml`): today's window strip, device board with progress bars, one-tap overrides.
- **Energy Command Center:** power-mode bar with a 24-hour strip, device activity
  coloured by the window it ran in, demand by window, Powerwall policy, car decision
  panel, and the Alabama Power vs Powerwall daily chart.

---

## Performance targets

| | Target |
|---|---|
| Daily off-grid | 15–17 h baseline |
| Summer | 22–24 h on good sun |
| Winter | Time-limited, reset by fill days |
| Battery only | ~26–28 h at 12 kWh/day |

---

## Code in this folder

| File | Role |
|---|---|
| `power_time_windows.yaml` | Time engine (CHEAP / NORMAL / STRICT + holidays) |
| `layer3/l3_00_adapter.yaml` | The only file naming Tesla / SmartThings / Kasa entities; verified control scripts |
| `layer3/l3_01_calendar.yaml` | Fill days, dryer window, today's window + countdown |
| `layer3/l3_02_powerwall_reserve.yaml` | Powerwall reserve manager |
| `layer3/l3_03_tesla_charge.yaml` | Car guard, emergency latch, limit rules |
| `layer3/l3_04_solar_loop.yaml` | Solar car ramp + drain guard |
| `layer3/l3_06_monitoring.yaml` | Peak kWh, demand by window, off-grid hours |
| `layer3/l3_07_dashboard.yaml` | Device status sensors for the dashboards |
| `custom_templates/l3_rta.jinja` | RTA calendar macros |
| `custom_templates/l3_ui.jinja` | Dashboard text helpers |
| `dashboards/l3_energy.yaml` | Energy dashboard |
| `layer3/README.md` | Install, batches, register findings |

---

## One-line summary

Layer 3 converts solar into time-controlled independence: it buys power only
when it's cheap, holds big loads out of peak, and checks itself against the
utility's own meter.
