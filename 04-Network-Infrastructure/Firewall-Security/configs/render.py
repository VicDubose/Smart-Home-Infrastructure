#!/usr/bin/env python3
"""Render FortiGate CLI templates with values from a local vars file.

Usage:
    python3 render.py                 # uses ./vars.env, renders both units
    python3 render.py --unit home-60f # one unit only
    python3 render.py --vars other.env

Output goes to ./rendered/<unit>/NN-name.conf (git-ignored). Comment lines
(starting with #) and blank lines are stripped so the output pastes cleanly
into the FortiOS CLI. The script stops without writing anything if a
placeholder has no value or a value is still REPLACE_ME.
"""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNITS = ("home-60f", "caleb-60f")
PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")


def load_vars(path: Path) -> dict:
    if not path.exists():
        sys.exit(f"vars file not found: {path}\n  cp vars.example.env vars.env  and fill it in")
    values = {}
    for n, raw in enumerate(path.read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            sys.exit(f"{path.name}:{n}: expected KEY=VALUE")
        key, val = line.split("=", 1)
        val = val.strip().strip('"').strip("'")
        values[key.strip()] = val
    return values


def render(text: str, values: dict, where: str, problems: list) -> str:
    def sub(m):
        key = m.group(1)
        val = values.get(key)
        if val is None or val == "":
            problems.append(f"{where}: no value for {key}")
            return m.group(0)
        if val == "REPLACE_ME":
            problems.append(f"{where}: {key} is still REPLACE_ME")
            return m.group(0)
        return val

    out = []
    for line in text.splitlines():
        if line.strip().startswith("#") or not line.strip():
            continue
        out.append(PLACEHOLDER.sub(sub, line))
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vars", default=str(HERE / "vars.env"))
    ap.add_argument("--unit", choices=UNITS)
    args = ap.parse_args()

    values = load_vars(Path(args.vars))
    units = [args.unit] if args.unit else list(UNITS)

    problems, results = [], []
    for unit in units:
        for tmpl in sorted((HERE / unit).glob("*.conf.tmpl")):
            where = f"{unit}/{tmpl.name}"
            results.append((unit, tmpl.name.replace(".conf.tmpl", ".conf"),
                            render(tmpl.read_text(), values, where, problems)))

    if problems:
        print("Nothing written. Fix these in your vars file:", file=sys.stderr)
        for p in sorted(set(problems)):
            print("  - " + p, file=sys.stderr)
        sys.exit(1)

    for unit, name, body in results:
        dest = HERE / "rendered" / unit / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body)
        print(f"wrote {dest.relative_to(HERE)}  ({body.count(chr(10))} lines)")


if __name__ == "__main__":
    main()
