# 05 — Jellyfin Edge

Caleb runs a local Jellyfin server for fast playback of cached media and for visibility into the shared media workflow. The server is an Edge/cache instance; Jarvis/Core remains authoritative for long-term library preservation.

## At a glance

```mermaid
flowchart LR
    JAR["Jarvis authoritative library"] --> SS["ServerSync discovery"]
    SS --> PULL["caleb-edge-pull"]
    PULL --> CHK{"Reserve still OK<br/>after this file?"}
    CHK -->|"yes"| DL["Download · resume .part · atomic rename"]
    CHK -->|"no"| STOP["Stop cleanly<br/>title stays on Jarvis"]
    DL --> MEDIA["Host media namespace"]
    MEDIA -->|"bind mount"| JF["Jellyfin container"]
    JF --> TV["Local playback"]
```

| Catalog state | Meaning |
| --- | --- |
| Available locally | Playable from Caleb's cache |
| Available from Jarvis | Authoritative copy is remote |
| Can sync locally | Eligible when capacity allows |
| Needs processing | Still in the pipeline |

## In this folder

| Document | Covers |
| --- | --- |
| [Jellyfin container](./Jellyfin-Container.md) | Image, restart policy, bind mounts, sync database |
| [Library layout](./Library-Layout.md) | Media namespace and catalog vs physical cache |
| [Reverse sync](./Reverse-Sync.md) | Pull worker behavior and safeguards |
| [Edge storage behavior](./Edge-Storage-Behavior.md) | Cache-with-reserve rules |
