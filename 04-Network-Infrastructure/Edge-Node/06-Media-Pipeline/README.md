# 06 — Media Pipeline

Two directions exist and must not be confused:

- **Raw ingestion:** Caleb → Jarvis.
- **Finished-media population:** Jarvis → Caleb.

Jarvis performs the authority decisions between those two phases.

## At a glance

```mermaid
sequenceDiagram
    participant D as Disc (Caleb)
    participant S as Staging (Caleb)
    participant J as Jarvis/Core
    participant C as Caleb cache
    D->>S: raw rip
    S->>J: transfer across the inter-site link
    J-->>S: receipt confirmed
    Note over S: confirmed copy cleaned after 72 h
    J->>J: validate · identify · name · archive
    alt Caleb reserve allows
        J->>C: reverse sync
    else reserve would be broken
        Note over J: stays Jarvis-only, syncs later
    end
```

**Raw media flows Caleb → Jarvis. Finished media may flow Jarvis → Caleb.** Jarvis makes every authority decision in between.

## In this folder

| Document | Covers |
| --- | --- |
| [Media lifecycle](./Media-Lifecycle.md) | End-to-end flow |
| [Raw disc ingest](./Raw-Disc-Ingest.md) | Detect, rip, stage, transfer |
| [Caleb → Jarvis handoff](./Caleb-to-Jarvis-Handoff.md) | Why ingest never depends on Caleb capacity |
| [Jarvis validation](./Jarvis-Validation.md) | The six authority questions |
| [Jarvis → Caleb reverse sync](./Jarvis-to-Caleb-Reverse-Sync.md) | Convenience copy, not preservation |
