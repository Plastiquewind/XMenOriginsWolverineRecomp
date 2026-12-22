"""Writes analysis/seeds_table_methods.json: functions named only by a table of code pointers in .rdata (a vtable
without RTTI, a callback table) whose other entries are already lifted.

The unpacked executable has no relocations, so a pointer in a table is not a root, and a virtual method that nothing
calls directly is found only if a neighbour's analysis happens to reach it. A table counts when it has at least three
consecutive pointers into .text and at least three quarters of them are lifted entries; each entry that is not lifted
is seeded when it starts like a function. Values shaped like UTF-16 text (0x00XX00YY) are left out.

usage: python tools/table_methods.py   (after a lift; then tools/make_catalogs.py --module game and lift again)
"""
import json
import struct
from pathlib import Path

import pefile

ROOT = Path(__file__).resolve().parents[1]
PROLOGUES = (b"\x83\xec", b"\x81\xec", b"\x6a\xff", b"\x64\xa1", b"\x8b\x44", b"\x8b\x4c", b"\x8b\x54", b"\x8b\x81",
             b"\x8b\x41", b"\x8b\x01", b"\x33\xc0", b"\xd9\x41", b"\xd9\x44", b"\x8b\x09", b"\x8b\x49", b"\x8b\x89",
             b"\x8a\x41", b"\x0f\xb6", b"\xdd\x05", b"\xd9\x05", b"\xd9\xee", b"\xd9\xe8")


def main():
    spec = next(m for m in json.loads((ROOT / "config/modules.json").read_text())["modules"] if m.get("exe"))
    pe = pefile.PE(str(ROOT / spec["runtime_input"]), fast_load=True)
    image = pe.get_memory_mapped_image()
    base = pe.OPTIONAL_HEADER.ImageBase
    lifted = {int(a, 0) for a in json.loads((ROOT / "generated/game/report.json").read_text())["dispatch_entries"]}
    text = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".text")
    text_lo, text_hi = base + text.VirtualAddress, base + text.VirtualAddress + text.Misc_VirtualSize

    def code(v):
        return text_lo <= v < text_hi and v & 0xFF00FF00

    def starts_like_function(v):
        head = image[v - base:v - base + 2]
        return head[0] in (0x51, 0x53, 0x55, 0x56, 0x57) or bytes(head) in PROLOGUES

    rdata = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".rdata")
    address, end = base + rdata.VirtualAddress, base + rdata.VirtualAddress + rdata.Misc_VirtualSize
    seeds = set()
    while address < end - 4:
        run, p = [], address
        while p < end - 4 and code(v := struct.unpack_from("<I", image, p - base)[0]):
            run.append(v)
            p += 4
        if len(run) >= 3 and 4 * sum(v in lifted for v in run) >= 3 * len(run):
            seeds.update(v for v in run if v not in lifted and starts_like_function(v))
        address = p + 4 if run else address + 4
    out = ROOT / "analysis/seeds_table_methods.json"
    if out.exists():   # once lifted they are no longer found missing: keep what earlier runs seeded
        seeds.update(json.loads(out.read_text()))
    out.write_text(json.dumps(sorted(seeds)) + "\n")
    print(f"{len(seeds)} table methods -> {out.relative_to(ROOT)}: {', '.join(hex(v) for v in sorted(seeds))}")


if __name__ == "__main__":
    main()
