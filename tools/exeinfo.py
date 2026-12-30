"""Inspect a local Windows PE file without loading or executing it.

Format reference: https://learn.microsoft.com/en-us/windows/win32/debug/pe-format
This tool reports dependencies; it does not provide Windows compatibility.
"""
import argparse
import json
from pathlib import Path
import struct

MAX_FILE = 128 * 1024 * 1024


class PEError(ValueError):
    """Malformed or unsupported PE metadata."""


def inspect_pe(data: bytes) -> dict:
    if len(data) > MAX_FILE:
        raise PEError("File exceeds the 128 MiB inspection limit")

    def span(offset, size):
        if offset < 0 or size < 0 or offset > len(data) or size > len(data) - offset:
            raise PEError("File range is truncated")
        return data[offset:offset + size]

    def u16(offset):
        return struct.unpack("<H", span(offset, 2))[0]

    def u32(offset):
        return struct.unpack("<I", span(offset, 4))[0]

    if span(0, 2) != b"MZ":
        raise PEError("Missing DOS MZ signature")
    pe = u32(60)
    if pe < 64 or span(pe, 4) != b"PE\0\0":
        raise PEError("Missing PE signature")
    machine, count = u16(pe + 4), u16(pe + 6)
    if not 1 <= count <= 96:
        raise PEError("Section count outside inspector limits (1..96)")
    optional_size, characteristics = u16(pe + 20), u16(pe + 22)
    optional = pe + 24
    span(optional, optional_size)
    magic = u16(optional)
    if magic == 0x20B:
        directory_base, number_offset, pointer_size = 112, 108, 8
        image_base = struct.unpack("<Q", span(optional + 24, 8))[0]
    elif magic == 0x10B:
        directory_base, number_offset, pointer_size = 96, 92, 4
        image_base = u32(optional + 28)
    else:
        raise PEError("Unsupported optional header (expected PE32 or PE32+)")
    if optional_size < directory_base:
        raise PEError("Optional header is too small")
    directories = u32(optional + number_offset)
    if directories > (optional_size - directory_base) // 8:
        raise PEError("Data directories exceed the optional header")
    image_size, header_size = u32(optional + 56), u32(optional + 60)
    table = optional + optional_size
    if not image_size or header_size < table + count * 40 or header_size > len(data):
        raise PEError("Invalid image/header size")
    sections = []
    for n in range(count):
        at = table + n * 40
        raw_name = span(at, 8).split(b"\0", 1)[0]
        name = raw_name.decode("ascii", errors="replace")
        virtual_size, rva, raw_size, raw_offset = (u32(at + v) for v in (8, 12, 16, 20))
        if raw_size:
            span(raw_offset, raw_size)
            if raw_offset < header_size:
                raise PEError("Section raw bytes overlap the headers")
        extent = max(virtual_size, raw_size)
        if not extent or rva < header_size or rva + extent > image_size:
            raise PEError("Section virtual range is invalid")
        for other in sections:
            if rva < other["rva"] + other["extent"] and other["rva"] < rva + extent:
                raise PEError("Overlapping virtual sections")
        sections.append(dict(name=name, rva=rva, raw_size=raw_size,
                             raw_offset=raw_offset, extent=extent))

    def offset_of(rva, size=1):
        if rva < 0 or rva + size > 0x100000000:
            raise PEError("Invalid RVA")
        if rva < header_size and size <= header_size - rva:
            span(rva, size)
            return rva
        for section in sections:
            delta = rva - section["rva"]
            if 0 <= delta <= section["raw_size"] and size <= section["raw_size"] - delta:
                offset = section["raw_offset"] + delta
                span(offset, size)
                return offset
        raise PEError("RVA does not refer to file-backed bytes")

    def string_at(rva, limit):
        value = bytearray()
        for n in range(limit):
            ch = data[offset_of(rva + n)]
            if ch == 0:
                return value.decode("ascii")
            if not 32 <= ch <= 126:
                raise PEError("Non-printable dependency name")
            value.append(ch)
        raise PEError("Unterminated dependency name")

    def directory(index):
        if index >= directories:
            return 0, 0
        at = optional + directory_base + index * 8
        rva, size = u32(at), u32(at + 4)
        if bool(rva) != bool(size):
            raise PEError("Incomplete data directory")
        return rva, size

    imports = []
    import_rva, import_size = directory(1)
    if import_rva:
        if not 20 <= import_size <= 1024 * 1024:
            raise PEError("Import table outside inspector limits")
        terminated = False
        for n in range(min(import_size // 20, 257)):
            at = offset_of(import_rva + n * 20, 20)
            original, timestamp, forwarder, dll, first = struct.unpack("<IIIII", span(at, 20))
            if not any((original, timestamp, forwarder, dll, first)):
                terminated = True
                break
            if n == 256 or not dll or not first:
                raise PEError("Invalid import descriptor")
            entry = dict(dll=string_at(dll, 260), symbols=[])
            thunk = original or first
            for index in range(4097):
                location = offset_of(thunk + index * pointer_size, pointer_size)
                value = int.from_bytes(span(location, pointer_size), "little")
                if not value:
                    break
                if index == 4096:
                    raise PEError("Too many import symbols")
                if value & (1 << (pointer_size * 8 - 1)):
                    entry["symbols"].append(f"ordinal:{value & 0xffff}")
                else:
                    offset_of(value, 2)
                    entry["symbols"].append(string_at(value + 2, 512))
            else:
                raise PEError("Unterminated thunk table")
            imports.append(entry)
        if not terminated:
            raise PEError("Unterminated import descriptor table")
    clr_rva, _ = directory(14)
    delay_rva, _ = directory(13)
    machine_names = {0x14C: "x86", 0x8664: "x86_64", 0xAA64: "aarch64", 0xA641: "arm64ec"}
    subsystem = u16(optional + 68)
    return dict(format="PE32+" if pointer_size == 8 else "PE32",
                architecture=machine_names.get(machine, f"unknown:0x{machine:04x}"),
                is_dll=bool(characteristics & 0x2000), image_base=f"0x{image_base:x}",
                image_size=image_size, entry_rva=f"0x{u32(optional + 16):x}",
                subsystem={2: "Windows GUI", 3: "Windows console", 10: "EFI application"}.get(subsystem, str(subsystem)),
                dotnet=bool(clr_rva), has_delay_imports=bool(delay_rva),
                imports=imports, sections=sections,
                can_execute_on_voidkernel=False,
                limitation="Inspection only. VOIDKERNEL has no PE execution or Win32 runtime.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        with args.file.open("rb") as stream:
            data = stream.read(MAX_FILE + 1)
        result = inspect_pe(data)
    except (OSError, PEError) as error:
        parser.exit(2, f"EXE inspection failed: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
