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


## Subsystems

Domain-specific extensions operating under the central
JARVIS AI Harness and its shared governance policies.

- [JARVIS Finance](Subsystems/Jarvis_Finance/README.md)
- [Local Events](Subsystems/Local-Events/README.md)
- [Media Pipeline](Subsystems/Media-Pipeline/README.md)
- [Caleb Remote Node](Subsystems/Caleb-Remote-Node/README.md)
- [CCNA-Jarvis](Subsystems/CCNA-Jarvis/README.md)
- [Home Assistant Integration](Subsystems/Home-Assistant-Integration/README.md)

## Documents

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
```


- `01-Core-Vision.md`
- `02-Harness-Architecture.md`
- `03-Authority-and-Knowledge.md`
- `04-Model-and-Capability-Routing.md`
- `05-Jobs-Scheduling-and-Resource-Governor.md`
- `06-Agents-Chief-and-Evidence.md`
- `07-Validation-Approval-and-Promotion.md`
- `08-SKYNET-Topology-and-Node-Roles.md`
- `09-Production-Service-and-Script-Inventory.md`
- `10-Filesystem-State-and-Storage.md`
- `11-AI-Compute-Evolution.md`
