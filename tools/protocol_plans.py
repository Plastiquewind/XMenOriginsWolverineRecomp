#!/usr/bin/env python3
"""Write the call-protocol summary and the x87 plan of the optimised build to build/call-protocol-v2/.

The shared analyses (ext/x86-recomp-lifter/tools/call_protocol.py and x87_locals.py) read generated/input. For the
executable that is the run-time image, which keeps the original bytes at the places the lifted image rewrote, so they
would decode other instructions than the C was made from. This runs them on a shadow of the game repository with the
lifted image in place. Addresses stored in the run-time image count as taken as well.

    python tools/protocol_plans.py            # both, about 25 minutes; after every lift
    python tools/protocol_plans.py protocol   # one of them
    python tools/protocol_plans.py x87
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import _winapi

ROOT = Path(__file__).resolve().parents[1]
SHADOW = ROOT / "build/protocol-shadow"
OUT = ROOT / "build/call-protocol-v2"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "ext/x86-recomp-lifter/tools")]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runtime_spec():
    modules = json.loads((ROOT / "config/modules.json").read_text())["modules"]
    return next(m for m in modules if m.get("runtime_input"))


def make_shadow():
    from lift_wolverine import fold_slot_jumps
    spec = runtime_spec()
    inputs = SHADOW / "generated/input"
    inputs.mkdir(parents=True, exist_ok=True)
    links = [(source, SHADOW / "generated" / source.name) for source in (ROOT / "generated").iterdir()
             if source.is_dir() and source.name != "input"]
    # android/game/build.json holds the edition tag the plans carry.
    links += [(ROOT / name, SHADOW / name) for name in ("config", "android")]
    for source, target in links:
        if not target.exists():
            _winapi.CreateJunction(str(source), str(target))
    for source in (ROOT / "generated").iterdir():
        if source.is_file():
            shutil.copy2(source, SHADOW / "generated" / source.name)
    for source in (ROOT / "generated/input").iterdir():
        if source.name != spec["file"]:
            shutil.copy2(source, inputs / source.name)
    (inputs / spec["file"]).write_bytes(fold_slot_jumps((ROOT / spec["input"]).read_bytes(), spec)[0])
    report = json.loads((ROOT / "generated" / spec["name"] / "report.json").read_text())
    if (digest(inputs / spec["file"]) != report["lift_image_sha256"]
            or digest(ROOT / "generated/input" / spec["file"]) != report["image_sha256"]):
        raise SystemExit("generated/ was not lifted from the current inputs: run tools/lift_wolverine.py")


def install_pieces(cp):
    """Teach the register analysis about pieces: bodies that another body jumps into while it still has callee-saved
    registers saved or changed.

    The analysis follows such a jump when nothing else refers to the target (a fragment). A piece that is also
    called or whose address seems to be taken is analysed as a function of its own, and then its `push ebp` of an
    argument looks like a save, and its pops of registers the first piece saved go unpublished: the caller gets a
    stale ebp. Pieces of that kind are entered and left with all four registers live."""
    original = cp.cs_pass
    pieces, unknown = set(), set()

    def cs_pass(graphs, bodies, cs_in, cs_out, helpers, fragments):
        changed = original(graphs, bodies, cs_in, cs_out, helpers, fragments)
        if changed:
            return True
        found = set()
        for name, g in graphs.items():
            tails = [(i, e[1]) for i, e in enumerate(g.exit) if e is not None and e[0] == "tail"]
            if not tails or name in helpers:
                continue
            state = None if name in pieces else cp.cs_states(g, g.entry, cs_out, helpers, bodies)
            for i, target in tails:
                if state is not None and (state[i] is None or all(s == cp.ST_E for s in state[i])):
                    continue
                if target in bodies and target not in helpers and target not in fragments:
                    found.add(target)
                elif target is None and not g.succ[i]:
                    unknown.add((name, g.insns[i].address if g.insns[i] else 0))
        new = found - pieces
        pieces.update(new)
        for name in new:
            cs_in[name] = cs_out[name] = cp.CS
        print(f"pieces: {len(pieces)}, {len(new)} new; {len(unknown)} jumps to unknown places with registers changed",
              flush=True)
        if not new:
            (OUT / "pieces.json").write_text(json.dumps(
                {"pieces": sorted(pieces), "unknown": sorted([n, f"{a:08X}"] for n, a in unknown)}, indent=1) + "\n")
        return bool(new)

    cp.cs_pass = cs_pass


def analyse(step):
    os.environ["PORT_GAME_ROOT"] = str(SHADOW)
    import call_protocol as cp
    from lift_wolverine import fold_slot_jumps
    if cp.GENERATED != SHADOW / "generated":
        raise SystemExit("The analysis does not use the shadow")
    spec = runtime_spec()
    # The slots of jumps the lift made direct are not read any more: they take no address.
    slots = set(fold_slot_jumps((ROOT / spec["input"]).read_bytes(), spec)[1])

    def address_taken(functions, wanted):
        found = set()
        images = [(cp.GENERATED / "input" / m["file"], m["file"] == spec["file"]) for m in cp.MANIFEST]
        images.append((ROOT / "generated/input" / spec["file"], True))
        for path, executable in images:
            image = cp.Image(path)
            data = bytearray(image.data)
            if executable:
                for slot in slots:
                    data[slot - image.base:slot - image.base + 4] = bytes(4)
            for offset in range(4):
                chunk = data[offset:offset + ((len(data) - offset) & ~3)]
                found.update(value for (value,) in struct.iter_unpack("<I", chunk) if value in wanted)
        return found

    cp.address_taken = address_taken
    if step == "protocol":
        install_pieces(cp)
        sys.argv[1:] = ["--out", str(OUT / "summary.json")]
        cp.main()
    else:
        import x87_locals
        x87_locals.analyse(OUT / "x87-v3.json")


def main():
    steps = sys.argv[1:] or ["protocol", "x87"]
    if set(steps) - {"protocol", "x87"}:
        raise SystemExit(__doc__)
    make_shadow()
    OUT.mkdir(parents=True, exist_ok=True)
    # One process each, one after the other: either analysis takes several GB of memory.
    for step in steps:
        code = f"import sys; sys.path.insert(0, {str(ROOT / 'tools')!r}); import protocol_plans; protocol_plans.analyse({step!r})"
        subprocess.run([sys.executable, "-u", "-c", code], check=True)


if __name__ == "__main__":
    main()
