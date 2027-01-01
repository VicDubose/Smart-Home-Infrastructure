# Application Ports and Routes

| Service | Reached from |
|---|---|
| SSH | Administration only (home admin over the tunnel) |
| XRDP | Administration only |
| Jellyfin | Caleb's LAN and his Tailscale phone |
| Home Assistant | Caleb's LAN and his Tailscale phone |
| Caleb Node API | Localhost only (polled by Home Assistant on the same host) |
| Local Events Intelligence Board | Caleb's LAN and his Tailscale phone |
| Jarvis AI tunnel endpoint | Localhost only, and only while the tunnel is up |

The temporary AI tunnel forwards a localhost-only port toward Jarvis Ollama during scheduled Local Events AI work. Port numbers, credentials and the private-key path are kept out of this repository.
