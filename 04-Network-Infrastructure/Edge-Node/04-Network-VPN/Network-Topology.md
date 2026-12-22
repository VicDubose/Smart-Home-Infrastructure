# Network Topology

| Endpoint | Address / role |
|---|---|
| Caleb LAN | Site LAN address (DHCP, changes by site) |
| Caleb VPN | Edge node's address in the OpenVPN pool, on `tun0` |
| VPN peer | Alabama OpenVPN server's tunnel address |
| Jarvis/Core | SKYNET-CORE on the Alabama base network |

Observed Jarvis route:

```text
<SKYNET-CORE> via <VPN peer> dev tun0 src <edge VPN address>
```

The LAN address is site-dependent and may change. The VPN relationship and Jarvis route are the important functional invariants.
