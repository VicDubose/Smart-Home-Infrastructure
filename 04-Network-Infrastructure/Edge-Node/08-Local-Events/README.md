# 08 — Local Events Intelligence Board

Caleb hosts a Texas-specific Local Events board independently from the Alabama/Birmingham board while following the same general application architecture.

## At a glance

```mermaid
flowchart LR
    SRC["Tyler / Lindale sources<br/>ISDs + event discovery"] --> COL["Collectors"]
    COL --> DB["Local Events store"]
    DB --> DASH["Dashboard service (gunicorn)"]
    DB -.->|"scheduled AI enrichment"| TUN["Temporary local-only tunnel"] -.-> JAI["Jarvis AI"]
    DASH --> HA["Caleb Home Assistant"]
```

```mermaid
gantt
    title Weekly schedule (Sun and Wed)
    dateFormat HH:mm
    axisFormat %H:%M
    section Maintenance
    Overnight media + events  :01:00, 5h
    Morning release           :milestone, 06:00, 0m
    section Daily
    Expired-event cleanup     :milestone, 22:00, 0m
```

## In this folder

| Document | Covers |
| --- | --- |
| [Architecture](./Architecture.md) | Service, runtime, AI routing |
| [Schedules](./Schedules.md) | Maintenance and cleanup times |
| [Sources and geography](./Sources-and-Geography.md) | Area scope and source quality |
