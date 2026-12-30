"""A blank image must fail the real QEMU assertion harness, even with stale logs."""
from pathlib import Path
import subprocess
import tempfile

directory = Path("build/test-results")
directory.mkdir(parents=True, exist_ok=True)
# Use a distinct configuration so successful normal boot evidence is preserved.
stale = directory / "x86_64-bios-96M.serial.log"
stale.write_text("VOIDKERNEL:BOOT_READY arch=x86_64 firmware=BIOS\n"
                 "VOIDKERNEL:PMM_OK VOIDKERNEL:VMM_GUARDS_OK\n"
                 "VOIDKERNEL:EXCEPTION_OK VOIDKERNEL:TIMER_OK\n"
                 "VOIDKERNEL:IDLE_READY\nvoidkernel> a")
with tempfile.NamedTemporaryFile(suffix=".iso") as image:
    image.write(bytes(4096))
    image.flush()
    result = subprocess.run(["python3", "tests/boot_test.py", "--iso", image.name,
                             "--memory", "96M", "--timeout", "1"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, timeout=15)
if result.returncode == 0 or "Missing boot markers" not in result.stdout:
    raise SystemExit("FAIL: blank image/stale log was not rejected correctly")
(directory / "negative-blank-image.log").write_text(result.stdout)
print("PASS: blank guest fails despite a seeded stale success log")
