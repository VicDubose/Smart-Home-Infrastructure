# 03 — Remote Access and VPN

> Every way into the system from outside, which firewall checks it, and how the OpenVPN link to Caleb's site is replaced by a FortiGate-to-FortiGate IPsec tunnel.

[← Firewall Protections](./README.md)

---

## 1. Remote paths today and after migration

```mermaid
flowchart LR
    subgraph NOW ["Today"]
        CE1["Caleb edge server"] -->|"OpenVPN client"| ASUS1["ASUS VPN server"]
        PH1["Admin phone / tablet"] -->|"Instant Guard"| ASUS1
        CP1["Caleb's phone"] -->|"Tailscale"| CE1
        ASUS1 --> H1["Home LAN"]
    end
    subgraph NEXT ["After migration"]
        CE2["Caleb edge server"] --> FGC["Caleb FortiGate"]
        FGC <==>|"IPsec IKEv2"| FGH["Home FortiGate"]
        FGH --> H2["VLAN 10 · named services"]
        CP2["Caleb's phone"] -->|"Tailscale"| CE2
        PH2["Admin phone / tablet"] -->|"replacement TBD"| FGH
    end
```

| Path | Who | Today | After migration |
| --- | --- | --- | --- |
| Caleb site → home | Caleb edge server | OpenVPN client on the server to the ASUS | FortiGate-to-FortiGate IPsec; no VPN software on the server |
| Remote admin | Admin phone and tablet | ASUS Instant Guard | To be chosen before the ASUS stops routing (see open items) |
| Caleb's phone → his server | Caleb | Tailscale, his own account | Unchanged |

---

## 2. Site-to-site IPsec design

| Setting | Value | Why |
| --- | --- | --- |
| Topology | Hub (home) and spoke (Caleb) | Home is the authority; Caleb's public address may change |
| IKE | Version 2 | Simpler negotiation, better NAT handling |
| Hub type | Dial-up (`dynamic`), peer matched by ID | Accepts the spoke from any address, but only with the right ID and key |
| Spoke type | Dials the home DDNS name | Home address can change too |
| Phase 1 | AES-256-GCM / PRF SHA-384, DH groups 21 and 20 | Strong, hardware-accelerated on the 60F |
| Phase 2 | AES-256-GCM, PFS on, one-hour keys | Fresh keys for every child SA |
| Authentication | Long random pre-shared key (vars file only) | Certificates can replace it later |
| Selectors | Home VLAN 10 ↔ Caleb LAN only | IoT, Guest and Cameras can never cross the tunnel |
| Landing | Its own firewall zone at home | Only named services are allowed out of it |
| Tunnel down | Blackhole routes on both sides | Traffic for the other site is dropped, never sent to the internet in clear |
| Management | Caleb's FortiGate is reached only through the tunnel | No WAN admin, no SSL-VPN |

```mermaid
sequenceDiagram
    participant S as Caleb FortiGate (spoke)
    participant D as DDNS
    participant H as Home FortiGate (hub)
    S->>D: resolve home name
    D-->>S: current home address
    S->>H: IKE_SA_INIT (IKEv2)
    H-->>S: IKE_SA_INIT
    S->>H: IKE_AUTH (peer ID + PSK)
    H->>H: peer ID matches? key valid?
    H-->>S: IKE_AUTH + child SA (selectors)
    Note over S,H: routes added · policies 1100 / 2020 decide what crosses
```

## 3. Migrating off OpenVPN

Follows the [Caleb Edge Overhaul](../Edge-Node/Hardening/Readme.md#1-network-and-tunnel) order:

1. Bring up the tunnel alongside OpenVPN and prove SKYNET-CORE is reachable through it.
2. Change everything that checks `tun0` (the pull service, Home Assistant VPN sensor, scripts) to check reachability of SKYNET-CORE instead.
3. Disable the OpenVPN client on the edge server.
4. Revoke the edge server's profile on the home VPN server.

## 4. Tailscale for Caleb's phone

Caleb's phone reaches his own server with Tailscale, under his own account. Tailscale runs on the server itself, so no FortiGate inbound rule is needed: the server makes the outbound connection and the FortiGate's normal LAN-to-internet policy carries it.

The tailnet policy allows only three services; everything else (SSH, remote desktop, admin pages) is denied:

```jsonc
// Caleb's tailnet policy (port values filled in on the Tailscale admin page)
{
  "grants": [
    {
      "src": ["autogroup:member"],
      "dst": ["tag:caleb-edge"],
      "ip":  ["tcp:<HA_PORT>", "tcp:<EVENTS_BOARD_PORT>", "tcp:<JELLYFIN_PORT>"]
    }
  ],
  "tagOwners": { "tag:caleb-edge": ["autogroup:admin"] }
}
```

The server's host firewall repeats the same three-service limit on the `tailscale0` interface (see [Host firewalls](./02-Host-Firewalls.md#caleb-edge-server-planned)).

## 5. Open items

- [ ] **Admin phone and tablet remote access after Stage 3.** Instant Guard is an ASUS router feature. Options: FortiClient IPsec dial-up on the home FortiGate, or Tailscale on SKYNET-CORE with an ACL. The tablet's rules (admin workstation off-site, kiosk at home, never finance at home) carry over either way.
- [ ] Replace the IPsec pre-shared key with certificates once both units are stable.
- [ ] Decide whether the home DDNS name stays on the ASUS service or moves to FortiGate DDNS in Stage 3.
