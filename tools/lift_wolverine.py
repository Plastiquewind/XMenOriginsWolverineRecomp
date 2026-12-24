#!/usr/bin/env python3
"""Lift the pinned X-Men Origins: Wolverine PE images to C.

The unpacked executable and the DLLs named in config/modules.json are read-only
inputs under game_pc/ (gitignored). Each DLL is rebased to its private base, the
function catalog in config/<name>.functions.json seeds the bounded decoder, and
the generated C goes to generated/<name>/ for android-port-build.

    python tools/lift_wolverine.py --prepare       # write generated/input only
    python tools/lift_wolverine.py                  # all modules
    python tools/lift_wolverine.py --module game    # one module again
    python tools/lift_wolverine.py --module game --function 0x401000
"""
import argparse
import bisect
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ext/x86-recomp-lifter/tools"))

from lift_game import (collect_functions, emit_dispatch, emit_functions,  # noqa: E402
                       analyze_pe, build_iat_map, BoundedDisassembler)
from pe_rebase import rebase_image  # noqa: E402


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def code_address(pe, address):
    section = pe.get_section_by_rva(address - pe.OPTIONAL_HEADER.ImageBase)
    return section is not None and bool(section.Characteristics & 0x20000000)


def module_jump_tables(spec):
    tables = {}
    for row in spec.get("jump_tables", []):
        address = int(row["address"], 0)
        if address in tables:
            raise ValueError(f"Duplicate declared jump table {address:#x}")
        tables[address] = (row["first_index"], row["count"])
    return tables


def metadata_roots(pe, data_sections=()):
    """Exports, relocated code pointers, SafeSEH handlers and TLS callbacks.

    data_sections names executable sections whose relocated pointers still count as data (a section
    of the executable that mixes function bodies with tables)."""
    base = pe.OPTIONAL_HEADER.ImageBase
    roots = {base + e.address for e in getattr(
        getattr(pe, "DIRECTORY_ENTRY_EXPORT", None), "symbols", [])
        if not e.forwarder and code_address(pe, base + e.address)}
    for block in getattr(pe, "DIRECTORY_ENTRY_BASERELOC", []):
        for relocation in block.entries:
            if relocation.type != 3:
                continue
            section = pe.get_section_by_rva(relocation.rva)
            if section is None or (section.Characteristics & 0x20000000 and
                                   section.Name.rstrip(b"\0").decode() not in data_sections):
                continue
            raw = pe.get_data(relocation.rva, 4)
            if len(raw) != 4:
                raise ValueError("Truncated relocation pointer")
            pointer = struct.unpack("<I", raw)[0]
            if code_address(pe, pointer):
                roots.add(pointer)
    load_config = getattr(pe, "DIRECTORY_ENTRY_LOAD_CONFIG", None)
    if load_config:
        table = getattr(load_config.struct, "SEHandlerTable", 0)
        count = getattr(load_config.struct, "SEHandlerCount", 0)
        if count > 1000000:
            raise ValueError("Unreasonable SafeSEH table length")
        if count:
            raw = pe.get_data(table - base, count * 4)
            if len(raw) != count * 4:
                raise ValueError("Truncated SafeSEH table")
            skipped = 0
            for (rva,) in struct.iter_unpack("<I", raw):
                handler = base + rva
                if not code_address(pe, handler):
                    # Leftover handlers can point into non-executable
                    # sections; they are not useful lift roots.
                    skipped += 1
                    continue
                roots.add(handler)
            if skipped:
                print(f"  SafeSEH: skipped {skipped} non-executable handlers", flush=True)
    tls = getattr(pe, "DIRECTORY_ENTRY_TLS", None)
    if tls and tls.struct.AddressOfCallBacks:
        table = tls.struct.AddressOfCallBacks - base
        for index in range(1024):
            raw = pe.get_data(table + index * 4, 4)
            if len(raw) != 4:
                raise ValueError("Truncated TLS callback table")
            address = struct.unpack("<I", raw)[0]
            if not address:
                break
            if not code_address(pe, address):
                raise ValueError("TLS callback outside code")
            roots.add(address)
        else:
            raise ValueError("Unterminated TLS callback table")
    return roots


NOT_COMPILED = {"arpl", "bound", "into", "salc", "sldt", "str", "lsl", "lar", "ud2",
                "daa", "das", "aaa", "aas", "hlt", "in", "out", "insb", "insd", "outsb", "outsd"}


def looks_like_code(image, base, address, relocations, limit=512):
    """Linear decode from address reaches ret or jmp without data-like bytes.

    Strings and numeric tables decode as x86 too, but they hit `00 00`
    (add byte ptr [eax], al), an instruction no compiler emits, or a relocated
    pointer that straddles instruction boundaries long before any ret.
    """
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    offset = address - base
    window = bytes(image[offset:offset + limit * 15])
    expected = address
    for count, instruction in enumerate(md.disasm(window, address)):
        if count >= limit or instruction.address != expected:
            return False
        end = instruction.address + instruction.size
        expected = end
        if instruction.bytes[:2] == b"\x00\x00" or instruction.mnemonic in NOT_COMPILED:
            return False
        if instruction.mnemonic == "int3":
            return False
        for site in range(instruction.address - 3, end):
            if site in relocations and not (instruction.address < site and site + 4 <= end):
                return False
        if instruction.mnemonic in ("ret", "retn", "jmp"):
            return True
    return False


def install_guard(spans, image_path):
    """Inside spans (sections of code mixed with data, spec["data_sections"]), treat an address as code only where
    looks_like_code() agrees: for function starts (catalog entries included: a seed can point at
    code that is written there at run time) and for branch targets inside bodies alike.

    Pushed immediates and computed targets in that code also point at its data; decoded as code, a run of zero
    bytes becomes a body of millions of lines that clang needs hours for. Installed in the decoding process and in
    every emit worker, since emit decodes each body again."""
    if not spans:
        return
    pe = pefile.PE(str(image_path), fast_load=True)
    image, base = pe.get_memory_mapped_image(), pe.OPTIONAL_HEADER.ImageBase
    original = BoundedDisassembler.__dict__.get("is_code_address") or BoundedDisassembler.is_code_address
    verdicts = {}

    def is_code_address(self, va):
        if not original(self, va):
            return False
        if not any(lo <= va < hi for lo, hi in spans):
            return True
        if va not in verdicts:
            verdicts[va] = looks_like_code(image, base, va, set())
        return verdicts[va]

    BoundedDisassembler.is_code_address = is_code_address


def guard_spans(pe, spec):
    names = {name.encode() for name in spec.get("data_sections", ())}
    base = pe.OPTIONAL_HEADER.ImageBase
    return [(base + s.VirtualAddress, base + s.VirtualAddress + s.Misc_VirtualSize)
            for s in pe.sections if s.Name.rstrip(b"\0") in names]


def install_runtime_image(spec):
    """Link spec["runtime_input"] in place of the lifted image, when the module has one; return its SHA-256.

    The lift may decode an image whose code was rewritten for it while the game also reads some of those code
    bytes as data. Lifted code never executes guest bytes,
    so the image linked into the library keeps the original bytes there: the runtime image."""
    runtime = spec.get("runtime_input")
    if not runtime:
        return None
    raw = (ROOT / runtime).read_bytes()
    if hashlib.sha256(raw).hexdigest() != spec["runtime_sha256"]:
        raise ValueError(f'{spec["name"]}: {runtime} differs from runtime_sha256')
    (ROOT / "generated/input" / spec["file"]).write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def fold_slot_jumps(raw, spec):
    """Turn `jmp dword ptr [slot]` into `jmp target` where the slot's value is a function start of the catalog.

    The executable splits functions into pieces that reach each other through slots in the sections named by
    spec["slot_sections"]. Nothing writes those slots at run time, so each jump has one destination. A direct
    jump tells the whole-program passes which registers cross it (the pieces share ebx, esi, edi and ebp) and saves
    the lookup. Both forms take six bytes with a trailing nop. Returns the image and the slots folded, one per jump."""
    names = {name.encode() for name in spec.get("slot_sections", ())}
    if not names:
        return raw, []
    catalog = ROOT / "config" / f'{spec["name"]}.functions.json'
    starts = {row["address"] for row in json.loads(catalog.read_text())["functions"]}
    pe = pefile.PE(data=raw, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    spans = [(base + s.VirtualAddress, base + s.VirtualAddress + s.Misc_VirtualSize)
             for s in pe.sections if s.Name.rstrip(b"\0") in names]
    image, folded = bytearray(raw), []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        lo = section.PointerToRawData
        hi = lo + min(section.SizeOfRawData, section.Misc_VirtualSize)
        at = raw.find(b"\xff\x25", lo, hi)
        while at >= 0 and at + 6 <= hi:
            slot = struct.unpack_from("<I", raw, at + 2)[0]
            if any(a <= slot <= b - 4 for a, b in spans):
                target = struct.unpack("<I", pe.get_data(slot - base, 4))[0]
                if target in starts:
                    address = base + section.VirtualAddress + at - lo
                    image[at:at + 6] = b"\xe9" + struct.pack("<I", (target - address - 5) & 0xFFFFFFFF) + b"\x90"
                    folded.append(slot)
            at = raw.find(b"\xff\x25", at + 2, hi)
    pe.close()
    return bytes(image), folded


def merged_data_roots(pe, extents, starts):
    """Code pointers stored in data that the linker merged into an executable section.

    Microsoft-built DLLs keep .rdata (the IAT, CRT __xi/__xc initializer tables,
    vtables) inside .text. metadata_roots skips relocations in code sections, so
    functions referenced only from those tables are never lifted. A relocation
    whose site lies outside every known function extent is data; its target is
    a root when it is not inside a known body, not a PE data directory, and
    decodes as code.
    """
    base = pe.OPTIONAL_HEADER.ImageBase
    heads = [lo for lo, _ in extents]
    reach = []
    for _, hi in extents:
        reach.append(max(hi, reach[-1]) if reach else hi)

    def inside_extent(address):
        i = bisect.bisect_right(heads, address) - 1
        return i >= 0 and address < reach[i]

    directories = [(base + e.VirtualAddress, base + e.VirtualAddress + e.Size)
                   for e in pe.OPTIONAL_HEADER.DATA_DIRECTORY
                   if e.VirtualAddress and e.Size and e.name != "IMAGE_DIRECTORY_ENTRY_SECURITY"]
    relocations = {base + r.rva for block in getattr(pe, "DIRECTORY_ENTRY_BASERELOC", [])
                   for r in block.entries if r.type == 3}
    image = pe.get_memory_mapped_image()
    roots, refused = set(), set()
    for site in sorted(relocations):
        section = pe.get_section_by_rva(site - base)
        if section is None or not section.Characteristics & 0x20000000:
            continue
        if inside_extent(site) or inside_extent(site + 3):
            continue
        pointer = struct.unpack_from("<I", image, site - base)[0]
        if pointer in roots or pointer in refused or not code_address(pe, pointer):
            continue
        if pointer in starts:
            roots.add(pointer)
        elif (inside_extent(pointer) or pointer in relocations
              or any(lo <= pointer < hi for lo, hi in directories)
              or not looks_like_code(image, base, pointer, relocations)):
            refused.add(pointer)
        else:
            roots.add(pointer)
    return roots, len(refused)


def prepare(spec):
    source = ROOT / spec["input"]
    raw = source.read_bytes()
    if digest(raw) != spec["sha256"]:
        raise ValueError(f"Original SHA-256 mismatch: {source}")
    pe = pefile.PE(data=raw, fast_load=True)
    if pe.FILE_HEADER.Machine != 0x14C or pe.OPTIONAL_HEADER.Magic != 0x10B:
        raise ValueError(f"Expected PE32 i386: {source}")
    base = int(spec["base"], 0)
    old_base = pe.OPTIONAL_HEADER.ImageBase
    if old_base != base:
        raw, _ = rebase_image(raw, base)
        if rebase_image(raw, old_base)[0] != source.read_bytes():
            raise ValueError(f"Reverse relocation failed: {source}")
    if spec.get("jump_tables"):
        rebased = pefile.PE(data=raw, fast_load=True)
        try:
            for row in spec["jump_tables"]:
                rva = int(row["address"], 0) - base + 4 * row["first_index"]
                size = 4 * row["count"]
                section = rebased.get_section_by_rva(rva)
                if (size <= 0 or section is None or
                        rva + size > section.VirtualAddress + section.SizeOfRawData):
                    raise ValueError("Declared jump table is outside file-backed PE data")
                if digest(rebased.get_data(rva, size)) != row["sha256"]:
                    raise ValueError(f"Declared jump table SHA-256 mismatch: {row['address']}")
        finally:
            rebased.close()
    raw, folded = fold_slot_jumps(raw, spec)
    if folded:
        print(f'{spec["name"]}: {len(folded)} jumps through constant slots made direct', flush=True)
    target = ROOT / "generated/input" / spec["file"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return target, digest(raw)


def merge_dispatch(specs):
    entries, headers, module_lines = [], [], []
    for spec in specs:
        directory = ROOT / "generated" / spec["name"]
        report_path = directory / "report.json"
        if not report_path.exists():
            continue
        report = json.loads(report_path.read_text())
        if report.get("status") != "GENERATED":
            continue
        if digest((ROOT / "generated/input" / spec["file"]).read_bytes()) != report["image_sha256"]:
            raise ValueError(f"Stale generated image: {spec['file']}")
        entries.extend(int(a, 0) for a in report["dispatch_entries"])
        headers.append(f'{spec["name"]}/functions.h')
        module_lines.append('{"%s", "%s", %su, %d, 0},' % (
            spec["file"], spec["file"], spec["base"], int(spec.get("exe", False))))
    if not entries:
        raise ValueError("No generated modules")
    emit_dispatch(ROOT / "generated/dispatch.c", entries, headers)
    (ROOT / "generated/modules.inc").write_text("\n".join(module_lines) + "\n")


def regenerate_function(spec, address):
    """Replace one verified body through the production emitter, preserving its VA."""
    directory = ROOT / "generated" / spec["name"]
    report_path = directory / "report.json"
    report = json.loads(report_path.read_text())
    if report.get("status") != "GENERATED":
        raise ValueError("A complete module is required for targeted regeneration")
    addresses = [int(a, 0) for a in report["dispatch_entries"]]
    if address not in addresses:
        raise ValueError(f"Entry {address:#x} is not in the module dispatch")
    binary, image_hash = prepare(spec)
    if image_hash != report.get("lift_image_sha256", report["image_sha256"]):
        raise ValueError("Prepared PE differs from the generated module")
    parsed = analyze_pe(str(binary))
    imports = build_iat_map(parsed)
    pe = pefile.PE(str(binary))
    for module in getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", []):
        for symbol in module.imports:
            imports[symbol.address] = (module.dll.decode(),
                                       symbol.name.decode() if symbol.name else f"#{symbol.ordinal}")
    pe.close()
    decoder = BoundedDisassembler(binary.read_bytes(), parsed.image_base, parsed.sections,
                                  jump_tables=module_jump_tables(spec))
    function = decoder.disassemble_function(address, imports)
    if function is None or not function.blocks:
        raise ValueError(f"Cannot decode verified entry {address:#x}")
    source = directory / report["sources"][addresses.index(address) // 100]
    text = source.read_text(encoding="utf-8")
    symbol = f"void sub_{address:08X}(void) {{"
    if text.count(symbol) != 1:
        raise ValueError("Generated body does not match dispatch order")
    start = text.index(symbol)
    end = text.find("\nvoid sub_", start + len(symbol))
    if end < 0:
        end = len(text)
    with tempfile.TemporaryDirectory(prefix="wolverine-function-") as temporary:
        output = Path(temporary)
        emitted = emit_functions(output, imports, decoder, {address: function},
                                 additional_entries=addresses)
        replacement = (output / emitted["sources"][0]).read_text(encoding="utf-8")
        replacement = replacement[replacement.index(symbol):].rstrip() + "\n"
    updated = text[:start] + replacement + text[end:]
    temporary_source = source.with_suffix(".c.tmp")
    temporary_source.write_text(updated, encoding="utf-8")
    temporary_source.replace(source)
    traps = set(report["functions_containing_traps"])
    traps.discard(hex(address))
    if "void_lift_trap(" in replacement:
        traps.add(hex(address))
    report["functions_containing_traps"] = sorted(traps, key=lambda a: int(a, 0))
    report.setdefault("targeted_regenerations", {})[hex(address)] = {
        "source": source.name, "source_sha256": digest(source.read_bytes()),
        "instructions_with_overlap": emitted["emitted_instructions_with_overlap"],
        "eh_owners": emitted["eh_owners"]}
    install_runtime_image(spec)   # prepare() wrote the lift image back
    write_json(report_path, report)
    print(f"Regenerated {spec['name']} {address:#x} in {source.name}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", action="append", help="Module name from config/modules.json")
    parser.add_argument("--function", action="append", type=lambda a: int(a, 0),
                        help="Regenerate an existing VA; requires exactly one --module")
    parser.add_argument("--prepare", action="store_true", help="Only prepare generated/input images")
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2),
                        help="Processes that decode and emit (default: all cores but two); 1 is lift_game's serial path")
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/modules.json").read_text())["modules"]
    known = {m["name"] for m in specs}
    if args.module and set(args.module) - known:
        parser.error("Unknown module: " + ", ".join(sorted(set(args.module) - known)))
    selected = [m for m in specs if not args.module or m["name"] in args.module]
    if args.prepare:
        for spec in selected:
            binary, image_hash = prepare(spec)
            print(f'{spec["name"]}: {binary.relative_to(ROOT)} {image_hash}', flush=True)
        return
    if args.function:
        if not args.module or len(args.module) != 1:
            parser.error("--function requires exactly one --module")
        spec = next(m for m in specs if m["name"] == args.module[0])
        for address in args.function:
            regenerate_function(spec, address)
        return
    for spec in selected:
        directory = ROOT / "generated" / spec["name"]
        directory.mkdir(parents=True, exist_ok=True)
        write_json(directory / "report.json", {"status": "GENERATING"})
        binary, image_hash = prepare(spec)
        pe = pefile.PE(str(binary))
        roots = metadata_roots(pe, spec.get("data_sections", ()))
        catalog = ROOT / "config" / f'{spec["name"]}.functions.json'
        document = json.loads(catalog.read_text()) if catalog.exists() else {}
        rows = document.get("functions", [])
        extents = sorted(tuple(e) for e in document.get("extents", []))
        exports = {pe.OPTIONAL_HEADER.ImageBase + e.address for e in getattr(
            getattr(pe, "DIRECTORY_ENTRY_EXPORT", None), "symbols", []) if not e.forwarder}
        starts = {r["address"] for r in rows} | exports
        if extents:
            heads = [lo for lo, _ in extents]
            reach = []
            for _, hi in extents:
                reach.append(max(hi, reach[-1]) if reach else hi)

            def known_code(address):
                i = bisect.bisect_right(heads, address) - 1
                return address in starts or (i >= 0 and address < reach[i])

            dropped = {a for a in roots if not known_code(a)}
            roots -= dropped
            print(f'{spec["name"]}: {len(dropped)} metadata roots outside known code dropped', flush=True)
            if spec.get("merged_rdata"):
                merged, refused = merged_data_roots(pe, extents, starts)
                print(f'{spec["name"]}: {len(merged - roots)} roots from data merged into code, '
                      f'{refused} refused', flush=True)
                roots |= merged
        print(f'{spec["name"]}: {len(roots)} metadata roots, {len(rows)} catalog entries', flush=True)
        spans = guard_spans(pe, spec)
        original_is_code = BoundedDisassembler.is_code_address
        install_guard(spans, binary)
        info, imports, decoder, functions, rejected = collect_functions(
            binary, [], (), label=spec["file"], compact=True,
            pointer_entries=roots | {r["address"] for r in rows},
            jump_tables=module_jump_tables(spec), max_entries=500000,
            jobs=args.jobs, worker_init=(install_guard, (spans, str(binary))) if spans else None)
        if spans:
            refused = sum(any(lo <= int(a, 16) < hi for lo, hi in spans) for a in rejected)
            print(f'{spec["name"]}: {refused} starts in {", ".join(spec["data_sections"])} refused as data',
                  flush=True)
        for module in getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", []):
            for symbol in module.imports:
                imports[symbol.address] = (module.dll.decode(),
                                           symbol.name.decode() if symbol.name else f"#{symbol.ordinal}")
        report = emit_functions(directory, imports, decoder, functions,
                                label=spec["file"], header_name="functions.h", chunk_prefix="functions",
                                jobs=args.jobs, worker_init=(install_guard, (spans, str(binary))) if spans else None)
        BoundedDisassembler.is_code_address = original_is_code
        report.update(status="GENERATED", module=spec["file"],
                      original_sha256=spec["sha256"], image_sha256=image_hash,
                      metadata_roots=len(roots), rejected_entries=rejected,
                      dispatch_entries=[hex(a) for a in sorted(functions)])
        pe.close()   # the image is mapped until here: Windows refuses to replace it before
        runtime_hash = install_runtime_image(spec)
        if runtime_hash:
            report.update(lift_image_sha256=image_hash, image_sha256=runtime_hash)
        write_json(directory / "report.json", report)
    merge_dispatch(specs)


if __name__ == "__main__":
    main()
