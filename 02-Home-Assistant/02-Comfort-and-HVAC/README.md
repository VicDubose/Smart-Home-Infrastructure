diff --git a/02-Home-Assistant/02-Comfort-and-HVAC/README.md b/02-Home-Assistant/02-Comfort-and-HVAC/README.md
index 8d8610e..58bfea3 100644
--- a/02-Home-Assistant/02-Comfort-and-HVAC/README.md
+++ b/02-Home-Assistant/02-Comfort-and-HVAC/README.md
@@ -49,7 +49,7 @@ This platform fit the goals of the house better than a traditional single-zone o
 For a 1300 sq ft home, that matters.
 
 Instead of pushing conditioned air across the entire house every time comfort is needed, the system can target only the spaces that actually require heating or cooling.
-you gain central air-conditioning feel without the central air conditing. 
+You get the feel of central air conditioning without the ductwork of a central system.
 
 That reduces:
 
@@ -60,6 +60,38 @@ That reduces:
 
 ---
 
+## HVAC Command Center
+
+The HVAC Command Center is the Home Assistant dashboard for whole-home comfort. It has three tabs: the live command center, **Overview + Questions** and **Agent Audit + Performance** (the last two are covered in [Jarvis HVAC Intelligence](#jarvis-hvac-intelligence-weekly-review)).
+
+<p align="center">
+  <img src="../Screenshots/Screenshot%202026-12-21%20195703.png" width="900" alt="HVAC Command Center"/>
+</p>
+
+| Area | What it shows |
+| --- | --- |
+| Header | Alabama Power mode with time left until the next window, house occupancy (Home / Away), and laundry-room / outside temperature for freeze protection |
+| Summary tiles | Home average temperature, average target, and how many units are running |
+| Zone cards | Living Room, Master Bedroom, Bedroom 2 and Den: current temperature, target, on/off state and Smart Recovery status; the den card shows TV activity and its idle-off timer |
+| Power mode panel | Whether the current pricing window is changing HVAC policy |
+| Room Temperatures (24h) | Every zone's temperature over the last day |
+| Alabama Power Daily Usage | Daily kWh from the utility meter |
+
+### Comfort settings and the 24-hour update
+
+<p align="center">
+  <img src="../Screenshots/Screenshot%202026-12-21%20211955.png" width="900" alt="Adaptive recovery settings and 24-hour HVAC update"/>
+</p>
+
+| Panel | What it shows |
+| --- | --- |
+| Adaptive Recovery Temperature Settings | Per-zone Day and Night targets for summer and shoulder months, the shared Winter Day / Winter Night targets (all zones, Nov–Mar), and weekday / weekend wake times |
+| Last 24 hours | Actual operating time per zone and the combined runtime |
+| Layer 0 Protection | Laundry-room and crawl-area temperatures, how many heaters are on, and each heater's state against its daily runtime cap |
+| System Status | House, season, mode authority (including manual holds), emergency state, average target, active recoveries, and units running / available, with an overall health verdict |
+
+---
+
 ## Installed Unit Examples
 
 ### Den Mini-Split
@@ -301,6 +333,24 @@ The comfort layer uses **ramped target transitions** rather than abrupt temperat
 
 This avoids sudden target shifts and gives the system time to move rooms gradually toward the next comfort band.
 
+### Seasonal Targets
+
+Targets are set on the dashboard (see [Comfort settings](#comfort-settings-and-the-24-hour-update)):
+
+| Season | Targets |
+| --- | --- |
+| **Winter (Nov–Mar)** | One shared set for every zone: Winter Day and Winter Night |
+| **Summer and shoulder** | Each zone has its own Day and Night target |
+
+Settings shown on Dec 21, 2026:
+
+| Zone | Day (summer/shoulder) | Night (summer/shoulder) |
+| --- | --- | --- |
+| Living Room | 72°F | 66°F |
+| Master Bedroom | 72°F | 64°F |
+| Bedroom 2 | 72°F | 66°F |
+| **All zones, winter** | **76°F** | **70°F** |
+
 ---
 
 ## Live Target Enforcement
@@ -502,6 +552,51 @@ Runtime feeds the dashboard and the weekly Jarvis HVAC review.
 
 ---
 
+## Jarvis HVAC Intelligence (Weekly Review)
+
+Every Monday at 03:00, Jarvis on the SKYNET server reviews the past week of HVAC behavior and publishes a report. Home Assistant shows it on the dashboard's last two tabs through `jarvis_hvac_intelligence.yaml`, **read-only**: the review never changes a setting.
+
+**Python finds the problems; AI only words them.** Every finding comes from deterministic checks against measured data. A local model writes the plain-language summary, and if no model passes, the report ships in plain wording instead.
+
+```mermaid
+flowchart LR
+    A["Live snapshot"] --> B["Comfort"] --> C["Recovery"] --> D["Protection<br/>(Layer 0)"] --> E["Config review"] --> F["Logic review"] --> G["AI summary<br/>wording only"] --> H["Published<br/>weekly report"]
+    H --> HA["Home Assistant dashboard<br/>read-only"]
+    H --> GH["Jarvis archive<br/>weekly_updates"]
+```
+
+### Overview + Questions
+
+<p align="center">
+  <img src="../Screenshots/Screenshot%202026-12-21%20212015.png" width="900" alt="Jarvis HVAC Intelligence overview"/>
+</p>
+
+| Panel | What it shows |
+| --- | --- |
+| Verdict | One-line health for the week, with counts of urgent, warning and info findings |
+| Written by / Next review | Which local model wrote the summary, and when the next run is scheduled |
+| Rooms this week | For each zone: average vs target, share of time within 2°F of target while running, hours run, smart recoveries reached, and room-compensation time |
+| Needs a look | Findings from the deterministic checks, most urgent first |
+| Heater protection (Layer 0) | Hours on and longest run for each heater, and any day over its cap |
+
+The review earns its place by catching what the live system can't see in a single moment. For example, week 2026-W51 flagged a laundry-room heater that ran far longer in one burst than its plug's own auto-off should allow, meaning that backstop needs checking.
+
+### Agent Audit + Performance
+
+<p align="center">
+  <img src="../Screenshots/Screenshot%202026-12-21%20212033.png" width="900" alt="Jarvis HVAC Intelligence agent audit"/>
+</p>
+
+| Panel | What it shows |
+| --- | --- |
+| Last run / Run time | The outcome and duration of the latest review |
+| Checks | How many Python collectors completed |
+| Models used | Which local model ran and how many calls it made |
+| Zone Temperature History | Measured Shelly readings over 24 hours, 7 days or 30 days, with no synthetic samples (the den's unit reading is marked unverified) |
+| Review Pipeline | Each stage of the run, its status and how long it took |
+
+---
+
 ## Design Summary
 
 This is not a generic thermostat setup.
