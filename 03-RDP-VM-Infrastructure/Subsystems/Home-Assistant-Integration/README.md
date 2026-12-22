# Home Assistant Integration

Home Assistant is a production automation system with its own live configuration authority.

Jarvis is an analysis, review, proposal, and orchestration layer around it.

## Knowledge relationship

```mermaid
flowchart TD
    I["Smart-Home-Infrastructure<br/><i>What should the house do?</i>"] --> J
    C["Live Home Assistant config<br/><i>What is actually configured?</i>"] --> J
    R["Home Assistant runtime<br/><i>What actually happened?</i>"] --> J
    B["HA-Home-Server repo<br/>backup copy only"] -.->|"never treated as more current than live"| C
    J["Jarvis"] --> X["Compare"] --> F["Findings"] --> P["Proposal"]
```

<details><summary>Text version</summary>

```text
Smart-Home-Infrastructure
        ↓
"What should the house do?"

LIVE HOME ASSISTANT CONFIG
        ↓
"What is actually configured?"

HOME ASSISTANT RUNTIME
        ↓
"What actually happened?"

JARVIS
        ↓
compare → findings → proposal
```

</details>

The private `HA-Home-Server` GitHub repository is a backup/recovery copy, not the live authority.

Jarvis should never assume that a backup snapshot is more current than the live server.

## Safety

Jarvis may read and analyze Home Assistant.

Production-changing YAML, automations, scripts, helpers, entity behavior, or device control must follow the configured approval/promotion policy.

The long-term pattern is:

```mermaid
flowchart LR
    A["Intent"] --> D["Domain finding"]
    B["Live configuration"] --> D
    C["Runtime evidence"] --> D
    D --> V["Validated proposal"] --> H{"Human approval"}
    H -->|"approved"| PR["Promotion per approval policy"]
```

<details><summary>Text version</summary>

```text
intent
  +
live configuration
  +
runtime evidence
  ↓
domain finding
  ↓
validated proposal
  ↓
human approval
```

</details>
