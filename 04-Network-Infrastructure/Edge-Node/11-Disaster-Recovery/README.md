# 11 — Disaster Recovery

This folder is the rebuild index for replacing the Caleb host while preserving the same functional architecture. Public-safe documentation is not a substitute for a secure private backup of credentials and application state.

## At a glance

```mermaid
flowchart LR
    A["1 · OS + user"] --> B["2 · Packages<br/>Docker · SSH · XRDP · runtimes"]
    B --> C["3 · Directories + staging image"]
    C --> D["4 · Edge SSD by UUID"]
    D --> E["5 · Jellyfin + HA<br/>from private backup"]
    E --> F["6 · Node API · Local Events"]
    F --> G["7 · systemd units + scripts"]
    G --> H["8 · VPN + keys (private)"]
    H --> I["9 · Validate everything<br/>acceptance checklist"]
    P[("Private backup<br/>never in GitHub")] -.-> E
    P -.-> F
    P -.-> H
```

## In this folder

| Document | Covers |
| --- | --- |
| [Rebuild order](./Rebuild-Order.md) | Full 24-step rebuild |
| [Verification checklist](./Verification-Checklist.md) | Acceptance tests before freezing |
| [Private recovery checklist](./Private-Recovery-Checklist.md) | Material that lives only in the private backup |
| [Directory map](./Directory-Map.md) · [Package inventory](./Package-Inventory.md) | Reconstruction references |
