"""Writes analysis/seeds_eh_funclets.json: every C++ EH funclet of the executable (unwind actions and catch
handlers of each FuncInfo), as catalog seeds.

The host runs a funclet through the dispatch table (eh.c, call_funclet), so each one must be a lifted entry. A DLL's
relocated pointers make its funclets metadata roots, but the unpacked executable has no relocations: its funclets
were reached only when a function body happened to contain them, and an exception thrown at start-up trapped in
an unwind action that was not lifted.

usage: python tools/eh_funclets.py   (then tools/make_catalogs.py --module game)
"""
import json
import struct
from pathlib import Path

import pefile

ROOT = Path(__file__).resolve().parents[1]
MAGICS = {0x19930520, 0x19930521, 0x19930522}


def main():
    spec = next(m for m in json.loads((ROOT / "config/modules.json").read_text())["modules"] if m.get("exe"))
    pe = pefile.PE(str(ROOT / spec["runtime_input"]), fast_load=True)
    image = pe.get_memory_mapped_image()
    base = pe.OPTIONAL_HEADER.ImageBase
    executable = [(base + s.VirtualAddress, base + s.VirtualAddress + s.Misc_VirtualSize) for s in pe.sections
                  if s.Characteristics & 0x20000000 and s.Name.rstrip(b"\0").decode() in (".text", ".securom")]

    def code(address):
        return any(lo <= address < hi for lo, hi in executable)

    def dword(address):
        return struct.unpack_from("<I", image, address - base)[0]

    funclets, infos = set(), 0
    for section in pe.sections:
        if section.Characteristics & 0x20000000 and section.Name.rstrip(b"\0") != b".securom":
            continue
        lo = section.VirtualAddress
        for offset in range(lo, lo + section.Misc_VirtualSize - 28, 4):
            if struct.unpack_from("<I", image, offset)[0] not in MAGICS:
                continue
            unwinds, unwind_map, tries, try_map = struct.unpack_from("<IIII", image, offset + 4)
            if unwinds > 4096 or tries > 1024 or (unwinds and not code(unwind_map) and
                                                   not base <= unwind_map < base + len(image)):
                continue
            entries = []
            for i in range(unwinds):
                action = dword(unwind_map + 8 * i + 4)
                if action:
                    entries.append(action)
            for i in range(tries):
                catches, handlers = struct.unpack_from("<iI", image, try_map - base + 20 * i + 12)
                if not 0 < catches < 64 or not base <= handlers < base + len(image):
                    continue
                entries += [dword(handlers + 16 * j + 12) for j in range(catches)]
            if entries and all(code(e) for e in entries):
                infos += 1
                funclets.update(entries)
    out = ROOT / "analysis/seeds_eh_funclets.json"
    out.write_text(json.dumps(sorted(funclets)) + "\n")
    print(f"{len(funclets)} funclets from {infos} FuncInfo records -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
