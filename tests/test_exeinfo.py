"""PE metadata bounds and dependency inspection; no executable is run."""
from pathlib import Path
import random
import struct
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.exeinfo import PEError, inspect_pe


def fixture(wide=True):
    data = bytearray(1536)
    def h(at, value):
        struct.pack_into("<H", data, at, value)
    def d(at, value):
        struct.pack_into("<I", data, at, value)
    data[:2] = b"MZ"
    d(60, 128)
    data[128:132] = b"PE\0\0"
    h(132, 0x8664 if wide else 0x14c)
    h(134, 1)
    h(148, 240 if wide else 224)
    h(150, 2)
    opt = 152
    h(opt, 0x20b if wide else 0x10b)
    d(opt + 16, 0x1000)
    d(opt + 56, 0x2000)
    d(opt + 60, 512)
    h(opt + 68, 3)
    d(opt + (108 if wide else 92), 16)
    directory = opt + (112 if wide else 96)
    d(directory + 8, 0x1000)
    d(directory + 12, 40)
    sec = opt + (240 if wide else 224)
    data[sec:sec + 6] = b".rdata"
    d(sec + 8, 1024)
    d(sec + 12, 0x1000)
    d(sec + 16, 1024)
    d(sec + 20, 512)
    d(512, 0x1080)
    d(524, 0x1060)
    d(528, 0x1080)
    data[608:621] = b"KERNEL32.dll\0"
    d(640, 0x10c0)
    data[706:718] = b"ExitProcess\0"
    return data


class InspectTests(unittest.TestCase):
    def test_dependencies_and_format(self):
        for wide in (False, True):
            result = inspect_pe(fixture(wide))
            self.assertEqual(result["imports"], [{"dll": "KERNEL32.dll", "symbols": ["ExitProcess"]}])
            self.assertEqual(result["format"], "PE32+" if wide else "PE32")
            self.assertFalse(result["can_execute_on_voidkernel"])

    def test_truncation_and_malformed_headers(self):
        valid = fixture()
        for size in (0, 2, 63, 127, 151, 263, 391, 511, 600, 1024, 1535):
            with self.assertRaises(PEError):
                inspect_pe(valid[:size])
        for offset, value in ((60, 0xffffffff), (128, 0), (152 + 108, 99),
                              (152 + 60, 431), (392 + 20, 0xfffffff0), (524, 0xfffffff0)):
            malformed = valid[:]
            struct.pack_into("<I", malformed, offset, value)
            with self.assertRaises(PEError):
                inspect_pe(malformed)

    def test_ordinal_and_names(self):
        data = fixture()
        struct.pack_into("<Q", data, 640, (1 << 63) | 42)
        self.assertEqual(inspect_pe(data)["imports"][0]["symbols"], ["ordinal:42"])
        data[608] = 27
        with self.assertRaises(PEError):
            inspect_pe(data)

    def test_deterministic_mutations_are_bounded(self):
        rng = random.Random(42)
        for _ in range(500):
            data = fixture()
            for _ in range(4):
                data[rng.randrange(len(data))] = rng.randrange(256)
            try:
                result = inspect_pe(data)
                self.assertFalse(result["can_execute_on_voidkernel"])
            except PEError:
                pass


if __name__ == "__main__":
    unittest.main()
