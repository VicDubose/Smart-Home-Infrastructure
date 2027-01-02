# Appliance and Load Control (Layer 3 load shaving)

Big appliances are managed loads. The goal is more availability for the household
while keeping most of the savings. The cheap window falls at awkward hours, so the
rules hold loads only where it matters.

> **Status (Dec 17, 2026):** built and deployed with the master switch off.
> Goes live in January once Smart Control is on for both Samsung units.

---

## Devices

| Appliance | Control path |
|---|---|
| Washer | Samsung, SmartThings: remote pause/resume (needs Smart Control on) |
| Dryer | Samsung, SmartThings: remote pause/resume (needs Smart Control on) |
| Dishwasher | Kasa smart plug: power gate + watt reading |
| Den plug | Kasa smart plug: AC condensate pump / Christmas lights (seasonal) |

---

## When each appliance may start

| Appliance | Held during | Opens at |
|---|---|---|
| **Washer** | STRICT (peak) only | End of peak |
| **Dryer** | STRICT + first half of NORMAL before CHEAP | 3:00 PM winter peak days · 8:00 PM summer peak days · 12:52 PM other days |
| **Dishwasher** | Same as dryer | Same as dryer |

All three stay open through CHEAP until 4:45 AM.

**Solar unlock** (opens early, even in peak, once live Powerwall data exists):
- Washer and dishwasher: solar > 1 kW **and** Powerwall ≥ 85% or charging ≥ 1 kW
- Dryer: solar > 1 kW **and** Powerwall ≥ 95%

---

## How a hold works

1. A washer or dryer **starts outside its window**. After a 15-second grace period, HA pauses it.
2. Every command is **checked**. If the machine didn't pause or resume, HA retries once,
   then sends an urgent alert (Apple Home + HA).
3. It **resumes on its own** when its window opens, or sooner when solar unlocks it.
4. **Wet clothes come first:** a held washer runs within **3 hours** and a held dryer
   within **60 minutes**, whatever the price.
5. **Run Now** (one tap per appliance) overrides for one cycle and clears itself at the end.

**Never interrupted:** a running washer or dishwasher always finishes.
The dryer is the only exception: during peak it can be paused **once per cycle**,
and only while buying grid power or with the Powerwall below 80%.

**Dishwasher:** the Kasa plug lets the last load finish (with a 5-minute "really done"
check so pauses between wash phases don't count), then cuts power until the window
opens. Tap **"Loaded / Ready"** to get a "press Start" notice when it opens.

---

## No stacking

Outside CHEAP, **one big load at a time**. A second start waits until the first
finishes. Held loads resume one at a time, dryer first (wet clothes).

On the RTA demand charge ($1.50/kW of the month's highest 15 minutes), stacking costs
money in every window, not just peak. The **grid cap** backs this up: car amps drop
first, then the dryer pauses.

```mermaid
flowchart LR
    START["Appliance starts"] --> OK{"Window open<br/>or solar unlock<br/>or Run Now?"}
    OK -->|no| HOLD["Pause after 15 s<br/>resume when open<br/>or wet-clothes limit"]
    OK -->|yes| STACK{"Another big load<br/>running, outside CHEAP?"}
    STACK -->|yes| HOLD
    STACK -->|no| RUN["Runs"]
```

---

## Health checks

- **SmartThings offline** for 30 minutes → urgent alert (HA can't hold or resume a machine it can't see).
- **Smart Control off** → urgent alert instead of a silent failed command.
- **Kasa plug didn't switch** → urgent alert.

---

## Den plug: two jobs, one plug

| Season | Job | Rules |
|---|---|---|
| **Jan 2 – Oct 31** | Den AC condensate pump | On in cool / dry / auto · off after 5 min of heat or 10 min off |
| **Nov 1 – Jan 1** | Outdoor Christmas lights | On 30 min before sunset (not before 3 PM) · off at 10 PM · max 6 h · never in peak |

- HA sends reminders to swap what's plugged in on **Nov 1** and **Jan 2**.
- If the den AC cools during Christmas season, you get an urgent warning, because the pump is unplugged. If it is still cooling after 1 hour, HA turns the den AC off and alerts again.
- The automation lives with the HVAC code, because the pump is the plug's main job for ten months of the year: [`den_plug_pump_xmas.yaml`](../02-Comfort-and-HVAC/den_plug_pump_xmas.yaml).

---

## Code in this folder

| File | Role |
|---|---|
| `l3_05_load_shaving.yaml` | Washer / dryer / dishwasher rules, no-stacking, grid cap, health alerts |
| [`den_plug_pump_xmas.yaml`](../02-Comfort-and-HVAC/den_plug_pump_xmas.yaml) (in the HVAC folder) | Den plug: condensate pump + Christmas lights timer |

Retired Dec 2026 (replaced by `l3_05`): `washer_smartthings_admin.yaml`,
`laundry_time_windows.yaml`, `dishwasher_cheap_enforcement.yaml`.
