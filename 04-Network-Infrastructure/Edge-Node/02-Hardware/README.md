# 02 — Hardware

This page records the live hardware observed in the production snapshot. The documentation intentionally avoids turning hostname/model-label differences into an architectural concern; replacement hardware only needs to meet the functional requirements described here.

## At a glance

```mermaid
flowchart LR
    LAP["HP EliteBook 840 laptop<br/>Linux Mint · Docker"]
    LAP --> NV["Internal NVMe<br/>OS + staging image"]
    LAP --> DOCK["UGREEN Revodok dock"]
    DOCK --> BR["RTL9210 NVMe bridge (USB, UAS)"] --> SSD["Crucial Edge media SSD"]
    DOCK --> ETH["USB gigabit Ethernet"]
    LAP --> OPT["HP optical drive<br/>raw-disc ingest"]
    LAP --> BAT["Internal battery<br/>acts as the compute UPS"]
```

The highlighted risk is the **dock → USB bridge → SSD** path: the September 2026 outage began there, not in Jellyfin (see [10 — Monitoring and Recovery](../10-Monitoring-Recovery/README.md)).

## In this folder

| Document | Covers |
| --- | --- |
| [Hardware inventory](./Hardware-Inventory.md) | Platform, CPU, memory, disks, bridge, Ethernet, optical drive, dock |
| [OS and software baseline](./OS-and-Software-Baseline.md) | Distribution, kernel, container runtime, custom runtimes |
