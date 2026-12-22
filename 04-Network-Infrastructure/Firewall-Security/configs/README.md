# FortiGate Configuration Templates

FortiOS 7.4 CLI for the home and Caleb FortiGate 60F units. Templates are committed; real values and rendered output are not.

[← Firewall Protections](../README.md) · [Test and cutover plan](../04-Test-and-Cutover-Plan.md)

## Use

```bash
cd 04-Network-Infrastructure/Firewall-Security/configs
cp vars.example.env vars.env      # git-ignored
nano vars.env                     # replace every REPLACE_ME
python3 render.py                 # or: python3 render.py --unit home-60f
ls rendered/home-60f              # paste these, in order, over the console
```

`render.py` writes nothing if any placeholder is missing or still `REPLACE_ME`, and strips comments so the output pastes cleanly.

## Apply order

| Unit | Order | Notes |
| --- | --- | --- |
| Home | 00 → 10 → 20 → 30 → 40 | 20 before 30/40: policies reference its objects |
| Caleb | 00 → 10 → 40 | Home 40 should be up first so the spoke has a hub to dial |

Every block uses fixed IDs (`edit 1020`, `edit 10`) so re-applying a corrected block updates it in place.

## Never commit

`vars.env`, anything in `rendered/`, full FortiGate backups, or screenshots showing addresses or serial numbers. The `.gitignore` in this folder blocks the first two.
