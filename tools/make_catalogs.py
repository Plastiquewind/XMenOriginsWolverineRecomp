#!/usr/bin/env python3
"""Write config/<module>.functions.json for the lift from analysis/ (gitignored).

The executable's starts come from disasm32's augmented catalog plus every
analysis/seeds_*.json; a DLL's from analysis/dll/<name>_functions.json. Starts
inside PE data directories are dropped: old MSVC linkers keep export and import
tables in .text, and they decode as giant junk bodies. The extents of the
disasm32 bodies tell the lift driver which addresses are known code.

usage: python tools/make_catalogs.py [--module <name>]...
"""
import argparse
import glob
import json
from pathlib import Path

import pefile

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "analysis"
MODULES = {row["name"]: row for row in json.loads((ROOT / "config/modules.json").read_text())["modules"]}


def catalog_sources(name):
    if MODULES[name].get("exe"):
        return ANALYSIS / "functions_aug.json", "seeds_*.json"
    return ANALYSIS / "dll" / f"{name}_functions.json", f"dll/seeds_{name}_*.json"


def data_ranges(name):
    row = MODULES[name]
    pe = pefile.PE(str(ROOT / "generated/input" / row["file"]), fast_load=True)
    base = int(row["base"], 0)
    return [(base + e.VirtualAddress, base + e.VirtualAddress + e.Size)
            for e in pe.OPTIONAL_HEADER.DATA_DIRECTORY
            if e.VirtualAddress and e.Size and e.name != "IMAGE_DIRECTORY_ENTRY_SECURITY"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", action="append", choices=sorted(MODULES))
    args = parser.parse_args()
    for name in args.module or MODULES:
        catalog, seeds = catalog_sources(name)
        rows = json.loads(catalog.read_text())["functions"]
        starts = {r["address"] for r in rows if r.get("entry_kind", "start") != "alias"}
        extents = sorted((r["address"], r.get("end") or r["address"] + 1) for r in rows)
        for path in glob.glob(str(ANALYSIS / seeds)):
            starts |= set(json.loads(Path(path).read_text()))
        spans = data_ranges(name)
        dropped = {a for a in starts if any(lo <= a < hi for lo, hi in spans)}
        starts -= dropped
        extents = [(a, e) for a, e in extents if not any(lo <= a < hi for lo, hi in spans)]
        (ROOT / "config" / f"{name}.functions.json").write_text(json.dumps(
            {"functions": [{"address": a} for a in sorted(starts)], "extents": extents}) + "\n")
        print(f"{name}: {len(starts)} entries, {len(dropped)} in data directories dropped", flush=True)


if __name__ == "__main__":
    main()
