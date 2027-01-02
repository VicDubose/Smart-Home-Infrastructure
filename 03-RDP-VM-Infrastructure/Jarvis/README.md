# Jarvis

Jarvis is a local-first household and infrastructure AI operating system built as a harness around models, tools, evidence, memory, policies, and human approval.

Jarvis is not a computer and is not a single LLM.

The core operating model is:

```mermaid
flowchart LR
    A["Analyze"] --> C["Compare"] --> R["Report"] --> P["Propose"] --> V["Validate<br/>deterministic"] --> H{"Human review"}
    H -->|"approved"| ACT["Approved action"]
```

<details><summary>Text version</summary>

```text
ANALYZE
   ↓
COMPARE
   ↓
REPORT
   ↓
PROPOSE
   ↓
VALIDATE
   ↓
HUMAN REVIEW
   ↓
APPROVED ACTION
```

</details>

Jarvis may read, analyze, compare, summarize, report, recommend, and stage proposed work. Production-changing actions remain governed by deterministic controls and explicit human approval.

## Permanent principles

1. Python and deterministic tooling read raw data. AI reads bounded evidence.
2. Agents analyze domains. The Chief analyzes relationships between domains.
3. AI proposes. Deterministic software validates. Humans authorize.
4. Production is not a free-write playground for models.
5. Every AI job has bounded inputs, bounded authority, a defined capability, and a defined output.
6. Models are replaceable workers behind stable capability interfaces.
7. Runtime facts must not be confused with design intent, backup copies, or old proposals.
8. Local intelligence handles normal operations; external frontier AI is an escalation tier, not the foundation.


## Start here

New to Jarvis? Read these four, in order:

1. **[Harness architecture](02-Harness-Architecture.md):** the control system every AI job runs through.
2. **[Media Pipeline](Subsystems/Media-Pipeline/README.md):** the clearest end-to-end example: disc → validated → Jellyfin, with no one touching it.
3. **[JARVIS Finance](Subsystems/Jarvis_Finance/README.md):** the largest subsystem: twice-daily pipelines, a bills guard and an advisory AI review.
4. **[Jarvis HVAC review](../../02-Home-Assistant/02-Comfort-and-HVAC/README.md#jarvis-hvac-intelligence-weekly-review):** the weekly review that checks how the house actually behaved.

## How the subsystems fit together

Every subsystem runs through the same harness and the same rules: deterministic code reads the raw data, AI reads bounded evidence, and nothing reaches production without validation and human approval.

```mermaid
flowchart TB
    subgraph CORE["Jarvis harness (shared)"]
        direction LR
        GATE["Time windows ·<br/>thermal ladder ·<br/>core split"] --> ROUTE["Capability router"] --> VAL["Deterministic<br/>validation"] --> APPROVE{"Human<br/>approval"}
    end
    FIN["Finance"] --> CORE
    EVT["Local Events"] --> CORE
    MED["Media Pipeline"] --> CORE
    HVAC["HVAC review"] --> CORE
    HAI["Home Assistant<br/>integration"] --> CORE
    CCNA["CCNA-Jarvis"] --> CORE
    CALEB["Caleb remote node"] -.->|"VPN"| CORE
    APPROVE --> OUT["Reports · dashboards ·<br/>staged proposals"]
```

## Subsystems

Domain-specific extensions operating under the central JARVIS AI harness and its shared governance policies.

| Subsystem | What it does | Status |
|---|---|---|
| [JARVIS Finance](Subsystems/Jarvis_Finance/README.md) | Bank and market data collected twice daily, reconciled ledger, bills guard, weekly advisory AI review, Finance Command Center in Home Assistant | Operational (verified Nov 17, 2026) |
| [Local Events](Subsystems/Local-Events/README.md) | Rolling 30-day, distance-aware event board with a data-quality gate, deterministic scoring and optional AI enrichment, shown in Home Assistant and on the iPad kiosk | Production (checkpoint Nov 3, 2026) |
| [Media Pipeline](Subsystems/Media-Pipeline/README.md) | Disc ripping, encoding and PASS-gated import into Jellyfin, with duplicate-skip, verified eject and audio episode ID | First unattended disc → Jellyfin run proven Dec 30, 2026 |
| [Home Assistant Integration](Subsystems/Home-Assistant-Integration/README.md) | Compares design intent, live HA configuration and runtime history, then writes findings and proposals; never edits production | Advisory |
| [Caleb Remote Node](Subsystems/Caleb-Remote-Node/README.md) | Remote Linux helper node in Texas: disc-ingest edge, media helper, local Home Assistant, monitoring, reached over VPN | Running |
| [CCNA-Jarvis](Subsystems/CCNA-Jarvis/README.md) | CCNA practice tests generated from a parsed question bank, with scores tracked in SQLite instead of chat memory | Study tool |

**Related pages outside this folder**

- [Jarvis HVAC review](../../02-Home-Assistant/02-Comfort-and-HVAC/README.md#jarvis-hvac-intelligence-weekly-review): weekly comfort, recovery and Layer 0 checks
- [JARVIS review pipeline](../../README.md#jarvis-review-pipeline-jarvis-core-v1) on the front page: should happen → configured → actually happened
- [Host System](../Host-System/README.md) and [Server Hardening](../Host-System/README.md#server-hardening): the server Jarvis runs on
- [Docker services](../Docker/README.md): Open WebUI, Actual Budget, Jellyfin and the other containers Jarvis uses
- [Caleb Edge Node (network side)](../../04-Network-Infrastructure/Edge-Node/README.md)

## Documents

Read in order for the full design; each builds on the one before.

```mermaid
flowchart TB
    V["01 Core vision"] --> H["02 Harness architecture"]
    H --> AU["03 Authority + knowledge"]
    H --> MR["04 Model + capability routing"]
    H --> JS["05 Jobs, scheduling + resource governor"]
    H --> AG["06 Agents, Chief + evidence"]
    AG --> VA["07 Validation, approval + promotion"]
    H --> TOP["08 SKYNET topology + node roles"]
    TOP --> INV["09 Service + script inventory"]
    TOP --> FS["10 Filesystem, state + storage"]
    TOP --> EVO["11 AI compute evolution"]
    JS --> TH["12 Thermal + concurrency policy"]
```

| # | Document | What it covers |
|---|---|---|
| 01 | [Core Vision](01-Core-Vision.md) | Why Jarvis exists: one governed operating layer over scripts, services, sensors and models |
| 02 | [Harness Architecture](02-Harness-Architecture.md) | The control system around every AI model |
| 03 | [Authority and Knowledge](03-Authority-and-Knowledge.md) | Which sources count as truth: design intent, live config, runtime, backups |
| 04 | [Model and Capability Routing](04-Model-and-Capability-Routing.md) | Routing jobs by capability, not by hard-coded model name |
| 05 | [Jobs, Scheduling and Resource Governor](05-Jobs-Scheduling-and-Resource-Governor.md) | Jarvis as a small operating system for infrastructure work |
| 06 | [Agents, Chief and Evidence](06-Agents-Chief-and-Evidence.md) | Python reads raw data, AI reads evidence; domain agents and the Chief |
| 07 | [Validation, Approval and Promotion](07-Validation-Approval-and-Promotion.md) | How AI output becomes production change, and why it never does so on its own |
| 08 | [SKYNET Topology and Node Roles](08-SKYNET-Topology-and-Node-Roles.md) | The node roles: SKYNET-CORE, the SKYNET-AI compute node and the storage plane |
| 09 | [Production Service and Script Inventory](09-Production-Service-and-Script-Inventory.md) | What actually runs, taken from the live server |
| 10 | [Filesystem, State and Storage](10-Filesystem-State-and-Storage.md) | Code vs state vs results vs staging vs final data |
| 11 | [AI Compute Evolution](11-AI-Compute-Evolution.md) | How the hardware can change without rewriting the harness |
| 12 | [Thermal and Concurrency Policy](12-Thermal-and-Concurrency-Policy.md) | Measured SKYNET-CORE temperatures under AI load and the scheduling limits that came from them |

**[Implementation Reference](Implementation-Reference/README.md):** versioned snapshots of the live code behind these documents. They are reference copies for reading and for Jarvis's own search; production runs from the live system, not from here.
