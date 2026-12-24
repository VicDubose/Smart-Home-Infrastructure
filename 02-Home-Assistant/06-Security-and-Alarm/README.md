# Security and Alarm System

This folder documents how the house arms itself, how it reacts to an intrusion, and how the household is told about it.

The alarm has **no disarm keypad**. Nobody arms or disarms it by hand: the same presence chain that tells Home Assistant whether the house is occupied also switches the alarm on and off. The front door's Alfred lock keypad opens the door and logs who entered, but it is not an alarm control.

> Part of the [Home Assistant core automation system](../README.md) · see the [master README](../../README.md) for the full architecture.

---

## Table of Contents

1. [How It Works](#how-it-works)
2. [Arming and Disarming](#arming-and-disarming)
3. [Alarm Response](#alarm-response)
4. [Apple Home: Sound Recognition and Urgent Alerts](#apple-home-sound-recognition-and-urgent-alerts)
5. [Police Dispatch: eufy Protection Plan (Basic)](#police-dispatch-eufy-protection-plan-basic)
6. [Viewing, Alerts and Privileges](#viewing-alerts-and-privileges)
7. [Where Each Decision Lives](#where-each-decision-lives)
8. [Failure Modes](#failure-modes)
9. [Design Summary](#design-summary)

---

## How It Works

1. **The last person leaves.** Apple Home sees, from household iPhone locations, that nobody is home.
2. **The alarm arms itself.** Apple Home's departure automation sets the Eufy system to **Away**.
3. **The cameras and HomeBase watch.** While armed, a detection at any camera is treated as an intrusion.
4. **The house sounds the alarm everywhere at once.** Each camera's siren and the HomeBase siren go off together.
5. **The household is alerted.** Eufy sends the alarm to household phones. If the alarm is real, one tap in the eufy app requests police through the eufy Protection Plan (Basic).
6. **The first person home disarms it.** Apple Home's arrival automation sets the system back to **Home**, with no code to enter.

```mermaid
flowchart TB
    IP["📱 Household iPhones<br/>location"] --> AH["Apple Home<br/>first-arrive / last-leave"]
    AH -->|"last leaves: Away"| EU["Eufy HomeBase<br/>security mode"]
    AH -->|"first arrives: Home"| EU
    EU -->|"armed"| CAM["Eufy cameras<br/>detection"]
    CAM -->|"intrusion"| ALARM{"Alarm"}
    ALARM --> S1["Siren at every camera"]
    ALARM --> S2["Siren at the HomeBase"]
    ALARM --> N["Alert to household phones"]
    N -.->|"one tap in the eufy app"| POL["eufy Protection Plan (Basic)<br/>monitoring center dispatches police"]
    S1 & S2 -.->|"heard by"| HP["HomePod Sound Recognition"]
    HP --> UA["Urgent alert to every Apple Home user"]
```

---

## Arming and Disarming

| Event | Who decides | Result |
| --- | --- | --- |
| Last household member leaves | Apple Home (iPhone location) | Eufy set to **Away**: alarm armed |
| First household member arrives | Apple Home (iPhone location) | Eufy set to **Home**: alarm disarmed |
| Someone unlocks the front door | Alfred DB1 lock | Door opens and the entry is logged; the alarm state does not change |

Presence is the only arming input. The detail of the presence chain (geofence, Eufy mode, the `eufy_ws` bridge into Home Assistant, fail-open rules) is in [Presence and Occupancy](../03-Presence-and-Occupancy/README.md). The same Eufy mode drives both systems:

| Eufy mode | Alarm | Home Assistant occupancy |
| --- | --- | --- |
| Away | Armed | Away: comfort zones may shut down |
| Home | Disarmed | Occupied |

---

## Alarm Response

An armed intrusion is loud on purpose. Every siren in the system fires together so the alarm is heard inside, outside and at every camera position.

| Layer | Device | What it does |
| --- | --- | --- |
| Local deterrent | Every Eufy camera | Built-in siren sounds at the camera |
| Local deterrent | Eufy HomeBase | Indoor siren sounds at the base |
| Household notification | Eufy alerts | Alarm notification to household phones |
| Escalation | eufy Protection Plan (Basic) | A household member requests emergency service in the eufy app; the monitoring center follows up and dispatches police |
| Whole-home awareness | HomePod mini | Recognizes the alarm sound and pushes an urgent alert to every Apple Home user |

```mermaid
sequenceDiagram
    participant C as Eufy camera
    participant B as Eufy HomeBase
    participant P as Household phones
    participant H as HomePod mini
    participant U as Apple Home users
    Note over B: armed (Away)
    C->>B: detection while armed
    B->>C: sound camera sirens
    B->>B: sound HomeBase siren
    B->>P: alarm notification
    H->>H: hears the alarm sound
    H->>U: urgent alert
    P->>P: real alarm? one tap requests help
    Note over P: eufy monitoring center calls back and dispatches police
```

---

## Apple Home: Sound Recognition and Urgent Alerts

The Apple Home front end does more than show state. The HomePod mini in the center of the house **listens for alarm sounds** and, when it hears one, sends an **urgent alert** to every Apple Home user, wherever they are.

That gives the house a second, independent path to the household:

| Path | Source | Depends on |
| --- | --- | --- |
| Eufy alert | The alarm system itself | Eufy HomeBase + its cloud notifications |
| Apple Home urgent alert | A HomePod hearing the siren | Apple Home + HomePod |

If one notification path fails, the other still reaches the household. The same listening also covers alarms that are not part of the Eufy system.

---

## Police Dispatch: eufy Protection Plan (Basic)

Police dispatch is a **deliberate human step**, not automatic.

| Step | What happens |
| --- | --- |
| 1 | The alarm sounds and household phones get the alert |
| 2 | The home owner checks the cameras and, if it's real, requests emergency service in the eufy app (see [privileges](#viewing-alerts-and-privileges)) |
| 3 | The eufy monitoring center follows up and dispatches police to the house unless safety is confirmed |

**Why Basic and not automatic monitoring:** an automatic dispatch from a camera detection would send police for false alarms. With Basic, a person confirms first, and the plan includes false-alarm forgiveness. Automatic, sensor-triggered dispatch is available on eufy's higher tier if that ever becomes the better trade-off.

---

## Viewing, Alerts and Privileges

Every household phone has **eufy notifications enabled**, so alarms reach everyone directly. Watching the cameras and calling the police are deliberately split between two apps:

| Action | Apple Home app | eufy app |
| --- | --- | --- |
| Receive alarm notifications | Urgent alerts (HomePod sound recognition) | eufy alerts, enabled on every household phone |
| Remote live view | ✅ | ✅ |
| Request police (Protection Plan) | ❌ | ✅ owner account only |

Because police dispatch can **only** be started from the eufy app itself, the two apps give a clean privilege split:

```mermaid
flowchart LR
    subgraph AH ["Apple Home · shared with guests and household"]
        G["Guest / household member"] --> V1["Live view"]
        G --> N1["Urgent alerts"]
    end
    subgraph EU ["eufy app · home owner"]
        O["Home owner"] --> V2["Live view"]
        O --> N2["eufy alerts"]
        O --> POL["Request police<br/>Protection Plan (Basic)"]
    end
    G -.-x|"no path"| POL
```

- **Guests and shared users** get Apple Home access: they can see the cameras and get alerts, but nothing in Apple Home can send police.
- **The home owner** holds the eufy account, the only place a police request can start.
- **Revoking a guest** in Apple Home removes their camera access without touching the alarm, the eufy account or the monitoring plan.

This keeps the most serious action, sending police, with the person accountable for it, while everyone else still sees what is happening.

---

## Where Each Decision Lives

| Decision | Lives on | Needs SKYNET or Home Assistant? |
| --- | --- | --- |
| Arm / disarm | Apple Home → Eufy HomeBase | No |
| Detect an intrusion | Eufy cameras + HomeBase | No |
| Sound the sirens | Eufy cameras + HomeBase | No |
| Alert the household | Eufy + Apple Home | No |
| Request police | Home owner in the eufy app, eufy Protection Plan (Basic) | No |
| Occupancy for comfort automations | Home Assistant, via the `eufy_ws` bridge on SKYNET | Yes |

The alarm itself never depends on the SKYNET server or Home Assistant. If the server is down, the alarm still arms, detects and sounds; only Home Assistant's view of occupancy is affected, and that layer [fails open](../03-Presence-and-Occupancy/README.md#fail-open-philosophy).

---

## Failure Modes

| Failure | Effect | Mitigation |
| --- | --- | --- |
| A phone's location is wrong or stale | Alarm may stay disarmed after everyone leaves, or arm early | Apple Home uses every household phone; the arrival automation disarms on the first verified return |
| Eufy bridge (`eufy_ws`) down | Home Assistant loses the mode | Alarm unaffected; occupancy fails open to "occupied" |
| SKYNET server down | No Home Assistant presence signal | Alarm unaffected |
| Internet down | Remote notifications delayed | Sirens still sound locally; HomePod still hears them on the home network |
| No disarm keypad | No manual disarm at the door | By design: presence is the only arming input; the lock logs entries separately ([Entry Validation](../README.md#entry-validation-alfred-db1-z-wave-smart-lock)) |

---

## Design Summary

- **One source of truth for "is anyone home":** Apple Home presence arms the alarm and gates comfort automations through the same Eufy mode.
- **No disarm keypad, no codes:** arming and disarming follow the household automatically; the door lock audits entry but never controls the alarm.
- **Loud everywhere:** every camera and the HomeBase sound together.
- **Two notification paths:** Eufy alerts and Apple Home urgent alerts from HomePod sound recognition.
- **Human-confirmed police dispatch:** one tap through the eufy Protection Plan (Basic), so false alarms don't send police.
- **Independent of the server:** the alarm keeps working if SKYNET or Home Assistant is down.
