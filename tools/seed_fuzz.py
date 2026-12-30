"""Create deterministic, valid Multiboot2 seeds for bounded parser fuzzing."""
from pathlib import Path
import struct

directory = Path("build/fuzz/corpus")
directory.mkdir(parents=True, exist_ok=True)
mapping = struct.pack("<IIIIQQII", 6, 40, 24, 0, 0x100000, 0x400000, 1, 0)
terminator = struct.pack("<II", 0, 8)
data = struct.pack("<II", 56, 0) + mapping + terminator
(directory / "memory-map").write_bytes(data)
efi = struct.pack("<IIQ", 12, 16, 0x12340000)
(directory / "efi64").write_bytes(struct.pack("<II", 72, 0) + mapping + efi + terminator)
