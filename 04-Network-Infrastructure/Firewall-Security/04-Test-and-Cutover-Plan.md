# 04 — Test and Cutover Plan

> How each FortiGate config pass is applied, proven and rolled back. Every pass is applied over the **serial console** with **revert mode on**, so a mistake undoes itself instead of cutting off access.

[← Firewall Protections](./README.md)

---

## Workflow at a glance

```mermaid
flowchart TD
    A["Fill vars.env<br/>python3 render.py"] --> B["Pre-flight<br/>version · backup · revert mode"]
    B --> C["Paste one pass<br/>00 → 10 → 20 → 30 → 40"]
    C --> D{"Verification<br/>commands pass?"}
    D -->|"yes"| E["execute cfg save"]
    D -->|"no"| F["execute cfg reload<br/>(or wait for auto-revert)"]
    F --> G["Fix template, re-render"] --> C
    E --> H{"More passes?"}
    H -->|"yes"| C
    H -->|"no"| I["Turn revert mode off<br/>full backup off-box"]
```

---

## 1. Pre-flight (once per unit)

| Step | Command | Expect |
| --- | --- | --- |
| Confirm model and firmware | `get system status` | FortiGate-60F, FortiOS 7.4.x. On 7.2 or older, re-check `timezone` and `auto-firmware-upgrade` syntax |
| Back up the current config | GUI **Backup**, or `execute backup config usb <name>` | A file stored off the unit |
| Create the admin account **by hand** | `config system admin` → `edit <user>` → `set accprofile super_admin` → `set password` (typed, never pasted from a file) | Login works with the new account |
| Turn on revert mode | see below | Changes apply live but are discarded unless saved |

```text
config system global
    set cfg-save revert
    set cfg-revert-timeout 600
end
```

With revert mode on, the unit returns to the last **saved** config after 600 seconds unless you run `execute cfg save`. Use `execute cfg reload` to discard immediately.

> Pasting tip: paste one `config … end` block at a time. Long pastes over a serial console can drop characters.

---

## 2. Pass 00 — Baseline hardening

| Check | Command | Expect |
| --- | --- | --- |
| Global settings took | `show system global` | hostname, `strong-crypto enable`, `admin-maintainer disable` |
| Admin restricted | `show system admin <user>` | `trusthost1` = admin host only |
| WAN has no management | `show system interface <wan>` | no `allowaccess` line |
| Time sync | `diagnose sys ntp status` | synchronized: yes |
| SSL-VPN unbound | `show vpn ssl settings` | no `source-interface` |
| GUI from a non-admin host | browse to the unit from another device | connection refused |

Then: `execute cfg save`.

**Also:** restrict or remove the factory `admin` account once the new admin is proven (`show system admin` must list only accounts you created, each with a trusthost).

---

## 3. Pass 10 — LACP and VLANs

**Pre-checks before pasting:**

| Check | Command | Expect |
| --- | --- | --- |
| Model supports aggregates | `config system interface` → `edit zz-test` → `set type ?` → `abort` | `aggregate` is listed. If not, use a single trunk port instead of the LAG |
| Member ports are free | `diagnose sys checkused system.interface.name <member>` | no references except the `internal` virtual switch |
| Switch side ready | on the core switch | LACP active aggregate, VLANs 10/20/30/40 tagged, no native VLAN |

**Verify after pasting:**

| Check | Command | Expect |
| --- | --- | --- |
| LACP negotiated | `diagnose netlink aggregate name core-lag` | both members `up`, partner system ID shows the switch |
| VLAN interfaces up | `get system interface physical` and `show system interface v10-base` | link up, correct VLAN ID |
| DHCP handing out leases | `execute dhcp lease-list` | a test client on each VLAN gets an address |
| Link failover | unplug one LAG member, re-run the aggregate diag | traffic continues on the remaining member |

Then: `execute cfg save`.

---

### Caleb unit — pass 10 (LAN and port layout)

| Check | Command | Expect |
| --- | --- | --- |
| Spare port out of the LAN | `show system virtual-switch` | four ports left under `internal` |
| Spare port shut | `get system interface physical` | spare port `down` |
| 1G on every used port | `get system interface physical` | uplink and the three device ports at 1000 Mbps full duplex |
| 2960-C gigabit ports | `show interfaces status` on the 2960-C | Gi0/2 (uplink) and Gi0/1 (TP-Link) both `a-1000` full duplex |
| PoE devices powered | `show power inline` on the 2960-C | all five PoE ports `on` (3 cameras, 2 APs); total draw under the switch's budget |
| Server ↔ NAS stays off the 2960-C | copy a large file server → NAS | close to 1G; the 2960-C uplink counters barely move |

## 4. Pass 20 + 30 — Objects and policies

Apply 20 first (30 references its names). Verify each row of the access matrix **without** waiting for real traffic using a policy lookup, then confirm a few with live traffic.

```text
diagnose firewall iprope lookup <src-ip> <src-port> <dst-ip> <dst-port> <proto> <ingress-interface>
```

| Test | From → to | Expect |
| --- | --- | --- |
| T1 | VLAN 10 laptop → IoT device | policy 1020 accept |
| T2 | Mac Studio → IoT device | policy 1010 **deny** |
| T3 | NAS → camera recorder | policy 1010 **deny** |
| T4 | VLAN 10 laptop → recorder HTTPS | policy 1030 accept |
| T5 | VLAN 10 laptop → camera (not recorder) | implicit deny (policy 0) |
| T6 | IoT device → VLAN 10 host (new session) | implicit deny |
| T7 | Guest → any VLAN | implicit deny |
| T8 | Guest → internet | policy 1060 accept |
| T9 | Camera → internet | implicit deny |
| T10 | Recorder → internet HTTPS | policy 1070 accept |

**Live trace for any surprise result:**

```text
diagnose debug reset
diagnose debug flow filter saddr <test-ip>
diagnose debug flow show function-name enable
diagnose debug flow trace start 20
diagnose debug enable
#   ... generate the traffic ...
diagnose debug disable
```

Look for `Allowed by Policy-<id>` or `Denied by forward policy check (policy 0)`.

Then: `execute cfg save`.

---

## 5. Pass 40 — IPsec site-to-site

Needs two FortiGates. If the second unit is not available yet, a FortiGate VM in the EVE-NG lab can stand in as the spoke (check the trial license's limits first).

| Check | Command | Expect |
| --- | --- | --- |
| Phase 1 up | `diagnose vpn ike gateway list name to-caleb` (hub) | IKE SA established, IKEv2, peer ID matches |
| Phase 2 up | `get vpn ipsec tunnel summary` | `selectors(total,up): 1/1` |
| Routes present | `get router info routing-table all` | remote LAN via the tunnel; blackhole entry with distance 254 |
| Only selectors cross | ping from an IoT test host to the remote LAN | fails (no selector, no route) |
| Named services only | from the edge server: Open WebUI works, a random port on SKYNET-CORE fails | 1100 / 2020 allow only the service group |
| Tunnel-down safety | disable phase 1 on the spoke, ping the remote LAN | dropped by the blackhole, never sent out the WAN |

**IKE debug if it will not come up:**

```text
diagnose vpn ike log filter rem-addr4 <peer-public-ip>
diagnose debug application ike -1
diagnose debug enable
#   ... wait for a negotiation attempt ...
diagnose debug disable
```

Common causes: PSK mismatch, peer ID mismatch, IKE/NAT-T not forwarded through the ASUS (Stage 2), mismatched selectors.

Then: `execute cfg save`.

---

## 6. Finish

```text
config system global
    set cfg-save automatic
end
```

Take a full backup off the unit and store it with the other server backups. **Never commit it** — it contains addresses and encrypted secrets.

---

## 7. Production cutover checklist

**Stage 2 — FortiGate inside the ASUS**

- [ ] Passes 00–30 verified and saved
- [ ] Core switch trunk and LACP live; one VLAN at a time moved (Cameras → Guest → IoT → Base)
- [ ] Layer 0 safety plugs and HA Green tested after the IoT move (heaters and fans respond with the FortiGate unplugged)
- [ ] ASUS forwards IKE and NAT-T to the FortiGate WAN; DDNS name resolves

**Site-to-site**

- [ ] Caleb unit passes 00, 10, 40 verified
- [ ] Tunnel stable for 7 days; Caleb's pull service and HA sensors check reachability of SKYNET-CORE instead of the `tun0` interface
- [ ] OpenVPN client disabled on the edge server, then its profile revoked on the ASUS

**Stage 3 — FortiGate at the edge**

- [ ] Replacement chosen for phone/tablet remote access (Instant Guard retires with the ASUS router role)
- [ ] ISP handoff moved to the FortiGate WAN; DDNS switched to the FortiGate
- [ ] ASUS set to access-point mode on VLAN 20
- [ ] FortiAnalyzer receiving logs from both units; `FAZ_STATUS=enable` re-rendered and applied
